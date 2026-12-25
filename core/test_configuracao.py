import os
import secrets
from runpy import run_module
from unittest.mock import patch

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase


class ConfiguracaoProducaoTests(SimpleTestCase):
    def setUp(self):
        self.ambiente = {
            'CIDADAON_CONTATO': 'contato@example.org',
            'CIDADAON_RESPONSAVEL': 'Equipe de teste',
            'CIDADAON_RETENCAO': 'Dados temporários de teste',
            'DJANGO_SECRET_KEY': secrets.token_urlsafe(64),
            'DJANGO_ALLOWED_HOSTS': 'cidadaon.example, www.cidadaon.example',
            'DJANGO_DB_PATH': '/srv/cidadaon/db.sqlite3',
            'SMTP_HOST': 'smtp.example',
            'DEFAULT_FROM_EMAIL': 'avisos@cidadaon.example',
        }

    def carregar(self, **alteracoes):
        with patch.dict(os.environ, {**self.ambiente, **alteracoes}, clear=True):
            return run_module('canalcidadao.production')

    def test_exige_configuracao_explicita(self):
        for variavel in self.ambiente:
            with self.subTest(variavel=variavel), self.assertRaises(ImproperlyConfigured):
                self.carregar(**{variavel: ''})

    def test_recusa_valores_inadequados(self):
        for opcoes in [
            {'DJANGO_ALLOWED_HOSTS': '*'}, {'DJANGO_ALLOWED_HOSTS': 'https://site.example'},
            {'DJANGO_SECRET_KEY': 'curta'}, {'DJANGO_DB_PATH': 'db.sqlite3'},
            {'CIDADAON_CONTATO': 'sem-email'}, {'SMTP_USER': 'teste'}, {'SMTP_PORT': 'abc'},
        ]:
            with self.subTest(campos=list(opcoes)), self.assertRaises(ImproperlyConfigured):
                self.carregar(**opcoes)

    def test_producao_isolada(self):
        config = self.carregar()
        self.assertFalse(config['DEBUG'])
        self.assertTrue(config['SECURE_SSL_REDIRECT'])
        self.assertTrue(config['SESSION_COOKIE_SECURE'])
        self.assertTrue(config['CSRF_COOKIE_SECURE'])
        self.assertEqual(config['ALLOWED_HOSTS'], ['cidadaon.example', 'www.cidadaon.example'])
        self.assertEqual(str(config['DATABASES']['default']['NAME']), self.ambiente['DJANGO_DB_PATH'])
        self.assertTrue(config['MAILERS']['default']['OPTIONS']['use_tls'])
        self.assertNotIn('SECURE_PROXY_SSL_HEADER', config)

    def test_postgres_explicito(self):
        opcoes = dict(DJANGO_DB_ENGINE='postgresql', PGHOST='db.example', PGDATABASE='portal',
                      PGUSER='web', PGPASSWORD='teste', PGSSLROOTCERT='/etc/portal/ca.pem')
        config = self.carregar(**opcoes)['DATABASES']['default']
        self.assertEqual(config['ENGINE'], 'django.db.backends.postgresql')
        self.assertEqual(config['OPTIONS']['sslmode'], 'verify-full')
        for invalido in ({'PGHOST': ''}, {'PGPORT': '0'}, {'DJANGO_DB_ENGINE': 'outro'},
                         {'PGPASSWORD': ''}, {'PGSSLROOTCERT': 'relativo'}):
            with self.assertRaises(ImproperlyConfigured):
                self.carregar(**{**opcoes, **invalido})
