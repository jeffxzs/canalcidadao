import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4
from unittest import skipUnless

from django.db import connection
from django.test import TransactionTestCase

from scripts.copia_sqlite import copiar
from .models import Bairro, Categoria, Denuncia


@skipUnless(connection.vendor == "sqlite", "Cópia física específica do SQLite")
class RestauracaoTests(TransactionTestCase):
    def test_denuncia_historico_e_anexo_sobrevivem_a_restauracao(self):
        registro = Denuncia.objects.create(
            protocolo=uuid4(), anonima=True, descricao='Exemplo', endereco='Rua de teste',
            categoria=Categoria.objects.create(nome='Limpeza'),
            bairro=Bairro.objects.create(nome='Centro'), prioridade='Normal', status='Em análise',
        )
        registro.historicos.create(status_antigo='Recebida', status_novo=registro.status)
        registro.anexos.create(nome_arquivo='teste.bin', conteudo=b'\x00teste\xff')
        with TemporaryDirectory() as pasta:
            origem, backup, restaurado = [Path(pasta, n) for n in ('origem', 'backup', 'restaurado')]
            with closing(sqlite3.connect(origem)) as disco:
                connection.connection.backup(disco)
            copiar(origem, backup)
            copiar(backup, restaurado)
            with closing(sqlite3.connect(restaurado.as_uri() + '?mode=ro', uri=True)) as db:
                dados = db.execute(
                    'SELECT d.protocolo, d.id_usuario, d.anonima, d.status, '
                    'h.status_antigo, h.status_novo, a.conteudo '
                    'FROM denuncia d JOIN historico_status h USING (id_denuncia) '
                    'JOIN anexo a USING (id_denuncia)'
                ).fetchall()
                self.assertEqual(dados, [(
                    registro.protocolo.hex, None, 1, 'Em análise',
                    'Recebida', 'Em análise', b'\x00teste\xff',
                )])
