#!/usr/bin/env bash
# Verificação local com a configuração real de cabeçalhos e dois IPs de loopback.
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
pasta=$(mktemp -d)
proxy=''
web=''
encerrar() {
    for pid in "$proxy" "$web"; do
        if [[ -n "$pid" ]]; then
            kill "$pid" 2>/dev/null || true
            wait "$pid" || true
        fi
    done
    rm -rf -- "$pasta"
}
trap encerrar EXIT
export HOME="$pasta" XDG_CONFIG_HOME="$pasta" XDG_DATA_HOME="$pasta"
export CIDADAON_DOMINIO=http://portal.example.org:18680
export DJANGO_SETTINGS_MODULE=scripts.config_ensaio DJANGO_TRUST_PROXY=1 DJANGO_DB_ENGINE=sqlite
export DJANGO_DB_PATH="$pasta/teste.sqlite3" CIDADAON_STATIC_TESTE="$pasta/static"
export DJANGO_ALLOWED_HOSTS=portal.example.org SMTP_HOST=localhost DEFAULT_FROM_EMAIL=teste@example.invalid
export CIDADAON_RESPONSAVEL=Ensaio CIDADAON_CONTATO=teste@example.invalid CIDADAON_RETENCAO=Temporário
export DJANGO_SECRET_KEY="$(python -c 'import secrets;print(secrets.token_urlsafe(64))')"
unset SMTP_USER SMTP_PASSWORD GUNICORN_CMD_ARGS
mkdir "$CIDADAON_STATIC_TESTE"
printf '{\n    admin off\n}\n' >"$pasta/Caddyfile"
sed '/CIDADAON_DOMINIO/a\    bind 127.0.0.1
s/127.0.0.1:8010/127.0.0.1:18681/' deploy/Caddyfile >>"$pasta/Caddyfile"
caddy validate --config "$pasta/Caddyfile"
python manage.py migrate --noinput --verbosity 0
python -m gunicorn --bind 127.0.0.1:18681 --workers 1 --threads 4 --no-control-socket canalcidadao.wsgi:application >"$pasta/web.log" 2>&1 &
web=$!
caddy run --config "$pasta/Caddyfile" >"$pasta/proxy.log" 2>&1 &
proxy=$!
for tentativa in {1..50}; do
    kill -0 "$web" "$proxy"
    if curl --resolve portal.example.org:18680:127.0.0.1 --noproxy '*' -fs --max-time 2 "$CIDADAON_DOMINIO/saude/" >/dev/null; then break; fi
    sleep .2
done
curl --resolve portal.example.org:18680:127.0.0.1 --noproxy '*' -fs --max-time 3 "$CIDADAON_DOMINIO/saude/" >/dev/null
# A falta de CSRF evita qualquer cadastro. A sexta tentativa do mesmo IP deve dar 429.
for rodada in 1 2; do
    inicio=$(date +%s)
    for n in 1 2 3 4 5 6 7; do
        origem=127.0.0.2
        esperado=403
        if [[ "$n" == 6 ]]; then esperado=429; fi
        if [[ "$n" == 7 ]]; then origem=127.0.0.3; fi
        codigo=$(curl --resolve portal.example.org:18680:127.0.0.1 --interface "$origem" --noproxy '*' -sS --max-time 4 -o /dev/null -w '%{http_code}' \
            -H "X-CidadaOn-IP: 192.0.2.$n" -d '' "$CIDADAON_DOMINIO/cadastro/")
        if (( $(date +%s) / 60 != inicio / 60 )); then
            # Reinicia o processo para limpar o cache na virada do minuto.
            kill -HUP "$web"
            sleep 1
            continue 2
        fi
        if [[ "$codigo" != "$esperado" ]]; then
            echo "Tentativa $n recebeu $codigo, esperado $esperado." >&2
            exit 1
        fi
    done
    echo 'Caddy e Django confirmaram cotas independentes e substituição do cabeçalho.'
    exit 0
done
exit 1
