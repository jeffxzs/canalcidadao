from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from .apoio_testes import sessao_global
from .models import Atividade, Bairro, Categoria, Denuncia, Notificacao, RegraTriagem, Secretaria, Usuario


class TriagemTests(TestCase):
    def setUp(self):
        self.bairro = Bairro.objects.get(municipio='Natal', nome='Tirol')
        self.cat = Categoria.objects.create(nome='Sinalização')
        self.obras = Secretaria.objects.create(municipio='Natal', nome='Obras', prazo_dias=4)
        self.regra = RegraTriagem.objects.create(
            municipio='Natal', categoria=self.cat, secretaria=self.obras, ativa=True)
        self.conta = get_user_model().objects.create_user('servidor', is_staff=True)
        self.conta.user_permissions.add(Permission.objects.get(codename='view_denuncia'))
        self.obras.servidores.add(self.conta)

    def enviar(self, identificada=False):
        url = reverse('denuncia_identificada' if identificada else 'denuncia_anonima')
        envio = self.client.get(url).context['form']['envio'].value()
        dados = dict(descricao='Placa danificada', endereco='Exemplo', bairro=self.bairro.pk,
                     categoria=self.cat.pk, envio=envio, responsavel=self.conta.pk)
        for _ in range(2):
            self.assertIn(self.client.post(url, dados).status_code, [200, 302])
        return Denuncia.objects.get()

    def test_anonima_automatica_uma_vez(self):
        d = self.enviar()
        self.assertEqual(d.secretaria, self.obras)
        self.assertIsNone(d.responsavel)
        self.assertIsNone(d.encaminhamentos.get().operador)
        self.assertAlmostEqual((d.prazo-d.data_criacao).total_seconds(), 4*86400, delta=5)
        self.assertFalse(Notificacao.objects.exists())
        self.assertEqual(Atividade.objects.get(acao='automatico').alvo, d.pk)

    def test_identificada_recebe_um_aviso(self):
        pessoa = get_user_model().objects.create_user('pessoa')
        Usuario.objects.create(conta=pessoa, nome='Pessoa', tipo_usuario='Cidadão')
        self.client.force_login(pessoa)
        d = self.enviar(True)
        self.assertIn('Obras', Notificacao.objects.get(denuncia=d).mensagem)

    def test_municipio_incompativel(self):
        self.regra.municipio = 'Goianinha'
        with self.assertRaises(ValidationError):
            self.regra.full_clean()
        self.bairro = Bairro.objects.get(municipio='Goianinha', nome='Centro')
        self.assertIsNone(self.enviar().secretaria)

    def test_inativa_vai_para_triagem(self):
        self.obras.ativa = False
        self.obras.save()
        self.assertIsNone(self.enviar().prazo)

    def test_responsavel_permissao_versao_e_transferencia(self):
        d = self.enviar()
        sessao_global(self.client, self.conta)
        url = reverse('admin:core_denuncia_atribuir', args=[d.pk])
        dados = dict(responsavel=self.conta.pk, versao=0, destino=d.encaminhamentos.get().pk)
        self.assertEqual(self.client.post(url, dados).status_code, 403)
        self.conta.user_permissions.add(*Permission.objects.filter(
            codename__in=['atribuir_denuncia', 'encaminhar_denuncia']))
        externo = get_user_model().objects.create_user('externo', is_staff=True)
        self.client.post(url, dict(dados, responsavel=externo.pk))
        self.assertFalse(d.atribuicoes.exists())
        self.client.post(url, dados)
        self.client.post(url, dict(dados, responsavel=''))
        d.refresh_from_db()
        self.assertEqual(d.responsavel, self.conta)
        self.assertEqual(d.atribuicoes.count(), 1)
        outra = Secretaria.objects.create(municipio='Natal', nome='Outra', prazo_dias=8)
        self.client.post(reverse('admin:core_denuncia_encaminhar', args=[d.pk]),
                         dict(secretaria=outra.pk, motivo='Transferência', versao=dados['destino']))
        d.refresh_from_db()
        self.assertIsNone(d.responsavel)
        self.assertEqual(d.atribuicoes.count(), 2)
        self.assertEqual(d.secretaria, outra)

    def test_filas_para_revisar_vinculos(self):
        d = self.enviar()
        sessao_global(self.client, self.conta)
        lista = reverse('admin:core_denuncia_changelist')

        def total(filtro):
            return self.client.get(lista, {'atribuicao': filtro}).context['cl'].result_count

        self.assertEqual(total('livres'), 1)
        Denuncia.objects.filter(pk=d.pk).update(responsavel=self.conta)
        self.assertEqual(total('minhas'), 1)
        self.assertEqual(total('revisar'), 0)
        self.obras.servidores.remove(self.conta)
        self.assertEqual(total('revisar'), 1)
        Denuncia.objects.filter(pk=d.pk).update(status='Resolvida')
        self.assertEqual(total('revisar'), 0)

    def test_sem_permissao_de_consulta_e_encerrada(self):
        d = self.enviar()
        sessao_global(self.client, self.conta)
        self.conta.user_permissions.add(Permission.objects.get(codename='atribuir_denuncia'))
        outro = get_user_model().objects.create_user('sem-acesso', is_staff=True)
        self.obras.servidores.add(outro)
        url = reverse('admin:core_denuncia_atribuir', args=[d.pk])
        dados = dict(responsavel=outro.pk, versao=0, destino=d.encaminhamentos.get().pk)
        self.client.post(url, dados)
        Denuncia.objects.filter(pk=d.pk).update(status='Arquivada')
        self.assertEqual(self.client.post(url, dict(dados, responsavel=self.conta.pk)).status_code, 400)
        self.assertFalse(d.atribuicoes.exists())

    def test_fila_critica_so_mostra_pendencias_vencidas_sem_responsavel(self):
        from datetime import timedelta
        from django.utils import timezone

        d = self.enviar()
        sessao_global(self.client, self.conta)
        lista = reverse('admin:core_denuncia_changelist')

        def total():
            return self.client.get(lista, {'atribuicao': 'criticas'}).context['cl'].result_count

        self.assertEqual(total(), 0)
        casos = Denuncia.objects.filter(pk=d.pk)
        casos.update(prazo=timezone.now() - timedelta(minutes=1))
        self.assertEqual(total(), 1)
        casos.update(responsavel=self.conta)
        self.assertEqual(total(), 0)
        casos.update(responsavel=None, status='Resolvida')
        self.assertEqual(total(), 0)

    def test_lista_nao_carrega_dados_reservados_da_ficha(self):
        self.enviar()
        sessao_global(self.client, self.conta)
        resposta = self.client.get(reverse('admin:core_denuncia_changelist'))
        registro = resposta.context['cl'].result_list[0]
        self.assertTrue({'usuario_id', 'endereco', 'latitude', 'longitude'} <= registro.get_deferred_fields())
