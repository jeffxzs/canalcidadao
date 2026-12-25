#!/usr/bin/env bash
# Ambiente descartável sem herdar configurações do banco do operador.
set -euo pipefail
cd "$(dirname "$0")/.."
exec env -i PATH="$PATH" LD_LIBRARY_PATH="${LD_LIBRARY_PATH:-}" HOME="$HOME" bash <<'ENSAIO'
set -eu
umask 077
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
export PGUSER=portal PGHOST=127.0.0.1 PGPORT=25497 PGDATABASE=portal PGSSLMODE=verify-full PGSSLROOTCERT="$d/ca.pem" CIDADAON_BACKUPS="$d/copias"
mkdir "$CIDADAON_BACKUPS"
export PGPASSWORD=$(openssl rand -hex 24)
echo "$PGPASSWORD" >"$d/senha"
iniciar_cluster() {
    cluster="$d/$1"
    initdb -D "$cluster" -U portal --locale=C.UTF-8 -E UTF8 --auth-host=scram-sha-256 --auth-local=scram-sha-256 --pwfile="$d/senha" > /dev/null
    openssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj /CN=localhost -addext subjectAltName=IP:127.0.0.1 -keyout "$d/key" -out "$PGSSLROOTCERT" 2>/dev/null
    pg_ctl -D "$cluster" -l "$d/log" -o "-k $d -h 127.0.0.1 -p $PGPORT -c ssl=on -c ssl_cert_file=$PGSSLROOTCERT -c ssl_key_file=$d/key" -w start || { cat "$d/log"; exit 1; }
    trap 'pg_ctl -D "$cluster" -m fast -w stop && rm -rf "$d"' EXIT
}

iniciar_cluster origem
createdb portal
export DJANGO_SETTINGS_MODULE=canalcidadao.publico DJANGO_TRUST_PROXY=1 DJANGO_DB_ENGINE=postgresql
export DJANGO_SECRET_KEY=$(openssl rand -hex 48) DJANGO_ALLOWED_HOSTS=portal.municipio.gov.br
export CIDADAON_CONTATO=ti@municipio.gov.br CIDADAON_RESPONSAVEL=Ensaio CIDADAON_RETENCAO=Ensaio
export DEFAULT_FROM_EMAIL=avisos@municipio.gov.br SMTP_HOST=smtp.municipio.gov.br
export STATIC_TESTE="$d/static"
python manage.py shell <<'PYTHON'
from django.conf import settings
from django.core.management import call_command
import os
settings.STATIC_ROOT = os.environ['STATIC_TESTE']
call_command('collectstatic', interactive=False, verbosity=0)
PYTHON
python manage.py check --deploy
python manage.py migrate --noinput -v 0
# Processos independentes precisam enxergar a mesma janela de tentativas.
for esperado in 1 2; do
    python manage.py shell -c "from core.middleware import contar; assert contar('ensaio:conta', 10) == $esperado"
done
python manage.py shell -c "from core.middleware import contar; assert contar('ensaio:outra', 12) == 1"
python manage.py shell -c "from scripts.ensaio_operacional import popular; popular(300)"
contagens="SELECT (SELECT count(*) FROM bairro), (SELECT count(*) FROM denuncia),
    (SELECT count(*) FROM historico_status), (SELECT count(*) FROM anexo)"
antes=$(psql -XAtc "$contagens")
test "${antes#*|}" = '300|225|30'
origem=$(psql -XAtc "SELECT system_identifier FROM pg_control_system()")
python -m scripts.backup_postgres copiar

# A origem permanece desligada durante a recuperação.
pg_ctl -D "$cluster" -m fast -w stop
trap 'rm -rf "$d"' EXIT
iniciar_cluster destino
destino=$(psql -XAt -d postgres -c "SELECT system_identifier FROM pg_control_system()")
test "$origem" != "$destino"
python -m scripts.backup_postgres conferir
createdb restauracao
pg_restore -e -d restauracao "$d"/copias/*.dump
test "$antes" = "$(psql -XAt -d restauracao -c "$contagens")"
echo "Recuperação em cluster independente (bairros, denúncias, históricos, fotos): $antes"
PGDATABASE=restauracao python manage.py migrate --check
PGDATABASE=restauracao python manage.py shell <<'PYTHON'
import os
from django.conf import settings
from django.test import Client
settings.STATIC_ROOT = os.environ['STATIC_TESTE']
cliente = Client(HTTP_HOST='portal.municipio.gov.br')
for rota in ('/saude/prontidao/', '/static/admin/css/base.css'):
    resposta = cliente.get(rota, secure=True)
    print(rota, resposta.status_code)
    if resposta.status_code != 200:
        raise SystemExit(1)
    resposta.close()
PYTHON
unset DJANGO_SETTINGS_MODULE
CIDADAON_TEST_PGHOST=127.0.0.1 CIDADAON_TEST_PGPASSWORD="$PGPASSWORD" python manage.py test --settings=scripts.config_postgres_teste --noinput
ENSAIO
