#!/bin/sh
# Meniru cloud-init: buat host key, publikasikan, dan pasang kunci publik admin.
set -eu
ssh-keygen -A
mkdir -p /pub/hosts
echo "$(hostname) $(cut -d' ' -f1,2 /etc/ssh/ssh_host_ed25519_key.pub)" > "/pub/hosts/$(hostname)"

until [ -s /pub/id_ed25519.pub ]; do sleep 1; done
for user in root deploy intern; do
    home=$(getent passwd "$user" | cut -d: -f6)
    install -d -m 700 -o "$user" -g "$user" "$home/.ssh"
    install -m 600 -o "$user" -g "$user" /pub/id_ed25519.pub "$home/.ssh/authorized_keys"
done

exec /usr/sbin/sshd -D -e
