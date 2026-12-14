from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .apoio_testes import sessao_global
from .models import Atividade, Bairro, Categoria, Denuncia, Notificacao, Secretaria, Usuario


class EncaminhamentoTests(TestCase):
    def setUp(self):
        self.conta = get_user_model().objects.create_user('triagem', is_staff=True)
        self.permitir('view_denuncia', 'encaminhar_denuncia')
        sessao_global(self.client, self.conta)
        self.d = Denuncia.objects.create(
            bairro=Bairro.objects.get(municipio='Natal', nome='Tirol'),
            categoria=Categoria.objects.create(nome='Limpeza'), anonima=True,
            prioridade='Normal', status='Recebida', descricao='Teste', endereco='Exemplo',
        )
        self.s = Secretaria.objects.create(municipio='Natal', nome='Obras', prazo_dias=3)
        self.url = reverse('admin:core_denuncia_encaminhar', args=[self.d.pk])
        self.detalhe = reverse('admin:core_denuncia_change', args=[self.d.pk])
        self.dados = {'secretaria': self.s.pk, 'motivo': 'Nota restrita', 'versao': 0}

    def permitir(self, *nomes):
        self.conta.user_permissions.add(*Permission.objects.filter(
            content_type__app_label='core', codename__in=nomes))

    def test_transferencia_preserva_prazo_e_rejeita_tela_antiga(self):
        self.assertContains(self.client.get(self.detalhe), 'Encaminhar denúncia')
        self.client.post(self.url, self.dados)
        self.d.refresh_from_db()
        self.assertEqual(self.d.secretaria, self.s)
        self.assertAlmostEqual((self.d.prazo - timezone.now()).total_seconds(), 259200, delta=5)
        outra = Secretaria.objects.create(municipio='Natal', nome='Limpeza', prazo_dias=7)
        dados = dict(self.dados, secretaria=outra.pk)
        self.client.post(self.url, dados)
        self.assertEqual(self.d.encaminhamentos.count(), 1)
        self.client.post(self.url, dict(dados, versao=self.d.encaminhamentos.get().pk))
        nova = Denuncia.objects.get(pk=self.d.pk)
        self.assertEqual((nova.secretaria, nova.prazo), (outra, self.d.prazo))
        self.assertEqual(nova.encaminhamentos.count(), 2)
        self.assertFalse(Notificacao.objects.exists())
        self.assertEqual(Atividade.objects.filter(acao='encaminhar', operador_id=self.conta.pk).count(), 2)

    def test_permissao_e_sigilo(self):
        self.client.post(self.url, self.dados)
        self.conta.user_permissions.clear()
        self.permitir('abrangencia_global')
        self.permitir('view_denuncia')
        self.assertEqual(self.client.post(self.url, self.dados).status_code, 403)
        self.assertNotContains(self.client.get(self.detalhe), 'Nota restrita')
        self.assertEqual(self.client.get(self.url).status_code, 405)

    def test_destino_invalido_e_encerramento(self):
        for municipio, ativa in [('Goianinha', True), ('Natal', False)]:
            outra = Secretaria.objects.create(nome='Outro', municipio=municipio, ativa=ativa, prazo_dias=2)
            self.client.post(self.url, dict(self.dados, secretaria=outra.pk))
        self.client.post(self.url, dict(self.dados, motivo=' '))
        for status in ('Arquivada', 'Resolvida'):
            Denuncia.objects.filter(pk=self.d.pk).update(status=status)
            self.client.post(self.url, self.dados)
        self.assertFalse(self.d.encaminhamentos.exists())

    def test_aviso_identificado_e_filtros(self):
        titular = Usuario.objects.create(nome='Ana', tipo_usuario='Cidadão')
        Denuncia.objects.filter(pk=self.d.pk).update(usuario=titular, anonima=False)
        self.client.post(self.url, self.dados)
        aviso = Notificacao.objects.get(usuario=titular)
        self.assertIn('Obras', aviso.mensagem)
        self.assertNotIn('Nota restrita', aviso.mensagem)
        lista = reverse('admin:core_denuncia_changelist')
        for horas, filtro in [(48, 'em_dia'), (2, 'breve'), (-2, 'vencido')]:
            Denuncia.objects.filter(pk=self.d.pk).update(prazo=timezone.now()+timedelta(hours=horas))
            self.assertEqual(self.client.get(lista, {'sla': filtro}).context['cl'].result_count, 1)
        Denuncia.objects.filter(pk=self.d.pk).update(status='Resolvida')
        self.assertEqual(self.client.get(lista, {'sla': 'vencido'}).context['cl'].result_count, 0)

    def test_alertas_respeitam_recorte_e_encerramento(self):
        lista = reverse('admin:core_denuncia_changelist')
        self.assertEqual(self.client.get(lista).context['alertas']['pendente'], 1)
        self.client.post(self.url, self.dados)
        Denuncia.objects.filter(pk=self.d.pk).update(prazo=timezone.now() - timedelta(hours=1))
        self.assertEqual(self.client.get(lista).context['alertas']['vencido'], 1)
        self.assertEqual(self.client.get(lista, {'q': 'inexistente'}).context['alertas']['vencido'], 0)
        Denuncia.objects.filter(pk=self.d.pk).update(status='Arquivada')
        self.assertEqual(self.client.get(lista).context['alertas']['vencido'], 0)
