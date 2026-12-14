"""Pré-condições de armazenamento no servidor de implantação."""
import os
from pathlib import Path

from django.conf import settings
from django.core import checks


def verificar_sqlite(config):
    if config['ENGINE'] != 'django.db.backends.sqlite3':
        return []
    banco = Path(config['NAME'])
    pasta = banco.parent
    avisos = []
    if not pasta.is_dir() or not os.access(pasta, os.W_OK | os.X_OK):
        return [checks.Error('Diretório do SQLite ausente ou sem acesso de escrita.', id='cidadaon.E002')]
    if pasta.stat().st_mode & 0o077:
        avisos.append(checks.Warning(
            'Diretório do SQLite acessível a outros usuários ou grupos.',
            hint='Use diretório exclusivo do serviço com modo 0700.', id='cidadaon.W001',
        ))
    if banco.is_symlink() or (banco.exists() and (not banco.is_file() or not os.access(banco, os.R_OK | os.W_OK))):
        avisos.append(checks.Error('Use arquivo SQLite regular, legível e gravável, sem link.', id='cidadaon.E001'))
    elif banco.exists() and banco.stat().st_mode & 0o077:
        avisos.append(checks.Warning(
            'Arquivo SQLite com permissões de grupo ou de outros usuários.',
            hint='Confira a propriedade e use modo 0600. Configure umask 0077 no serviço.',
            id='cidadaon.W002',
        ))
    return avisos


@checks.register(checks.Tags.security, deploy=True)
def armazenamento(app_configs, **kwargs):
    if settings.DEBUG:
        return []
    try:
        return verificar_sqlite(settings.DATABASES['default'])
    except OSError:
        return [checks.Error('Falha ao verificar o armazenamento SQLite.', id='cidadaon.E003')]
