#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
raiz="$(realpath ..)/homologacao-rn"
export LD_LIBRARY_PATH="$raiz/rpm/usr/lib64${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export PATH="$raiz/rpm/usr/bin:$PATH"
exec psql -X -w -h "$raiz" -p 25489 -U painel -d cidadaon_teste \
    -v ON_ERROR_STOP=1 < <(cat deploy/consulta-homologacao.sql; echo '\watch 5')
