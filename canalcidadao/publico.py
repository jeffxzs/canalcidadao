"""Servidor público com Caddy, WhiteNoise e PostgreSQL."""
from ipaddress import ip_address
import ssl

from django.core.exceptions import ValidationError
from django.core.validators import validate_domain_name

from .homologacao import *


def validar_destino_publico(destino):
    nome = destino.lower().removesuffix('.')
    try:
        ip = ip_address(nome)
    except ValueError:
        try:
            validate_domain_name(nome)
        except ValidationError as erro:
            raise ImproperlyConfigured('Informe um domínio válido, sem protocolo ou porta.') from erro
        reservados = ('invalid', 'test', 'example', 'localhost', 'local',
                      'example.com', 'example.net', 'example.org')
        if not any(nome == sufixo or nome.endswith('.' + sufixo) for sufixo in reservados):
            return
    else:
        if not (ip.is_loopback or ip.is_unspecified):
            return
    raise ImproperlyConfigured('Substitua domínios locais e de exemplo antes de publicar.')


def validar_destino():
    banco = DATABASES['default']
    if motor != 'postgresql' or not TRUST_CADDY:
        raise ImproperlyConfigured('O perfil público exige PostgreSQL e DJANGO_TRUST_PROXY=1.')
    if not Path(banco['OPTIONS']['sslrootcert']).is_file():
        raise ImproperlyConfigured('Certificado raiz do PostgreSQL ausente.')
    try:
        ssl.create_default_context(cafile=banco['OPTIONS']['sslrootcert'])
    except OSError as erro:
        raise ImproperlyConfigured('Não foi possível carregar o certificado do PostgreSQL.') from erro
    destinos = [*ALLOWED_HOSTS, MAILERS['default']['OPTIONS']['host'],
                DEFAULT_FROM_EMAIL.split('@')[-1], PRIVACIDADE['contato'].split('@')[-1]]
    for destino in destinos:
        validar_destino_publico(destino)


validar_destino()
