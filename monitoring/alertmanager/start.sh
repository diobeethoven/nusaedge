#!/bin/sh
# Menyusun konfigurasi Alertmanager. Alert selalu dikirim ke server log;
# Telegram aktif hanya jika token dan chat id diisi di .env.
set -eu
CFG=/tmp/alertmanager.yml

cat > "$CFG" <<EOF
route:
  receiver: default
  group_by: [alertname]
  group_wait: 5s
  group_interval: 30s
  repeat_interval: 1h
receivers:
  - name: default
    webhook_configs:
      - url: http://10.10.30.20:8080/alerts
EOF

if [ -n "${TELEGRAM_BOT_TOKEN:-}" ] && [ -n "${TELEGRAM_CHAT_ID:-}" ]; then
    printf '%s' "$TELEGRAM_BOT_TOKEN" > /tmp/telegram.token
    chown nobody /tmp/telegram.token
    chmod 600 /tmp/telegram.token
    cat >> "$CFG" <<EOF
    telegram_configs:
      - bot_token_file: /tmp/telegram.token
        chat_id: ${TELEGRAM_CHAT_ID}
        parse_mode: ""
EOF
    echo "Notifikasi Telegram aktif."
fi
unset TELEGRAM_BOT_TOKEN

amtool check-config "$CFG"
exec su-exec nobody alertmanager --config.file="$CFG" \
    --storage.path=/tmp/alertmanager --cluster.listen-address=
