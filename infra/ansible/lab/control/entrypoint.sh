#!/bin/sh
# Siapkan kunci SSH dan known_hosts. Verifikasi host key tetap aktif.
set -eu
if [ ! -f /keys/id_ed25519 ]; then
    ssh-keygen -q -t ed25519 -N '' -C ansible@nusaedge -f /keys/id_ed25519
fi
cp /keys/id_ed25519.pub /pub/id_ed25519.pub

mkdir -p ~/.ssh
tries=0
until [ -s /pub/hosts/srv1 ] && [ -s /pub/hosts/srv2 ]; do
    tries=$((tries + 1))
    [ "$tries" -lt 30 ] || { echo "server target belum siap" >&2; exit 1; }
    sleep 1
done
cat /pub/hosts/* > ~/.ssh/known_hosts

exec "$@"
