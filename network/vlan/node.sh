#!/bin/sh
# Membuat sub-interface bertag di atas eth0. eth0 sendiri tidak diberi alamat.
set -eu
ip addr flush dev eth0

add_vlan() {  # add_vlan <id> <alamat/prefix>
    ip link add link eth0 name "eth0.$1" type vlan id "$1"
    ip addr add "$2" dev "eth0.$1"
    ip link set "eth0.$1" up
}

if [ "${ROLE:-host}" = "router" ]; then
    add_vlan 10 172.31.10.1/24
    add_vlan 20 172.31.20.1/24
    add_vlan 30 172.31.30.1/24
    nft -f /vlan/router.nft
else
    add_vlan "$VLAN" "$ADDR"
    ip route add default via "$GATEWAY"
    # Layanan contoh agar bisa diuji dengan curl.
    if [ "$VLAN" = "20" ]; then
        (while true; do printf 'HTTP/1.0 200 OK\r\n\r\nserver-vlan20\n' | nc -l -p 80; done) &
    fi
fi
exec sleep infinity
