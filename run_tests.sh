#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
PY="${PYTHON:-python3}"
args=()
for arg in "$@"; do
  if [ "$arg" = "--skip-preflight" ]; then
    SKIP_PREFLIGHT=1
  else
    args+=("$arg")
  fi
done
if [ "${SKIP_PREFLIGHT:-0}" != "1" ]; then
  "$PY" scripts/preflight.py --install
fi
"$PY" -m pytest tests/ -q "${args[@]}"
