#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
compose() {
    docker compose -f docker-compose.yml "$@"
}
cli() {
    compose exec -T n8n n8n "$@" </dev/null
}
case "${1:-}" in
    ice-aktar)
        cli import:workflow --separate --input=/akislar/
        for id in 5 1 2 4; do
            cli publish:workflow --id="KariyerAkis0000$id"
        done
        compose restart n8n
        compose up -d --no-deps --no-recreate --wait n8n
        ;;
    zamanlama-ac)
        cli publish:workflow --id=KariyerAkis00003
        compose restart n8n
        ;;
    zamanlama-kapat)
        cli unpublish:workflow --id=KariyerAkis00003
        compose restart n8n
        ;;
    disa-aktar)
        hedef=${2:?Yeni yedek dizini gerekli}
        test ! -e "$hedef"
        umask 077
        mkdir "$hedef"
        for id in 1 2 3 4 5; do
            cli export:workflow --id="KariyerAkis0000$id" --output="/tmp/akis-$id.json"
            compose cp "n8n:/tmp/akis-$id.json" "$hedef/"
        done
        ;;
    *) echo 'ice-aktar | disa-aktar <yeni-dizin> | zamanlama-ac | zamanlama-kapat'; exit 2 ;;
esac
