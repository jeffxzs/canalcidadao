from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest import skipUnless

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.db import connection, connections
from django.test import Client, TransactionTestCase
from django.urls import reverse

from .apoio_testes import sessao_global
from .models import Atividade, Bairro, Categoria, Denuncia, Notificacao, Usuario


@skipUnless(connection.vendor == 'postgresql', 'Disputa de escrita no PostgreSQL')
class ConcorrenciaStatusTests(TransactionTestCase):
    def test_dois_operadores_geram_um_unico_evento(self):
        titular = Usuario.objects.create(nome='Teste', email='teste@example.invalid')
        registro = Denuncia.objects.create(
            usuario=titular, anonima=False, status='Recebida', prioridade='Normal',
            descricao='Teste', endereco='Rua A', bairro=Bairro.objects.create(nome='Teste'),
            categoria=Categoria.objects.create(nome='Teste'),
        )
        url = reverse('admin:core_denuncia_status', args=[registro.pk])
        clientes = []
        for nome in ('um', 'dois'):
            operador = get_user_model().objects.create_user(username=nome, is_staff=True)
            operador.user_permissions.add(*Permission.objects.filter(
                content_type__app_label='core', codename__in=['view_denuncia', 'atualizar_status']))
            cliente = Client()
            sessao_global(cliente, operador)
            clientes.append(cliente)

        encontros = []
        barreira = Barrier(2, action=lambda: encontros.append(True), timeout=10)

        def sincronizar(execute, sql, params, many, context):
            if sql.startswith('UPDATE "denuncia" SET "status"'):
                barreira.wait()
            return execute(sql, params, many, context)

        def mudar(cliente, destino):
            try:
                with connection.execute_wrapper(sincronizar):
                    return cliente.post(url, {'anterior': 'Recebida', 'status': destino,
                                              'justificativa': 'Teste de concorrência'}).status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            respostas = list(pool.map(mudar, clientes, ['Em análise', 'Resolvida']))
        self.assertEqual(respostas, [302, 302])
        self.assertEqual(encontros, [True])
        registro.refresh_from_db()
        evento = registro.historicos.get()
        self.assertEqual(evento.status_novo, registro.status)
        self.assertEqual(Atividade.objects.get(acao='status', alvo=registro.pk).operador_id, evento.operador_id)
        aviso = Notificacao.objects.get(denuncia=registro, usuario=titular, tipo='status')
        self.assertIn(registro.status, aviso.mensagem)
