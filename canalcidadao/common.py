"""Configurações compartilhadas pelos ambientes do CidadaOn."""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django_otp',
    'django_otp.plugins.otp_totp',
    'core',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'core.middleware.LimitePostMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django_otp.middleware.OTPMiddleware',
    'core.middleware.ExigirSegundoFator',
    'core.atividades.trilha_administrativa',
    'core.middleware.RestringirAdministracao',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'canalcidadao.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'canalcidadao.wsgi.application'


# Password validation
# https://docs.djangoproject.com/en/6.1/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
# https://docs.djangoproject.com/en/6.1/topics/i18n/

LANGUAGE_CODE = 'pt-br'

TIME_ZONE = 'America/Recife'

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/6.1/howto/static-files/

STATIC_URL = 'static/'


LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'inicial'
LOGOUT_REDIRECT_URL = 'inicial'

# Uma evidência por formulário de registro ou resolução.
DATA_UPLOAD_MAX_NUMBER_FILES = 1

LIMITE_LOGIN_CONTA = 10
LIMITES_POST = {
    'retorno': 30,
    'password_reset': 5, 'password_reset_confirm': 10, 'password_change': 10,
    'login': 15, 'admin:login': 15, 'cadastro': 5, 'confirmar_cadastro': 10,
    'denuncia_anonima': 10, 'denuncia_identificada': 10, 'denuncia_consulta': 30,
}

PASSWORD_RESET_TIMEOUT = 30 * 60

# Evita disputa na promoção de leitura para escrita em envios concorrentes.
SQLITE_OPTIONS = {'transaction_mode': 'IMMEDIATE'}

# Mensagens padrão dessas categorias podem carregar tokens, buscas e endereços.
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {'operacao': {'()': 'canalcidadao.logs.RegistroOperacional'}},
    'handlers': {'operacao': {'class': 'logging.StreamHandler', 'formatter': 'operacao'}},
    'loggers': {
        nome: {'handlers': ['operacao'], 'level': 'INFO', 'propagate': False}
        for nome in ('django.server', 'django.request', 'django.security', 'django.contrib.auth')
    },
}
