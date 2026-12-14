#!/bin/sh
# Собираем в отдельном каталоге, не изменяя кэш работающего Nuxt.
set -eu
cd "$(dirname "${0}")/.."
root=${PWD}
base=${NUXT_APP_BASE_URL:-/ai-lab/}
case "${base}" in
    *[!a-zA-Z0-9_/-]* | *//*)
        printf 'Некорректный путь сайта: %s\n' "${base}" >&2
        exit 1
        ;;
    / | /*/) ;;
    *)
        printf 'Укажите путь вида /ai-lab/ или /\n' >&2
        exit 1
        ;;
esac
mkdir -p dist
stage=$(mktemp -d "${root}/dist/preview.XXXXXXXX")
trap 'rm -rf "${stage}"' EXIT
export VITE_TRACE_DEMO=1 NUXT_APP_BASE_URL="${base}" NUXT_TELEMETRY_DISABLED=1
case "${1:-}" in
    --widget)
        target=widget
        out=${stage}/widget
        (cd web && node_modules/.bin/nuxt prepare &&
            node_modules/.bin/vite build --config vite.widget.ts --outDir "${out}" --emptyOutDir)
        test -s "${out}/trace.js" && test -s "${out}/trace.css" || exit 1
        ;;
    '')
        target=demo
        mkdir -p "${stage}/web/public"
        cp -R web/app web/nuxt.config.ts web/tsconfig.json web/package.json "${stage}/web/"
        cp -R web/public/fonts "${stage}/web/public/"
        ln -s "${root}/web/node_modules" "${stage}/web/node_modules"
        (cd "${stage}/web" && node_modules/.bin/nuxt generate)
        out=${stage}/web/.output/public
        test -s "${out}/index.html"
        ;;
    *) printf 'Использование: sh scripts/demo.sh [--widget]\n' >&2; exit 1 ;;
esac
if grep -r -q -F 'ws://127.0.0.1:8789' "${out}"; then
    printf '%s\n' 'В сборку попал локальный транспорт.' >&2
    exit 1
fi
mkdir -p "${out}/recordings"
for name in add subtract multiply; do
    gzip -dc "recordings/${name}.json.gz" > "${out}/recordings/${name}.json"
done
if test -e "dist/${target}"; then mv "dist/${target}" "${stage}/previous"; fi
mv "${out}" "dist/${target}"
printf 'Статика: dist/%s · путь на сайте: %s\n' "${target}" "${base}"
