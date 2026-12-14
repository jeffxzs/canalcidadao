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
        from core.models import Bairro, Categoria, Denuncia
        from core.apoio_testes import sessao_equipe
        from django.contrib.auth import get_user_model
        from django.contrib.auth.models import Permission
        from django.test import Client

        call_command('migrate', interactive=False, verbosity=0)
        categoria = Categoria.objects.create(nome='Limpeza')
        bairro = Bairro.objects.get(nome='Centro', municipio='Canguaretama')
        Denuncia.objects.create(
            categoria=categoria, bairro=bairro, anonima=True, status='Recebida',
            endereco='Exemplo', descricao='Mapa de teste', prioridade='Normal',
            latitude='-6.380000', longitude='-35.128890',
        )
        equipe = get_user_model().objects.create_user('mapa-teste', is_staff=True)
        equipe.user_permissions.add(*Permission.objects.filter(
            content_type__app_label='core', codename__in=['view_denuncia', 'ver_mapa'],
        ))
        cliente = Client()
        sessao_equipe(cliente, equipe)
        # Sessão exclusiva da base descartável, sem credenciais da aplicação local.
        (Path(os.environ['CIDADAON_TEST_MAIL']) / 'equipe').write_text(cliente.session.session_key)
        call_command('runserver', '127.0.0.1:8765', use_reloader=False, verbosity=0)


if __name__ == '__main__':
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    main()
