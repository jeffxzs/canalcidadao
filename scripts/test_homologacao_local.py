import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.homologacao_local import publicar, pendente


class PainelTests(unittest.TestCase):
    def test_copia_expirada_ou_ausente(self):
        with TemporaryDirectory() as pasta:
            copia = Path(pasta) / 'registro.txt'
            self.assertTrue(pendente(copia))
            publicar(copia, 'ok')
            self.assertFalse(pendente(copia))
            self.assertTrue(pendente(copia, agora=copia.stat().st_mtime + 86401))
            self.assertEqual(copia.stat().st_mode & 0o777, 0o600)
