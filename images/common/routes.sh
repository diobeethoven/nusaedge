#!/bin/sh
# Pasang rute statis dan resolver, lalu jalankan proses utama.
# Di VM nanti peran ini digantikan netplan (dikelola Ansible).
set -eu
for r in ${ROUTES:-}; do
    ip route replace "${r%%=*}" via "${r#*=}"
done
if [ -n "${RESOLVER:-}" ]; then
    echo "nameserver ${RESOLVER}" > /etc/resolv.conf
fi
exec "$@"
