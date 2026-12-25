from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse

from .apoio_testes import sessao_global
from .models import Bairro, Categoria, Denuncia, Notificacao, Usuario


class AreaCidadaoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ana, cls.bia = [
            Usuario.objects.create(
                nome=nome, conta=get_user_model().objects.create_user(nome), tipo_usuario='Cidadão',
            )
            for nome in ('Ana', 'Bia')
        ]
        cls.equipe = get_user_model().objects.create_user('equipe', is_staff=True)
        cls.equipe.user_permissions.add(*Permission.objects.filter(
            content_type__app_label='core', codename__in=['view_denuncia', 'atualizar_status'],
        ))
        cls.dados = {
            'bairro': Bairro.objects.create(municipio='Goianinha', nome='Centro').pk,
            'categoria': Categoria.objects.create(nome='Limpeza').pk,
            'endereco': 'Rua Central', 'descricao': 'Lixeira quebrada',
        }

    def registrar(self):
        self.client.force_login(self.ana.conta)
        url = reverse('denuncia_identificada')
        envio = self.client.get(url).context['form']['envio'].value()
        dados = {**self.dados, 'envio': envio, 'usuario': self.bia.pk, 'anonima': 'on'}
        for _ in range(2):
            self.client.post(url, dados)
        return Denuncia.objects.get()

    def test_acesso_e_isolamento(self):
        for nome in ['minhas_denuncias', 'denuncia_identificada']:
            self.assertEqual(self.client.get(reverse(nome)).status_code, 302)
        denuncia = self.registrar()
        self.assertEqual(denuncia.usuario, self.ana)
        self.assertFalse(denuncia.anonima)
        detalhe = reverse('minha_denuncia', args=[denuncia.pk])
        self.assertContains(self.client.get(detalhe), 'Rua Central')
        self.client.force_login(self.bia.conta)
        self.assertEqual(self.client.get(detalhe).status_code, 404)
        self.assertNotContains(self.client.get(reverse('minhas_denuncias')), denuncia.protocolo)
        self.assertContains(self.client.post(reverse('denuncia_consulta'), {
            'protocolo': denuncia.protocolo,
        }), 'Protocolo não encontrado.')

    def test_notificacao_privada_e_historico(self):
        denuncia = self.registrar()
        sessao_global(self.client, self.equipe)
        url = reverse('admin:core_denuncia_status', args=[denuncia.pk])
        for _ in range(2):
            self.client.post(url, {
                'anterior': 'Recebida', 'status': 'Em análise', 'justificativa': 'Nota restrita',
                'resposta_cidadao': 'Vistoria marcada para sexta-feira.',
            })
        aviso = Notificacao.objects.get()
        self.assertEqual(aviso.usuario, self.ana)
        self.client.force_login(self.bia.conta)
        leitura = reverse('ler_notificacao', args=[aviso.pk])
        self.assertEqual(self.client.post(leitura).status_code, 404)
        self.client.force_login(self.ana.conta)
        self.assertContains(self.client.get(reverse('minhas_denuncias')), 'Em análise')
        self.assertEqual(self.client.get(leitura).status_code, 405)
        detalhe = self.client.post(leitura, follow=True)
        self.assertContains(detalhe, 'Recebida → Em análise')
        self.assertNotContains(detalhe, 'Nota restrita')
        self.assertContains(detalhe, 'Vistoria marcada para sexta-feira.')
        aviso.refresh_from_db()
        self.assertTrue(aviso.lida)

    def test_paginacao_independente(self):
        denuncia = self.registrar()
        for i in range(12):
            denuncia.pk = None
            denuncia.protocolo = None
            denuncia.save()
            Notificacao.objects.create(usuario=self.ana, denuncia=denuncia, titulo=f'Aviso {i}')
        url = reverse('minhas_denuncias')
        resposta = self.client.get(url)
        self.assertEqual(len(resposta.context['denuncias']), 12)
        self.assertEqual(len(resposta.context['avisos']), 10)
        self.assertContains(resposta, 'Notificações não lidas (12)')
        pagina = self.client.get(url, {'pagina': 2, 'avisos': 2})
        self.assertEqual(len(pagina.context['denuncias']), 1)
        self.assertEqual(len(pagina.context['avisos']), 2)
        self.assertContains(pagina, 'pagina=1&amp;avisos=2')

    def test_inicio_conta_apenas_avisos_privados_do_titular(self):
        denuncia = self.registrar()
        for pessoa in (self.ana, self.bia):
            Notificacao.objects.create(usuario=pessoa, denuncia=denuncia, titulo='Assunto reservado')
        pagina = self.client.get('/')
        self.assertContains(pagina, '1 aviso não lido')
        self.assertNotContains(pagina, 'Assunto reservado')
        self.assertIn('no-store', pagina['Cache-Control'])
        self.client.force_login(self.bia.conta)
        self.assertNotContains(self.client.get('/'), 'aviso não lido')
        self.client.logout()
        self.assertNotContains(self.client.get('/'), 'aviso não lido')

    def test_email_opcional_apos_confirmar(self):
        from unittest.mock import patch
        from django.core import mail

        denuncia = self.registrar()
        conta = self.ana.conta
        conta.email = 'ana@example.org'
        conta.save()

        def evento():
            with self.captureOnCommitCallbacks(execute=True):
                denuncia.historicos.create(status_antigo='Recebida', status_novo='Em análise',
                                           justificativa='Nota restrita', resposta_cidadao='Resposta privada')

        evento()
        self.assertEqual(len(mail.outbox), 0)
        Usuario.objects.filter(pk=self.ana.pk).update(avisos_email=True)
        with self.settings(ALLOWED_HOSTS=['portal.example.org']):
            evento()
        aviso, = mail.outbox
        self.assertEqual(aviso.to, [conta.email])
        self.assertIn('https://portal.example.org/minhas-denuncias/', aviso.body)
        for texto in ('Nota restrita', 'Resposta privada', denuncia.descricao, str(denuncia.protocolo)):
            self.assertNotIn(texto, aviso.body)
        with patch('core.avisos.send_mail', side_effect=OSError):
            evento()
        self.assertEqual(denuncia.historicos.count(), 3)
        denuncia.anonima = True
        denuncia.usuario = None
        denuncia.save()
        evento()
        self.assertEqual(len(mail.outbox), 1)

    def test_preferencia_email_do_titular(self):
        url = reverse('minhas_denuncias')
        self.client.force_login(self.ana.conta)
        for valor, esperado in [('ativar', True), ('desativar', False)]:
            self.assertRedirects(self.client.post(url, {
                'avisos_email': valor, 'usuario': self.bia.pk,
            }), url)
            self.ana.refresh_from_db()
            self.bia.refresh_from_db()
            self.assertEqual(self.ana.avisos_email, esperado)
            self.assertFalse(self.bia.avisos_email)
        self.assertEqual(self.client.post(url, {'avisos_email': 'outro'}).status_code, 400)
