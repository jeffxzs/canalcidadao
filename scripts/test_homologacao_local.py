import unittest
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.homologacao_local import acompanhar_copia, publicar, pendente


class PainelTests(unittest.TestCase):
    def test_copia_expirada_ou_ausente(self):
        with TemporaryDirectory() as pasta:
            copia = Path(pasta) / 'registro.txt'
            self.assertTrue(pendente(copia))
            publicar(copia, '20261225-000000   Totais')
            self.assertTrue(pendente(copia))
            dump = copia.parent / 'copias' / '20261225-000000.dump'
            dump.parent.mkdir()
            dump.touch()
            self.assertTrue(pendente(copia))
            publicar(dump, 'dados')
            self.assertFalse(pendente(copia))
            self.assertTrue(pendente(copia, agora=copia.stat().st_mtime + 86401))
            self.assertEqual(copia.stat().st_mode & 0o777, 0o600)

    @patch('scripts.homologacao_local.backup', side_effect=OSError('teste'))
    def test_falha_preserva_painel_e_espera_para_repetir(self, backup):
        with TemporaryDirectory() as pasta:
            ultima = Path(pasta) / 'ultima.txt'
            proxima, texto = acompanhar_copia(ultima, 0)
            self.assertIn('pendente', texto)
            acompanhar_copia(ultima, proxima)
            self.assertEqual(backup.call_count, 1)
