"""Servidor público com Caddy, WhiteNoise e PostgreSQL."""
from .homologacao import *


def validar_destino():
    banco = DATABASES['default']
    if motor != 'postgresql' or not TRUST_CADDY:
        raise ImproperlyConfigured('O perfil público exige PostgreSQL e DJANGO_TRUST_PROXY=1.')
    if not Path(banco['OPTIONS']['sslrootcert']).is_file():
        raise ImproperlyConfigured('Certificado raiz do PostgreSQL ausente.')
    destinos = [*ALLOWED_HOSTS, MAILERS['default']['OPTIONS']['host'],
                DEFAULT_FROM_EMAIL.split('@')[-1], PRIVACIDADE['contato'].split('@')[-1]]
    for destino in destinos:
        nome = destino.lower().rstrip('.')
        if ('.' not in nome or nome.endswith(('.invalid', '.test', '.example', '.localhost', '.local'))
                or nome in ('example.com', 'example.org', 'example.net', '127.0.0.1')):
            raise ImproperlyConfigured('Substitua domínios locais e de exemplo antes de publicar.')


validar_destino()
