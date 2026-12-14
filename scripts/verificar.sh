#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export DJANGO_SETTINGS_MODULE=canalcidadao.settings
python -m pip check
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
temporario=$(mktemp -d)
trap 'rm -rf "$temporario"' EXIT
export DJANGO_SETTINGS_MODULE=canalcidadao.production
export DJANGO_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(64))')"
export DJANGO_ALLOWED_HOSTS=cidadaon.example DJANGO_DB_PATH="$temporario/db.sqlite3"
export SMTP_HOST=smtp.example DEFAULT_FROM_EMAIL=avisos@cidadaon.example
unset SMTP_USER SMTP_PASSWORD SMTP_PORT DJANGO_TRUST_PROXY
python manage.py check --deploy
python manage.py migrate --noinput --verbosity 0
python manage.py collectstatic --dry-run --noinput --verbosity 0
python scripts/copia_sqlite.py "$DJANGO_DB_PATH" "$temporario/backup"
python scripts/copia_sqlite.py "$temporario/backup" "$temporario/restaurado"
DJANGO_DB_PATH="$temporario/restaurado" python manage.py migrate --check
DJANGO_DB_PATH="$temporario/restaurado" python manage.py shell -c "
from django.test import Client
cliente = Client(HTTP_HOST='cidadaon.example')
for caminho in ('/saude/', '/saude/prontidao/'):
    resposta = cliente.get(caminho, secure=True)
    if resposta.status_code != 200 or resposta.json() != {'estado': 'ok'}:
        raise SystemExit('Falha de disponibilidade na restauração isolada.')
print('Aplicação e leitura da base restaurada disponíveis.')
"
