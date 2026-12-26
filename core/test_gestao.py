from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from .apoio_testes import sessao_equipe, sessao_global
from .models import Usuario


class CadastrosTests(TestCase):
    def setUp(self):
        self.operador = get_user_model().objects.create_user('operador', is_staff=True)
        self.operador.user_permissions.add(*Permission.objects.filter(
            content_type__app_label='core',
            codename__in=[f'{acao}_{tipo}' for acao in ('view', 'change', 'add', 'delete')
                          for tipo in ('usuario', 'bairro', 'categoria')],
        ))

    def test_consultas_diretas_de_perfil_omitem_documento_e_senha_legada(self):
        sessao_global(self.client, self.operador)
        perfil = Usuario.objects.create(nome='Teste', cpf='legado', senha_hash='antiga')
        for rota in ('usuario_lista', 'admin:core_usuario_changelist', 'usuario_editar',
                     'admin:core_usuario_change', 'usuario_remover', 'admin:core_usuario_delete'):
            args = [] if rota.endswith(('lista', 'changelist')) else [perfil.pk]
            with self.subTest(rota=rota), CaptureQueriesContext(connection) as consultas:
                resposta = self.client.get(reverse(rota, args=args))
                self.assertEqual(resposta.status_code, 200)
                # A prévia de exclusão do Django também faz JOINs para listar relações.
                diretas = [q for q in consultas if 'FROM "usuario"' in q['sql']]
                self.assertTrue(diretas)
                for consulta in diretas:
                    self.assertNotIn('"usuario"."cpf"', consulta['sql'])
                    self.assertNotIn('"usuario"."senha_hash"', consulta['sql'])

    def test_operador_sem_abrangencia_global_nao_gerencia_cadastros(self):
        sessao_equipe(self.client, self.operador)
        for tipo in ('usuario', 'bairro', 'categoria'):
            for rota in (f'{tipo}_lista', f'{tipo}_cadastro',
                         f'admin:core_{tipo}_changelist', f'admin:core_{tipo}_add'):
                with self.subTest(rota=rota):
                    self.assertEqual(self.client.get(reverse(rota)).status_code, 403)
                    self.assertEqual(self.client.post(reverse(rota), {}).status_code, 403)
