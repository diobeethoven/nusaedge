#!/bin/sh
# Membuat CA lab, sertifikat TLS portal, dan kunci WireGuard saat pertama dijalankan.
# Tidak ada kunci privat yang disimpan di repository.
set -eu
umask 077

if [ ! -f /pki/ca/ca.key ]; then
    openssl req -x509 -newkey rsa:3072 -nodes -days 825 -subj "/CN=NusaEdge Lab CA" \
        -addext "basicConstraints=critical,CA:TRUE" \
        -addext "keyUsage=critical,keyCertSign,cRLSign" \
        -keyout /pki/ca/ca.key -out /pki/ca/ca.crt
    openssl req -newkey rsa:2048 -nodes -subj "/CN=portal.nusa.lab" \
        -keyout /tmp/portal.key -out /tmp/portal.csr
    printf '%s\n' "subjectAltName=DNS:portal.nusa.lab" "extendedKeyUsage=serverAuth" > /tmp/ext
    openssl x509 -req -in /tmp/portal.csr -CA /pki/ca/ca.crt -CAkey /pki/ca/ca.key \
        -CAcreateserial -days 397 -extfile /tmp/ext -out /tmp/portal.crt
    cat /tmp/portal.crt /tmp/portal.key > /pki/lb/portal.pem
    cp /pki/ca/ca.crt /pki/public/ca.crt
    chmod 644 /pki/public/ca.crt
fi

if [ ! -f /wg/hq/private.key ]; then
    wg genkey > /wg/hq/private.key
    wg genkey > /wg/branch/private.key
    wg pubkey < /wg/hq/private.key > /wg/branch/peer.pub
    wg pubkey < /wg/branch/private.key > /wg/hq/peer.pub
fi
echo "PKI dan kunci VPN siap."
