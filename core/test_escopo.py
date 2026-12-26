from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse

from .apoio_testes import sessao_equipe
from .models import AcessoMunicipal, Bairro, Categoria, Denuncia, Secretaria


class EscopoTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user('local', is_staff=True)
        self.user.user_permissions.add(*Permission.objects.filter(codename__in=[
            'view_denuncia', 'atualizar_status', 'baixar_foto', 'exportar_relatorio', 'change_secretaria',
        ]))
        sessao_equipe(self.client, self.user)
        self.s = Secretaria.objects.create(municipio='Natal', nome='Obras', prazo_dias=3)
        self.lista = reverse('admin:core_denuncia_changelist')
        self.painel = reverse('admin:core_denuncia_territorio')
        self.casos = []
        for nome, cidade, setor in [('Tirol', 'Natal', self.s), ('Alecrim', 'Natal', None),
                                    ('Centro', 'Goianinha', None)]:
            self.casos.append(Denuncia.objects.create(
                categoria=Categoria.objects.create(nome='Categoria ' + nome),
                bairro=Bairro.objects.get(nome=nome, municipio=cidade), secretaria=setor,
                descricao='Sigilo '+nome, status='Recebida', anonima=True))

    def test_recortes_e_revogacao(self):
        for quantidade in [0, 1, 2]:
            if quantidade == 1:
                self.s.servidores.add(self.user)
            if quantidade == 2:
                AcessoMunicipal.objects.create(conta=self.user, municipio='Natal')
            self.assertEqual(self.client.get(self.lista).context['cl'].result_count, quantidade)
            self.assertEqual(self.client.get(self.painel).context['dados']['resumo']['total'], quantidade)
            csv = self.client.get(self.painel, {'formato': 'csv'}).content.decode()
            self.assertNotIn('Categoria Centro', csv)
        AcessoMunicipal.objects.all().delete()
        self.s.ativa = False
        self.s.save()
        self.assertEqual(self.client.get(self.lista).context['cl'].result_count, 0)

    def test_prazos_na_entrada_respeitam_municipio_e_permissao(self):
        inicio = reverse('admin:index')
        AcessoMunicipal.objects.create(conta=self.user, municipio='Natal')
        self.assertRedirects(self.client.get(inicio), self.lista)
        self.assertEqual(self.client.get(self.lista).context["alertas"]["pendente"], 1)
        self.user.user_permissions.add(Permission.objects.get(codename="abrangencia_global"))
        self.assertContains(self.client.get(inicio), "<strong>2</strong> Sem encaminhamento")
        self.user.user_permissions.remove(Permission.objects.get(codename='view_denuncia'))
        self.assertNotContains(self.client.get(inicio), 'Prazos da equipe')

    def test_acesso_direto(self):
        self.s.servidores.add(self.user)
        d = self.casos[-1]
        foto = d.anexos.create(nome_arquivo='privada.png', conteudo=b'x')
        self.assertEqual(self.client.get(reverse('admin:core_denuncia_baixar_foto', args=[d.pk, foto.pk])).status_code, 404)
        url = reverse('admin:core_denuncia_status', args=[d.pk])
        self.assertEqual(self.client.post(url, {'anterior': 'Recebida', 'status': 'Resolvida',
                                                'justificativa': 'teste'}).status_code, 404)
        detalhe = self.client.get(reverse('admin:core_denuncia_change', args=[d.pk]), follow=True)
        self.assertNotContains(detalhe, 'Sigilo Centro')
        self.assertEqual(self.client.get(reverse('admin:core_secretaria_change', args=[self.s.pk])).status_code, 403)

    def test_transferencia_revoga_acesso_e_mantem_outro_setor(self):
        self.s.servidores.add(self.user)
        self.user.user_permissions.add(Permission.objects.get(codename='encaminhar_denuncia'))
        outro = Secretaria.objects.create(municipio='Natal', nome='Ambiente', prazo_dias=2)
        d = self.casos[0]
        detalhe = reverse('admin:core_denuncia_change', args=[d.pk])
        self.assertContains(self.client.get(detalhe), 'Sigilo Tirol')
        url = reverse('admin:core_denuncia_encaminhar', args=[d.pk])
        resposta = self.client.post(url, {'secretaria': outro.pk, 'versao': 0, 'motivo': 'Destino correto'})
        self.assertRedirects(resposta, self.lista)
        self.assertNotContains(self.client.get(detalhe, follow=True), 'Sigilo Tirol')
        self.assertEqual(self.client.post(url, {}).status_code, 404)
        outro.servidores.add(self.user)
        self.assertContains(self.client.get(detalhe), 'Sigilo Tirol')

    def test_superusuario_enxerga_tudo(self):
        sessao_equipe(self.client, get_user_model().objects.create_superuser('central'))
        self.assertEqual(self.client.get(self.lista).context['cl'].result_count, 3)
        self.assertEqual(self.client.get(reverse('admin:core_acessomunicipal_add')).status_code, 200)

    def test_troca_de_secretaria_durante_validacao_cancela_atualizacao(self):
        from .forms import AtualizacaoStatusForm

        self.s.servidores.add(self.user)
        caso = self.casos[0]
        destino = Secretaria.objects.create(municipio='Natal', nome='Outra', prazo_dias=2)
        validar = AtualizacaoStatusForm.clean

        def transferir(form):
            dados = validar(form)
            Denuncia.objects.filter(pk=caso.pk).update(secretaria=destino)
            return dados

        with patch.object(AtualizacaoStatusForm, 'clean', transferir):
            self.client.post(reverse('admin:core_denuncia_status', args=[caso.pk]), {
                'anterior': 'Recebida', 'status': 'Em análise', 'justificativa': 'Teste',
            })
        caso.refresh_from_db()
        self.assertEqual(caso.secretaria, destino)
        self.assertEqual(caso.status, 'Recebida')
        self.assertFalse(caso.historicos.exists())

    def test_setor_nao_concede_acesso_fora_do_municipio(self):
        self.s.servidores.add(self.user)
        # Simula um vínculo antigo inconsistente sem alterar dados do operador.
        Denuncia.objects.filter(pk=self.casos[-1].pk).update(secretaria=self.s)
        self.assertEqual(self.client.get(self.lista).context['cl'].result_count, 1)
        self.assertEqual(self.client.get(self.painel).context['dados']['resumo']['total'], 1)

    def test_menu_municipal_nao_oferece_administracao_global(self):
        resposta = self.client.get(self.painel)
        self.assertContains(resposta, 'Menu da equipe')
        self.assertContains(resposta, 'aria-current="page"')
        self.assertNotContains(resposta, reverse('admin:core_secretaria_changelist'))
        self.assertNotContains(resposta, reverse('bairro_lista'))
