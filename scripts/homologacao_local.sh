#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
raiz="$(realpath ..)/homologacao-rn"
export PATH="$raiz/venv/bin:$raiz/rpm/usr/bin:$PATH"
export LD_LIBRARY_PATH="$raiz/rpm/usr/lib64${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
exec "$raiz/venv/bin/python" -m scripts.homologacao_local "$@"
