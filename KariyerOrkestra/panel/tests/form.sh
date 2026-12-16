#!/bin/sh
set -eu
# Yalnızca geçici bir ağda, boş /veri ile.
ag=ko-form-$$
docker network create --internal "$ag" >/dev/null
temizle() {
    for servis in panel orkestrator cv-profil; do
        docker stop -t 2 "$ag-$servis" >/dev/null || true
    done
    docker network rm "$ag" >/dev/null || true
}
trap temizle EXIT
for servis in cv-profil orkestrator panel; do
    docker run --rm --network "$ag" --network-alias "$servis" --name "$ag-$servis" --read-only --cap-drop ALL \
       --tmpfs /tmp:mode=1777 --tmpfs /veri:uid=10001,gid=10001,mode=0700 \
       -d "${COMPOSE_PROJECT_NAME:-kariyer-ajansi-v2}-$servis" >/dev/null
done
docker run --rm --network "$ag" -e NO_PROXY=panel -e no_proxy=panel --cap-drop ALL --security-opt=no-new-privileges -i ko-tarayici node --input-type=module < panel/tests/profil.mjs
