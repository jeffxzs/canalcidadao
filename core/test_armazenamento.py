from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import SimpleTestCase

from .verificacoes import verificar_sqlite


class ProtecaoSQLiteTests(SimpleTestCase):
    def setUp(self):
        pasta = TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.arquivo = Path(pasta.name) / 'base.sqlite3'
        self.config = {'ENGINE': 'django.db.backends.sqlite3', 'NAME': self.arquivo}

    def test_arquivo_a_criar_e_banco_privado(self):
        self.assertEqual(verificar_sqlite(self.config), [])
        self.assertFalse(self.arquivo.exists())
        self.arquivo.touch(mode=0o600)
        self.assertEqual(verificar_sqlite(self.config), [])

    def test_arquivo_e_pasta_com_permissoes_abertas(self):
        self.arquivo.touch()
        self.arquivo.chmod(0o644)
        self.arquivo.parent.chmod(0o755)
        avisos = verificar_sqlite(self.config)
        self.assertEqual({aviso.id for aviso in avisos}, {'cidadaon.W001', 'cidadaon.W002'})
        self.assertNotIn(str(self.arquivo), str(avisos))

    def test_rejeita_link_ou_diretorio_como_banco(self):
        self.arquivo.symlink_to(self.arquivo.parent / 'outro')
        self.assertEqual(verificar_sqlite(self.config)[0].id, 'cidadaon.E001')
        self.arquivo.unlink()
        self.arquivo.mkdir()
        self.assertEqual(verificar_sqlite(self.config)[0].id, 'cidadaon.E001')

    def test_pasta_ausente(self):
        self.config['NAME'] = self.arquivo / 'ausente.sqlite3'
        self.assertEqual(verificar_sqlite(self.config)[0].id, 'cidadaon.E002')

    def test_ignora_outros_bancos(self):
        self.assertEqual(verificar_sqlite({'ENGINE': 'django.db.backends.postgresql'}), [])
