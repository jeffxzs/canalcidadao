from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.test import SimpleTestCase

from scripts.backup_verificado import executar


class BackupTests(SimpleTestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.pasta = Path(temp.name) / 'copias'
        self.pasta.mkdir(mode=0o700)
        self.origem = Path(temp.name) / 'origem.sqlite3'
        with closing(sqlite3.connect(self.origem)) as banco:
            banco.executescript("""
                CREATE TABLE denuncia(id INTEGER PRIMARY KEY);
                CREATE TABLE anexo(id INTEGER REFERENCES denuncia(id), conteudo BLOB);
                INSERT INTO denuncia VALUES (1);
                INSERT INTO anexo VALUES (1, X'ABCD');
            """)

    def test_snapshot_privado_recupera_binario_e_preserva_origem(self):
        antes = self.origem.read_bytes()
        resultado = executar(self.origem, self.pasta)
        self.assertEqual(resultado.stat().st_mode & 0o777, 0o600)
        self.assertEqual(antes, self.origem.read_bytes())
        with closing(sqlite3.connect(resultado)) as banco:
            self.assertEqual(banco.execute('SELECT hex(conteudo) FROM anexo').fetchone(), ('ABCD',))

    def test_retencao_explicita_nao_remove_arquivos_alheios(self):
        outro = self.pasta / 'manual.sqlite3'
        outro.touch()
        link = self.pasta / 'cidadaon-20000101T000000000000Z.sqlite3'
        link.symlink_to(outro)
        antigos = [executar(self.origem, self.pasta) for _ in range(3)]
        self.assertTrue(all(p.exists() for p in antigos))
        novo = executar(self.origem, self.pasta, manter=2)
        self.assertEqual(set(self.pasta.iterdir()), {outro, link, antigos[-1], novo})

    def test_falha_na_restauracao_preserva_tudo(self):
        anteriores = {executar(self.origem, self.pasta) for _ in range(3)}
        from scripts.copia_sqlite import copiar

        def falhar(origem, destino):
            if origem != self.origem:
                raise OSError('Disco cheio')
            copiar(origem, destino)

        with patch('scripts.backup_verificado.copiar', side_effect=falhar):
            with self.assertRaises(OSError):
                executar(self.origem, self.pasta, manter=2)
        self.assertEqual(set(self.pasta.iterdir()), anteriores)

    def test_rejeita_pasta_publica_ou_mesma_da_origem(self):
        self.pasta.chmod(0o755)
        for pasta in [self.pasta, self.origem.parent]:
            with self.assertRaises(ValueError):
                executar(self.origem, pasta)

    def test_rejeita_origem_invalida_e_retencao_insuficiente(self):
        with self.assertRaises(ValueError):
            executar(self.origem, self.pasta, manter=1)
        with closing(sqlite3.connect(self.origem)) as banco:
            banco.execute('INSERT INTO anexo VALUES(99, NULL)')
            banco.commit()
        with self.assertRaises(ValueError):
            executar(self.origem, self.pasta)
        self.assertEqual(list(self.pasta.iterdir()), [])

    def test_monitoramento_rejeita_ausencia_atraso_e_corrupcao(self):
        from scripts.verificar_backup import verificar
        import os
        with self.assertRaises(ValueError):
            verificar(self.pasta, 26)
        antiga = executar(self.origem, self.pasta)
        verificar(self.pasta, 26)
        os.utime(antiga, (1, 1))
        with self.assertRaises(ValueError):
            verificar(self.pasta, 26)
        nova = executar(self.origem, self.pasta)
        nova.write_bytes(b'invalido')
        with self.assertRaises(sqlite3.DatabaseError):
            verificar(self.pasta, 26)

    def test_monitoramento_ignora_link_para_outro_arquivo(self):
        from scripts.verificar_backup import verificar
        (self.pasta / 'cidadaon-20000101T000000000000Z.sqlite3').symlink_to(self.origem)
        with self.assertRaises(ValueError):
            verificar(self.pasta, 26)
