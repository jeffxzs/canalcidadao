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


class AmbienteTests(unittest.TestCase):
    def test_ambiente_da_equipe_fixa_banco_local(self):
        from scripts.homologacao_local import ambiente_local
        with patch('pathlib.Path.read_text', return_value='teste'), patch.dict(
            'os.environ', PGHOST='externo', PGDATABASE='outro', PGPORT='5432', PGSERVICE='externo'
        ):
            env = ambiente_local()
        self.assertEqual((env['PGHOST'], env['PGPORT'], env['PGDATABASE']),
                         ('127.0.0.1', '25489', 'cidadaon_teste'))
        self.assertNotIn('PGSERVICE', env)


class ServidorTests(unittest.TestCase):
    def test_diagnostico_exige_escuta_local_em_todas_as_portas(self):
        from scripts.verificar_servidor import conferir_portas
        linhas = [f'LISTEN 0 100 127.0.0.1:{porta} 0.0.0.0:*' for porta in (25489, 18443, 18010, 15889)]
        conferir_portas(linhas)
        for caso in (linhas[1:], linhas + ['LISTEN 0 100 [::]:25489 [::]:*']):
            with self.assertRaises(RuntimeError):
                conferir_portas(caso)
