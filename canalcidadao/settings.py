"""Ambiente local usado por manage.py."""
import os
from tempfile import NamedTemporaryFile

from django.core.management.utils import get_random_secret_key

from .common import *


def chave_local():
    destino = BASE_DIR / '.django-local-key'
    if not destino.exists():
        # Publica a chave já completa, inclusive se dois processos iniciarem juntos.
        with NamedTemporaryFile(dir=BASE_DIR, mode='w', prefix='.django-local-key-') as arquivo:
            arquivo.write(get_random_secret_key())
            arquivo.flush()
            try:
                destino.hardlink_to(arquivo.name)
            except FileExistsError:
                pass
    return destino.read_text().strip()


SECRET_KEY = os.environ.get('DJANGO_LOCAL_SECRET_KEY') or chave_local()
DEBUG = True
ALLOWED_HOSTS = ['localhost', '127.0.0.1', '[::1]']

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'OPTIONS': SQLITE_OPTIONS,
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

MAILERS = {
    'default': {'BACKEND': 'django.core.mail.backends.console.EmailBackend'},
}

# O desenvolvimento e os testes repetem envios na mesma origem.
LIMITES_POST = {}
