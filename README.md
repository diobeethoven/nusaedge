# NusaEdge

Lab infrastruktur multi-site (kantor pusat + cabang): firewall nftables, NAT, VPN WireGuard, DNS internal, load balancer TLS, monitoring, alerting, log terpusat, IPS, dan uji otomatis. Seluruhnya berupa kode dalam satu repository.

> **Status:** seluruh modul lulus uji otomatis dalam versi lab ringan. Belum diuji: dashboard Grafana, pengiriman Telegram, playbook pada VM sungguhan, dan `terraform apply` ke cloud sungguhan.

## Kebutuhan

- Docker Engine 28 atau lebih baru (Docker Desktop di Windows/macOS, atau Linux)
- Python 3.9+ untuk pengujian

## Modul dan pengujian

Setiap lab berdiri sendiri; jalankan satu per satu agar ringan.

| Modul | Perintah uji |
|---|---|
| Jaringan multi-site, monitoring, IPS, korelasi log | `docker compose up -d --build` lalu `python tests/verify.py` |
| Backup dan disaster recovery (menghapus volume lab utama) | `python ops/verify_dr.py` |
| VLAN 802.1Q | `python network/vlan/verify.py` |
| Ansible hardening | `python infra/ansible/verify.py` |
| Kubernetes (k3s, RAM ±500 MB) | `python kubernetes/verify.py` |
| Terraform (tanpa akun cloud) | lihat di bawah |

## Menjalankan

```bash
cp .env.example .env          # lalu isi GRAFANA_ADMIN_PASSWORD
docker compose up -d --build
python tests/verify.py
```

Mode default hemat resource (tanpa Grafana). Untuk menyalakan dashboard:

```bash
docker compose --profile dashboard up -d
```

| Layanan | Alamat |
|---|---|
| Grafana, opsional (user `admin`) | http://localhost:3000 |
| Prometheus dan alert | http://localhost:9090/alerts |

Coba portal dari kantor cabang:

```bash
docker compose exec branch-client curl --cacert /pki/ca.crt https://portal.nusa.lab/
```

## Log, alert, dan IPS

```bash
docker compose exec logserver tail -n 20 /logs/events.log   # log HAProxy, DNS, IPS
docker compose exec logserver tail -n 20 /logs/alerts.log   # alert yang terkirim
docker compose exec logserver tail -n 20 /logs/incidents.log # hasil korelasi log
docker compose exec fw-hq nft list set inet nusa blocklist  # IP yang diblokir
docker compose exec fw-hq nft flush set inet nusa blocklist # cabut semua blokir
```

### Notifikasi Telegram (opsional)

1. Di Telegram, buka `@BotFather`, kirim `/newbot`, lalu simpan token-nya.
2. Kirim satu pesan ke bot Anda, buka `https://api.telegram.org/bot<TOKEN>/getUpdates`, ambil nilai `chat.id`.
3. Isi `TELEGRAM_BOT_TOKEN` dan `TELEGRAM_CHAT_ID` di `.env`.
4. Jalankan `docker compose up -d alertmanager`.

## Ansible: konfigurasi dan hardening server

Dua server Debian (container pengganti VM) yang awalnya sengaja lemah, lalu diperbaiki Ansible. Lab ini terpisah dari lab jaringan.

```bash
python infra/ansible/verify.py     # reset lab, jalankan playbook, uji hasilnya
docker compose -f infra/ansible/compose.yaml run --rm control                  # jalankan playbook lagi
docker compose -f infra/ansible/compose.yaml --profile tools down -v           # hapus lab Ansible
```

Untuk VM sungguhan, salin `infra/ansible/inventory/vm.example.yml` dan sesuaikan alamatnya.

## Kubernetes

```bash
python kubernetes/verify.py
docker compose -f kubernetes/compose.yaml down -v    # matikan klaster
```

## Terraform

Uji memakai provider tiruan, tanpa akun dan tanpa biaya:

```bash
cd infra/terraform
terraform init -backend=false && terraform validate && terraform test
```

Membuat server sungguhan **berbayar**: set `DIGITALOCEAN_TOKEN`, lalu `terraform apply` dengan `ssh_public_key` dan `admin_cidrs`.

## Backup

```bash
export BACKUP_PASSPHRASE='ganti-dengan-passphrase-panjang'
python ops/backup.py backup backups/lab.enc
```

## Berhenti

```bash
docker compose --profile dashboard down        # hentikan, kunci dan sertifikat tetap ada
docker compose --profile dashboard down -v     # hapus juga kunci dan sertifikat
```

## Dokumentasi

- [Blueprint: arsitektur, topologi, roadmap, pengujian](docs/BLUEPRINT.md)

## Troubleshooting

| Gejala | Periksa |
|---|---|
| Container tidak saling terhubung lintas subnet | `docker version` harus 28+ |
| `Pool overlaps` saat `up` | Subnet `10.10.x`/`10.20.x` sudah dipakai network lain |
| Port 3000/9090 terpakai | Ubah `GRAFANA_PORT`/`PROMETHEUS_PORT` di `.env` |
| Tunnel tidak handshake | `docker compose exec fw-branch wg show` |
| Melihat aturan firewall | `docker compose exec fw-hq nft list table inet nusa` |
