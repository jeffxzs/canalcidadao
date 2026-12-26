#!/usr/bin/env bash
# Consulta somente os nomes e versões dos pacotes públicos do projeto.
set -eu
cd "$(dirname "$0")/.."
resultado=0
pip-audit --disable-pip --no-deps --strict -r requirements.lock \
    -r deploy/requirements.txt -r deploy/requirements-postgresql.txt \
    -r deploy/requirements-ensaio.txt || resultado=1
npm audit --ignore-scripts || resultado=1
exit "$resultado"
