#!/usr/bin/env bash
# Ensaio local. Trabalha somente em uma pasta temporária e usa nomes sintéticos.
set -euo pipefail
export DJANGO_DB_ENGINE=sqlite CIDADAON_RESPONSAVEL='Ensaio local'
export CIDADAON_CONTATO=teste@example.invalid CIDADAON_RETENCAO='Dados temporários deste ensaio.'
cd "$(dirname "$0")/.."
umask 0077
pasta=$(mktemp -d)
pid=''
encerrar() {
    if [[ -n "$pid" ]]; then
        kill "$pid" 2>/dev/null || true
        wait "$pid" || true
    fi
    rm -rf -- "$pasta"
}
trap encerrar EXIT
unset SMTP_USER SMTP_PASSWORD DJANGO_TRUST_PROXY GUNICORN_CMD_ARGS CIDADAON_ALERTAS
export DJANGO_SETTINGS_MODULE=scripts.config_ensaio
export DJANGO_SECRET_KEY="$(python -c 'import secrets;print(secrets.token_urlsafe(64))')"
export DJANGO_ALLOWED_HOSTS=portal.example.org DJANGO_DB_PATH="$pasta/dados.sqlite3"
export DEFAULT_FROM_EMAIL=teste@example.invalid SMTP_HOST=localhost SMTP_PORT=15879
export CIDADAON_EMAIL_TESTE=destino@example.invalid
export CIDADAON_STATIC_TESTE="$pasta/static"
python manage.py migrate --noinput --verbosity 0
python manage.py check --deploy
python manage.py collectstatic --noinput --verbosity 0
python manage.py shell -c 'from scripts.ensaio_operacional import popular; popular(300)'
mkdir "$pasta/copias"
python -m scripts.backup_verificado "$DJANGO_DB_PATH" "$pasta/copias"
python -m scripts.verificar_backup "$pasta/copias" --horas 1
export DJANGO_DB_PATH="$pasta/restaurado.sqlite3"
python scripts/copia_sqlite.py "$pasta"/copias/cidadaon-*.sqlite3 "$DJANGO_DB_PATH"
python manage.py migrate --check
python manage.py shell -c '
from core.models import Denuncia, HistoricoStatus, Anexo
totais = (Denuncia.objects.count(), HistoricoStatus.objects.count(), Anexo.objects.count())
if totais != (300, 225, 30):
    raise SystemExit("Divergência na restauração")
print("Registros, históricos e anexos restaurados:", totais)'
openssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj /CN=portal.example.org \
    -addext 'subjectAltName=DNS:portal.example.org,DNS:localhost,IP:127.0.0.1' -keyout "$pasta/key" -out "$pasta/cert" 2>"$pasta/openssl.log"
python -m scripts.smtp_ensaio "$pasta"
python -m gunicorn --workers 1 --threads 4 --no-control-socket --umask 63 --bind 127.0.0.1:18443 \
    --certfile "$pasta/cert" --keyfile "$pasta/key" canalcidadao.wsgi:application &
pid=$!
for tentativa in {1..30}; do
    kill -0 "$pid"
    if curl --resolve portal.example.org:18443:127.0.0.1 --noproxy '*' -4fs --max-time 2 --cacert "$pasta/cert" https://portal.example.org:18443/saude/ >/dev/null; then break; fi
    sleep 0.3
done
for rota in / /saude/ /saude/prontidao/ /static/core/style.css /static/core/fontes/inter.woff2; do
    codigo=$(curl --resolve portal.example.org:18443:127.0.0.1 --noproxy '*' -4sS --max-time 5 --cacert "$pasta/cert" -o /dev/null -w '%{http_code}' "https://portal.example.org:18443$rota")
    echo "$rota $codigo"
    test "$codigo" = 200
done
