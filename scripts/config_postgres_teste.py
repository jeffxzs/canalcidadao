"""Somente para um cluster descartável, sem acesso às credenciais de produção."""
import os

from canalcidadao.settings import *

DATABASES = {'default': {
    'ENGINE': 'django.db.backends.postgresql',
    'HOST': os.environ['CIDADAON_TEST_PGHOST'],
    'USER': 'portal',
    'NAME': 'postgres',
    'PASSWORD': os.environ.get('CIDADAON_TEST_PGPASSWORD', ''),
    'TEST': {'NAME': 'test_cidadaon'},
}}
