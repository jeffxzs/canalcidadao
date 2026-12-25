"""Configuração de servidor único, com os mesmos controles de produção."""
from .production import *

MIDDLEWARE = [MIDDLEWARE[0], 'whitenoise.middleware.WhiteNoiseMiddleware', *MIDDLEWARE[1:]]
