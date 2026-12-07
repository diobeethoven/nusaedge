<div align="center">

# 🛡️ NusaEdge

### Infrastruktur multi-site yang aman, termonitor, dan teruji otomatis

Kantor pusat dan cabang lengkap dengan firewall, VPN, high availability, deteksi serangan,
dan pemulihan bencana. Semuanya berupa kode, dan bisa dijalankan di satu laptop.

[![ci](https://github.com/diobeethoven/nusaedge/actions/workflows/ci.yml/badge.svg)](https://github.com/diobeethoven/nusaedge/actions/workflows/ci.yml)
![Linux](https://img.shields.io/badge/Linux-FCC624?logo=linux&logoColor=black)
![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)
![Kubernetes](https://img.shields.io/badge/k3s-326CE5?logo=kubernetes&logoColor=white)
![Ansible](https://img.shields.io/badge/Ansible-EE0000?logo=ansible&logoColor=white)
![Terraform](https://img.shields.io/badge/Terraform-7B42BC?logo=terraform&logoColor=white)
![WireGuard](https://img.shields.io/badge/WireGuard-88171A?logo=wireguard&logoColor=white)
![Prometheus](https://img.shields.io/badge/Prometheus-E6522C?logo=prometheus&logoColor=white)

[Masalah](#-masalah-yang-diselesaikan) •
[Arsitektur](#-arsitektur) •
[Mulai cepat](#-mulai-cepat) •
[Demo](#-skenario-demo) •
[Modul](#-modul) •
[Blueprint](docs/BLUEPRINT.md)

</div>

---

## 🎯 Masalah yang diselesaikan

Sekolah, klinik, ritel, dan usaha bercabang sering menghadapi hal yang sama:

| Masalah | Jawaban NusaEdge |
|---|---|
| Semua perangkat berada di satu jaringan | Segmentasi DMZ, server, management, dan VLAN dengan kebijakan *default deny* |
| Server dibuka langsung ke internet | Hanya load balancer yang terekspos; cabang masuk lewat VPN |
| Satu server mati, layanan berhenti | Load balancer dengan health check dan failover otomatis |
| Serangan baru diketahui belakangan | IPS memblokir port scanner, log dikorelasikan menjadi insiden |
| Konfigurasi manual dan sulit diulang | Seluruhnya kode, diuji CI pada setiap push |
| Data hilang saat terjadi bencana | Backup terenkripsi dengan simulasi pemulihan |

## 🗺 Arsitektur

```mermaid
flowchart LR
    NET(("Internet<br/>simulasi"))

    subgraph BR["🏬 Cabang · 10.20.10.0/24"]
        CL[Klien]
        FWB[Firewall cabang]
    end

    subgraph HQ["🏢 Kantor pusat"]
        FW[Firewall + IPS<br/>nftables]
        subgraph DMZ["DMZ · 10.10.10.0/24"]
            LB[HAProxy<br/>TLS + rate limit]
        end
        subgraph SRV["Server · 10.10.20.0/24"]
            W1[web1]
            W2[web2]
            DNS[DNS internal]
        end
        subgraph MGMT["Management · 10.10.30.0/24"]
            PROM[Prometheus]
            AM[Alertmanager]
            LOG[Server log<br/>+ korelasi]
        end
    end

    CL --> FWB
    FWB <==>|VPN WireGuard| FW
    NET -->|hanya 80 dan 443| FW
    FW --> LB
    LB --> W1
    LB --> W2
    FW -.syslog.-> LOG
    LB -.syslog.-> LOG
    DNS -.syslog.-> LOG
    PROM --> AM
    LOG --> AM
```

## ✨ Fitur

| | |
|---|---|
| 🔥 **Firewall dan NAT** | nftables *default deny*, DNAT, masquerade |
| 🔐 **VPN site-to-site** | WireGuard dengan *kill switch* anti-bocor |
| ⚖️ **High availability** | HAProxy, TLS 1.2+, HSTS, rate limit |
| 🚨 **Deteksi dan respons** | IPS otomatis, korelasi insiden, Alertmanager |
| 📊 **Observability** | Prometheus, Blackbox probe, Grafana (opsional) |
| 🧱 **Segmentasi L2** | VLAN 802.1Q dengan routing antar-VLAN |
| 🤖 **Otomasi** | Ansible SSH hardening, Terraform untuk cloud |
| ☸️ **Orkestrasi** | k3s, NetworkPolicy, Pod Security, rolling update |
| 💾 **Ketahanan** | Backup AES-256 dan disaster recovery |

## 🚀 Mulai cepat

**Kebutuhan:** Docker Engine 28+ (Docker Desktop atau Linux) dan Python 3.9+.

```bash
git clone https://github.com/diobeethoven/nusaedge.git
cd nusaedge
cp .env.example .env          # isi GRAFANA_ADMIN_PASSWORD
docker compose up -d --build
python tests/verify.py
```

> 💡 **Hemat resource:** container lab utama memakai sekitar 130 MB RAM (di luar Docker sendiri).

Cuplikan hasil uji:

```text
== Segmentasi dan firewall ==
[LULUS] Publik TIDAK bisa menembus ke server
[LULUS] Cabang TIDAK bisa langsung ke backend
== Failover ==
[LULUS] web1 mati, portal tetap melayani lewat web2
[LULUS] VPN mati: kill switch menahan kebocoran ke WAN
== IPS dan notifikasi ==
[LULUS] Port scanner diblokir: portal pun tidak bisa diakses
```

| Layanan | Alamat |
|---|---|
| Prometheus dan alert | http://localhost:9090/alerts |
| Grafana, opsional (user `admin`) | http://localhost:3000 |

```bash
docker compose --profile dashboard up -d    # menyalakan Grafana
```

## 🎬 Skenario demo

**1. Cabang mengakses portal lewat VPN.** Jalankan beberapa kali, web1 dan web2 bergantian.

```bash
docker compose exec branch-client curl --cacert /pki/ca.crt https://portal.nusa.lab/
```

**2. Server mati, layanan tetap jalan.**

```bash
docker compose stop web1
docker compose exec branch-client curl --cacert /pki/ca.crt https://portal.nusa.lab/
docker compose start web1
```

**3. Penyerang melakukan port scan dan langsung diblokir.**

```bash
docker compose exec outsider sh -c 'for p in $(seq 8000 8030); do curl -s -m 0.2 http://10.10.20.11:$p/; done'
docker compose exec fw-hq nft list set inet nusa blocklist
docker compose exec logserver tail -n 5 /logs/incidents.log
```

Blokir lepas sendiri setelah 5 menit, atau cabut manual:

```bash
docker compose exec fw-hq nft flush set inet nusa blocklist
```

## 🧩 Modul

Setiap lab berdiri sendiri. Jalankan satu per satu agar tetap ringan.

| Modul | Yang dibuktikan | Perintah | Tes |
|---|---|---|:---:|
| [Jaringan multi-site](compose.yaml) | VPN, firewall, failover, IPS, monitoring | `python tests/verify.py` | 29 |
| [Korelasi log](services/logserver) | Aturan deteksi insiden | `python -m unittest discover -s tests` | 4 |
| [Disaster recovery](ops) | Volume dihapus lalu pulih identik | `python ops/verify_dr.py` | 6 |
| [VLAN 802.1Q](network/vlan) | Isolasi dan routing antar-VLAN | `python network/vlan/verify.py` | 10 |
| [Ansible](infra/ansible) | SSH hardening dan idempotensi | `python infra/ansible/verify.py` | 15 |
| [Kubernetes](kubernetes) | Rolling update tanpa downtime | `python kubernetes/verify.py` | 9 |
| [Terraform](infra/terraform) | Kebijakan cloud, tanpa akun | `terraform test` | 3 |

> ⚠️ `ops/verify_dr.py` menghapus volume lab utama. Uji Ansible dan Kubernetes mengunduh image dan paket tambahan; k3s memakai sekitar 500 MB RAM.

<details>
<summary><b>☸️ Mematikan klaster Kubernetes dan lab Ansible</b></summary>

```bash
docker compose -f kubernetes/compose.yaml down -v
docker compose -f infra/ansible/compose.yaml --profile tools down -v
```

Untuk VM sungguhan, salin `infra/ansible/inventory/vm.example.yml` dan sesuaikan alamatnya.

</details>

<details>
<summary><b>🏗 Terraform</b></summary>

Pengujian memakai provider tiruan, tanpa akun dan tanpa biaya:

```bash
cd infra/terraform
terraform init -backend=false
terraform validate
terraform test
```

Membuat server sungguhan bersifat **berbayar**: set `DIGITALOCEAN_TOKEN`, lalu `terraform apply` dengan `ssh_public_key` dan `admin_cidrs`.

</details>

<details>
<summary><b>💾 Backup manual</b></summary>

```bash
# Linux / macOS
export BACKUP_PASSPHRASE='ganti-dengan-passphrase-panjang'
# Windows PowerShell
$env:BACKUP_PASSPHRASE = 'ganti-dengan-passphrase-panjang'

python ops/backup.py backup backups/lab.enc
```

</details>

<details>
<summary><b>📱 Notifikasi Telegram (opsional)</b></summary>

1. Di Telegram, buka `@BotFather`, kirim `/newbot`, lalu simpan token-nya.
2. Kirim satu pesan ke bot, buka `https://api.telegram.org/bot<TOKEN>/getUpdates`, ambil nilai `chat.id`.
3. Isi `TELEGRAM_BOT_TOKEN` dan `TELEGRAM_CHAT_ID` di `.env`.
4. Jalankan `docker compose up -d alertmanager`.

</details>

## 📁 Struktur repository

```text
nusaedge/
├── compose.yaml        # topologi lab utama
├── images/             # image router, firewall, PKI
├── network/            # aturan firewall dan lab VLAN
├── services/           # load balancer, web, DNS, server log
├── monitoring/         # Prometheus, Alertmanager, Blackbox, Grafana
├── infra/              # Ansible dan Terraform
├── kubernetes/         # k3s dan manifest
├── ops/                # backup dan disaster recovery
├── tests/              # uji end-to-end dan unit
└── docs/               # blueprint arsitektur
```

## 🔒 Batasan

Ini adalah lab pembelajaran, bukan sistem produksi.

- WAN hanya simulasi dan tidak tersambung ke internet.
- Server web sudah redundan, tetapi firewall, load balancer, dan DNS masih tunggal.
- IPS berbasis laju percobaan, bukan signature seperti Suricata.
- Belum diuji: dashboard Grafana, pengiriman Telegram, playbook pada VM sungguhan, dan `terraform apply` ke cloud.
- Container lab memakai hak tambahan (`NET_ADMIN`, serta `privileged` untuk k3s). Jangan jalankan di server publik.

## 🛠 Troubleshooting

| Gejala | Solusi |
|---|---|
| Container tidak terhubung lintas subnet | Pastikan Docker Engine versi 28+ |
| `Pool overlaps` saat `up` | Subnet `10.10.x` atau `10.20.x` sudah dipakai network lain |
| Port 3000 atau 9090 terpakai | Ubah `GRAFANA_PORT` atau `PROMETHEUS_PORT` di `.env` |
| Tunnel tidak handshake | `docker compose exec fw-branch wg show` |
| Uji Ansible gagal dengan `Not live until` | Sinkronkan jam komputer |

## ⏹ Berhenti

```bash
docker compose --profile dashboard down       # kunci dan sertifikat tetap ada
docker compose --profile dashboard down -v    # hapus semuanya
```

---

<div align="center">

📖 Detail desain, rencana alamat, dan matriks akses ada di **[Blueprint](docs/BLUEPRINT.md)**

</div>
