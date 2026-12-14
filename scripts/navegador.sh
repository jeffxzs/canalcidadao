#!/usr/bin/env bash
set -euo pipefail
correio=$(mktemp -d)
trap 'rm -rf "$correio"' EXIT
CIDADAON_TEST_MAIL="$correio" PLAYWRIGHT_BROWSERS_PATH=0 playwright test "$@"
