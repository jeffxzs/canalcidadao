"""Configuração de implantação. Valores privados vêm do ambiente do servidor."""
import os

from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.core.validators import validate_domain_name, validate_email

from .common import *


def obrigatorio(nome):
    valor = os.environ.get(nome, '').strip()
    if not valor:
        raise ImproperlyConfigured(f'Defina {nome} para iniciar em produção.')
    return valor


def porta_smtp():
    try:
        porta = int(os.environ.get('SMTP_PORT', '587'))
    except ValueError:
        porta = 0
    if not 1 <= porta <= 65535:
        raise ImproperlyConfigured('SMTP_PORT deve estar entre 1 e 65535.')
    return porta


DEBUG = False
SECRET_KEY = obrigatorio('DJANGO_SECRET_KEY')
if len(SECRET_KEY) < 50 or len(set(SECRET_KEY)) < 5 or SECRET_KEY.startswith('django-insecure-'):
    raise ImproperlyConfigured('Gere uma DJANGO_SECRET_KEY exclusiva e aleatória para produção.')

ALLOWED_HOSTS = [host.strip().lower() for host in obrigatorio('DJANGO_ALLOWED_HOSTS').split(',')]
for host in ALLOWED_HOSTS:
    try:
        validate_domain_name(host)
    except ValidationError as erro:
        raise ImproperlyConfigured('Use domínios explícitos sem protocolo, caminho ou porta.') from erro

SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 300
TRUST_CADDY = os.environ.get('DJANGO_TRUST_PROXY') == '1'
if TRUST_CADDY:
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

PRIVACIDADE = {
    'responsavel': obrigatorio('CIDADAON_RESPONSAVEL'),
    'contato': obrigatorio('CIDADAON_CONTATO'),
    'retencao': obrigatorio('CIDADAON_RETENCAO'),
}
try:
    validate_email(PRIVACIDADE['contato'])
except ValidationError as erro:
    raise ImproperlyConfigured('Informe um e-mail válido em CIDADAON_CONTATO.') from erro

motor = os.environ.get('DJANGO_DB_ENGINE', 'sqlite')
if motor == 'sqlite':
    banco = Path(obrigatorio('DJANGO_DB_PATH'))
    if not banco.is_absolute() or banco.resolve().is_relative_to(BASE_DIR):
        raise ImproperlyConfigured('Use um caminho absoluto fora do projeto para o banco de produção.')
    DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': banco, 'OPTIONS': SQLITE_OPTIONS}}
elif motor == 'postgresql':
    ca = obrigatorio('PGSSLROOTCERT')
    host = obrigatorio('PGHOST')
    porta = os.environ.get('PGPORT', '5432')
    if not Path(ca).is_absolute() or len(porta) > 5 or not porta.isdecimal() or not 1 <= int(porta) <= 65535:
        raise ImproperlyConfigured('Confira PGPORT e o caminho absoluto de PGSSLROOTCERT.')
    if host.startswith(('/', '@')) or ',' in host:
        raise ImproperlyConfigured('Use um único servidor PostgreSQL por TCP.')
    DATABASES = {'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': obrigatorio('PGDATABASE'),
        'HOST': host, 'PORT': porta,
        'USER': obrigatorio('PGUSER'), 'PASSWORD': obrigatorio('PGPASSWORD'),
        'OPTIONS': {'sslmode': 'verify-full', 'sslrootcert': ca, 'connect_timeout': 5},
    }}
else:
    raise ImproperlyConfigured('DJANGO_DB_ENGINE deve ser sqlite ou postgresql.')

STATIC_ROOT = BASE_DIR / 'staticfiles'

DEFAULT_FROM_EMAIL = obrigatorio('DEFAULT_FROM_EMAIL')
try:
    validate_email(DEFAULT_FROM_EMAIL)
except ValidationError as erro:
    raise ImproperlyConfigured('DEFAULT_FROM_EMAIL deve ser um endereço válido.') from erro

usuario_smtp = os.environ.get('SMTP_USER')
senha_smtp = os.environ.get('SMTP_PASSWORD')
if bool(usuario_smtp) != bool(senha_smtp):
    raise ImproperlyConfigured('Configure SMTP_USER e SMTP_PASSWORD juntos.')
MAILERS = {
    'default': {
        'BACKEND': 'django.core.mail.backends.smtp.EmailBackend',
        'OPTIONS': {
            'host': obrigatorio('SMTP_HOST'),
            'port': porta_smtp(),
            'username': usuario_smtp,
            'password': senha_smtp,
            'use_tls': True,
            'timeout': 10,
        },
    },
}
LIMITES_COMPARTILHADOS = motor == 'postgresql'
