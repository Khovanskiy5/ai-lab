#!/bin/zsh
set -eu
cd "${0:A:h}"
export HF_HUB_OFFLINE=1 NUXT_TELEMETRY_DISABLED=1
if [[ ! -x web/node_modules/.bin/nuxt ]]; then
    npm --prefix web ci --no-audit --no-fund
fi
if [[ ! -x .venv/bin/python ]]; then
    printf '%s\n' 'Сначала выполните uv sync --frozen --python 3.14.' >&2
    exit 1
fi
exec .venv/bin/python -m trace_server.dev "$@"
