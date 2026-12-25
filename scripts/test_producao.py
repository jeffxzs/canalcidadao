import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


class ProducaoTests(unittest.TestCase):
    def test_perfil_publico(self):
        with TemporaryDirectory() as pasta:
            ca = Path(pasta, 'ca.pem')
            ca.write_text('teste')
            env = dict(DJANGO_SECRET_KEY='abcdef123456' * 6, DJANGO_ALLOWED_HOSTS='portal.municipio.gov.br',
                       CIDADAON_RESPONSAVEL='Equipe municipal', CIDADAON_CONTATO='ti@municipio.gov.br',
                       CIDADAON_RETENCAO='Prazo aprovado', SMTP_HOST='smtp.municipio.gov.br',
                       DEFAULT_FROM_EMAIL='avisos@municipio.gov.br', DJANGO_DB_ENGINE='postgresql',
                       PGHOST='db.municipio.gov.br', PGUSER='portal', PGDATABASE='portal',
                       PGPASSWORD='teste', PGSSLROOTCERT=str(ca), DJANGO_TRUST_PROXY='1')
            for mudanca in [{}, {'DJANGO_TRUST_PROXY': '0'}, {'DJANGO_ALLOWED_HOSTS': 'teste.example'},
                            {'CIDADAON_CONTATO': 'teste@example.invalid'}, {'PGSSLROOTCERT': str(ca)+'x'},
                            {'DJANGO_DB_ENGINE': 'sqlite', 'DJANGO_DB_PATH': '/tmp/test.sqlite3'}]:
                with self.subTest(mudanca=mudanca):
                    r = subprocess.run([sys.executable, '-c', 'import canalcidadao.publico'],
                                       env={**env, **mudanca}, capture_output=True)
                    if mudanca:
                        self.assertIn(b'ImproperlyConfigured:', r.stderr)
                    else:
                        self.assertEqual(r.returncode, 0, r.stderr)

    def test_copia_parcial_expirada_ou_corrompida(self):
        from scripts.backup_postgres import copiar, conferir
        with TemporaryDirectory() as pasta, patch('scripts.backup_postgres.subprocess.run') as run:
            raiz = Path(pasta)
            run.side_effect = subprocess.CalledProcessError(1, 'pg_dump')
            with self.assertRaises(subprocess.CalledProcessError):
                copiar(raiz)
            self.assertEqual(list(raiz.iterdir()), [])
            def executar(args, **kw):
                if args[0] == 'pg_dump':
                    kw['stdout'].write(b'dados')
            run.side_effect = executar
            copiar(raiz)
            arq, = raiz.glob('*.dump')
            conferir(raiz)
            os.utime(arq, (1, 1))
            with self.assertRaises(ValueError):
                conferir(raiz)
            arq.write_bytes(b'outro')
            with self.assertRaises(ValueError):
                conferir(raiz)
            raiz.chmod(0o755)
            with self.assertRaises(ValueError):
                copiar(raiz)
