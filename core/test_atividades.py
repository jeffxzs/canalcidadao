from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse

from .apoio_testes import sessao_global
from .models import Atividade, Bairro


class AtividadeTests(TestCase):
    def setUp(self):
        self.equipe = get_user_model().objects.create_user('operador', is_staff=True)
        sessao_global(self.client, self.equipe)

    def permitir(self, *codigos):
        self.equipe.user_permissions.add(*Permission.objects.filter(
            content_type__app_label='core', codename__in=codigos,
        ))

    def test_cadastro_e_exclusao_sem_conteudo(self):
        self.permitir('add_bairro', 'delete_bairro', 'view_bairro')
        self.client.post(reverse('bairro_cadastro'), {'municipio': 'Natal', 'nome': 'Nome privado', 'descricao': 'Sigilo'})
        pk = Bairro.objects.get(nome='Nome privado').pk
        self.client.post(reverse('bairro_remover', args=[pk]))
        eventos = Atividade.objects.filter(operador_id=self.equipe.pk, recurso='core.bairro', alvo=pk)
        self.assertCountEqual(eventos.values_list('acao', flat=True), ['criar', 'excluir'])
        self.assertNotIn('Nome privado', str(list(eventos.values())))

    def test_admin_nativo(self):
        self.permitir('add_bairro', 'view_bairro')
        self.client.post(reverse('admin:core_bairro_add'), {'nome': 'Teste', 'municipio': 'Natal', 'descricao': 'Exemplo'})
        self.assertTrue(Atividade.objects.filter(acao='criar', recurso='core.bairro',
                                                 alvo=Bairro.objects.get(nome='Teste').pk).exists())

    def test_leitura_restrita_e_sem_edicao(self):
        url = reverse('admin:core_atividade_changelist')
        self.assertEqual(self.client.get(url).status_code, 403)
        self.permitir('view_atividade', 'change_atividade', 'delete_atividade', 'add_atividade')
        self.assertEqual(self.client.get(url).status_code, 200)
        evento = Atividade.objects.filter(acao='negado').first()
        self.assertIsNotNone(evento)
        for operacao in ('change', 'delete'):
            detalhe = reverse('admin:core_atividade_' + operacao, args=[evento.pk])
            self.assertEqual(self.client.post(detalhe).status_code, 403)
        self.assertEqual(self.client.get(reverse('admin:core_atividade_add')).status_code, 403)

    def test_anonima_nao_gera_rastro_da_equipe(self):
        antes = Atividade.objects.count()
        self.client.get(reverse('denuncia_anonima'))
        self.assertEqual(Atividade.objects.count(), antes)
