#!/bin/sh
# Router/firewall: WireGuard + nftables + node_exporter.
# Pemakaian: router.sh hq|branch
set -eu
SITE="$1"

# Urutan eth0..ethN di Docker tidak dijamin, jadi cari interface lewat subnetnya.
iface() {
    name=$(ip -o -4 addr show | awk -v p="$1" 'index($4, p) == 1 {print $2; exit}')
    [ -n "$name" ] || { echo "interface untuk subnet $1 tidak ditemukan" >&2; exit 1; }
    echo "$name"
}

ip link add wg0 type wireguard
wg set wg0 private-key /wg/private.key listen-port 51820
PEER=$(cat /wg/peer.pub)

if [ "$SITE" = "hq" ]; then
    wg set wg0 peer "$PEER" allowed-ips 10.99.0.2/32,10.20.10.0/24
    ip addr add 10.99.0.1/30 dev wg0
    ip link set wg0 up
    ip route add 10.20.10.0/24 dev wg0
    DEFS="define WAN = \"$(iface 10.10.0.)\"
define DMZ = \"$(iface 10.10.10.)\"
define SRV = \"$(iface 10.10.20.)\"
define MGMT = \"$(iface 10.10.30.)\""
else
    wg set wg0 peer "$PEER" endpoint 10.10.0.10:51820 persistent-keepalive 25 \
        allowed-ips 10.99.0.1/32,10.10.10.0/24,10.10.20.0/24,10.10.30.0/24
    ip addr add 10.99.0.2/30 dev wg0
    ip link set wg0 up
    for net in 10.10.10.0/24 10.10.20.0/24 10.10.30.0/24; do
        ip route add "$net" dev wg0
    done
    DEFS="define WAN = \"$(iface 10.10.0.)\"
define LAN = \"$(iface 10.20.10.)\""
fi

# Hanya tabel "nusa" yang dikelola; jangan "flush ruleset" karena Docker
# memakai tabelnya sendiri untuk DNS internal.
{ echo "$DEFS"; cat "/etc/nusa/${SITE}.nft"; } | nft -f -

# Ekspor counter paket yang ditolak firewall ke Prometheus.
mkdir -p /run/nusa
if [ "$SITE" = "hq" ]; then
    syslogd -R 10.10.30.20:514
fi
(
    known=""
    while true; do
        if [ "$SITE" = "hq" ]; then
            blocked=$(nft -j list set inet nusa blocklist | jq -r '
                .nftables[] | .set // empty | .elem // [] | .[] |
                if type == "object" then .elem.val else . end')
            for ip in $blocked; do
                case " $known " in
                    *" $ip "*) ;;
                    *) logger -t fw-hq "IPS: memblokir $ip (port scan)" ;;
                esac
            done
            known=$(echo $blocked)
            { echo "# TYPE nusa_blocked_ips gauge"
              echo "nusa_blocked_ips $(echo $blocked | wc -w)"; } > /run/nusa/ips.tmp
            mv /run/nusa/ips.tmp /run/nusa/ips.prom
        fi
        nft -j list counters table inet nusa | jq -r '
            "# TYPE nusa_firewall_dropped_packets_total counter",
            (.nftables[] | .counter // empty |
             "nusa_firewall_dropped_packets_total{chain=\"\(.name)\"} \(.packets)")
        ' > /run/nusa/fw.tmp && mv /run/nusa/fw.tmp /run/nusa/firewall.prom
        sleep 5
    done
) &

exec node_exporter --collector.textfile.directory=/run/nusa
