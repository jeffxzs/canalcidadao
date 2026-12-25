#!/usr/bin/env bash
set -euo pipefail
export DJANGO_DB_ENGINE=sqlite CIDADAON_RESPONSAVEL='Ensaio local'
export CIDADAON_CONTATO=teste@example.invalid CIDADAON_RETENCAO='Dados temporários deste ensaio.'
cd "$(dirname "$0")/.."
export DJANGO_SETTINGS_MODULE=canalcidadao.settings
python -m pip check
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
python -m scripts.ensaio_operacional --total 120 --amostras 2 --rodadas 2
temporario=$(mktemp -d)
trap 'rm -rf "$temporario"' EXIT
export DJANGO_SETTINGS_MODULE=canalcidadao.production
export DJANGO_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(64))')"
export DJANGO_ALLOWED_HOSTS=cidadaon.example DJANGO_DB_PATH="$temporario/db.sqlite3"
export SMTP_HOST=smtp.example DEFAULT_FROM_EMAIL=avisos@cidadaon.example
unset SMTP_USER SMTP_PASSWORD SMTP_PORT DJANGO_TRUST_PROXY
umask 0077
python manage.py migrate --noinput --verbosity 0
python manage.py check --deploy
python manage.py collectstatic --dry-run --noinput --verbosity 0
mkdir -m 700 "$temporario/copias"
python -m scripts.backup_verificado "$DJANGO_DB_PATH" "$temporario/copias"
python -m scripts.verificar_backup "$temporario/copias" --horas 1
python scripts/copia_sqlite.py "$temporario"/copias/cidadaon-*.sqlite3 "$temporario/restaurado"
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
