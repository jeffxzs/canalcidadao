"""Servidor exclusivo do Playwright, independente das configurações do operador."""
import os
import signal
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import django
from django.conf import settings
from django.core.management import call_command
from django.core.management.utils import get_random_secret_key

from canalcidadao import common


def main():
    with TemporaryDirectory(prefix='cidadaon-e2e-') as pasta:
        configuracao = {k: v for k, v in vars(common).items() if k.isupper()}
        configuracao.update(
            DEBUG=True, ALLOWED_HOSTS=['127.0.0.1'], SECRET_KEY=get_random_secret_key(),
            LIMITES_POST={},
            MAILERS={'default': {
                'BACKEND': 'django.core.mail.backends.filebased.EmailBackend',
                'OPTIONS': {'file_path': os.environ['CIDADAON_TEST_MAIL']},
            }},
            DATABASES={'default': {
                'ENGINE': 'django.db.backends.sqlite3',
                'NAME': Path(pasta) / 'teste.sqlite3',
            }},
        )
        settings.configure(**configuracao)
        django.setup()
        from core.models import Bairro, Categoria

        call_command('migrate', interactive=False, verbosity=0)
        Bairro.objects.create(nome='Centro')
        Categoria.objects.create(nome='Limpeza')
        call_command('runserver', '127.0.0.1:8765', use_reloader=False, verbosity=0)


if __name__ == '__main__':
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    main()
