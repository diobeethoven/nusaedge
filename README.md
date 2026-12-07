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

</div>

---

## 📚 Daftar isi

1. [Ini proyek apa?](#-ini-proyek-apa)
2. [Tujuan](#-tujuan)
3. [Fungsi dan fitur](#-fungsi-dan-fitur)
4. [Arsitektur](#-arsitektur)
5. [Instalasi](#-instalasi)
6. [Menjalankan demo](#-menjalankan-demo)
7. [Modul tambahan](#-modul-tambahan)
8. [Struktur repository](#-struktur-repository)
9. [Batasan](#-batasan)
10. [Troubleshooting](#-troubleshooting)
11. [Referensi](#-referensi)

---

## 💡 Ini proyek apa?

**NusaEdge** adalah lab infrastruktur jaringan yang meniru sebuah organisasi dengan **satu kantor pusat dan satu kantor cabang**, misalnya sekolah, klinik, koperasi, atau toko bercabang.

Proyek ini bukan aplikasi web CRUD. Fokusnya adalah **hal-hal di belakang aplikasi**: bagaimana server dilindungi, bagaimana cabang terhubung dengan aman, apa yang terjadi saat server mati atau diserang, dan bagaimana semuanya dipantau serta dipulihkan.

Setiap "perangkat" (router, firewall, server, komputer karyawan, bahkan penyerang) dijalankan sebagai container, sehingga seluruh jaringan bisa hidup di satu laptop.

Bidang yang dicakup: **System Administration, DevOps, Infrastructure, Network, Cloud, dan Network Security.**

## 🎯 Tujuan

| Masalah di dunia nyata | Tujuan NusaEdge |
|---|---|
| Semua perangkat berada di satu jaringan | Memisahkan jaringan menjadi zona dengan aturan *default deny* |
| Server dibuka langsung ke internet | Hanya satu pintu depan yang terekspos |
| Cabang mengakses data pusat tanpa pengaman | Menghubungkan cabang lewat VPN terenkripsi |
| Satu server mati, layanan berhenti | Layanan tetap jalan dengan server cadangan |
| Serangan baru diketahui belakangan | Mendeteksi dan memblokir secara otomatis |
| Konfigurasi manual dan sulit diulang | Seluruh infrastruktur berupa kode yang diuji otomatis |
| Data hilang saat bencana | Backup terenkripsi yang benar-benar diuji pemulihannya |

**Manfaat:** bahan belajar jaringan dan DevOps yang bisa dipraktikkan, contoh rancangan untuk organisasi kecil, dan portfolio yang bisa didemokan langsung.

## ⚙️ Fungsi dan fitur

| Fungsi | Apa yang dilakukan | Teknologi |
|---|---|---|
| 🔥 Firewall dan NAT | Menolak semua lalu lintas kecuali yang diizinkan | nftables |
| 🔐 VPN antar-kantor | Mengenkripsi lalu lintas cabang ke pusat, dengan *kill switch* | WireGuard |
| 📛 DNS internal | Menerjemahkan nama `portal.nusa.lab` menjadi alamat IP | dnsmasq |
| ⚖️ Load balancer | Membagi request ke dua server, HTTPS, dan membatasi laju | HAProxy, Nginx |
| 🛑 IPS | Memblokir otomatis pelaku port scan selama 5 menit | nftables |
| 🧾 Log terpusat | Mengumpulkan log dan menyimpulkannya menjadi insiden | syslog, Python |
| 🚨 Alert | Mengirim peringatan saat ada gangguan (opsional ke Telegram) | Alertmanager |
| 📊 Monitoring | Memantau layanan, jaringan, dan sertifikat | Prometheus, Blackbox, Grafana |
| 🧱 VLAN | Memisahkan staf, server, dan tamu di satu switch | 802.1Q |
| 🤖 Otomasi server | Mengamankan SSH dan memasang web server | Ansible |
| ☁️ Provisioning cloud | Mendefinisikan server cloud sebagai kode | Terraform |
| ☸️ Orkestrasi | Update aplikasi tanpa downtime | k3s (Kubernetes) |
| 💾 Disaster recovery | Backup AES-256 dan pemulihan | OpenSSL, Python |

## 🗺 Arsitektur

### Gambaran besar

![Arsitektur NusaEdge](docs/images/arsitektur.svg)

### Analogi sederhana

| Komponen | Ibaratnya di sebuah gedung |
|---|---|
| Firewall (`fw-hq`) | Satpam yang memeriksa setiap orang yang lewat |
| DMZ | Lobi, tempat tamu boleh masuk |
| Load balancer | Resepsionis yang mengarahkan tamu ke loket yang kosong |
| web1, web2 | Dua loket pelayanan |
| Server | Ruang kerja yang tidak boleh dimasuki tamu |
| Management | Ruang CCTV dan alarm |
| VPN | Terowongan pribadi dari kantor cabang |

### Alur sebuah request dari cabang

```mermaid
sequenceDiagram
    participant K as Komputer cabang
    participant FC as Firewall cabang
    participant FP as Firewall pusat
    participant D as DNS internal
    participant L as Load balancer
    participant W as web1 atau web2

    K->>D: Di mana portal.nusa.lab? (lewat VPN)
    D-->>K: 10.10.10.10
    K->>FC: Buka https://portal.nusa.lab
    FC->>FP: Dienkripsi WireGuard
    FP->>L: Diizinkan hanya port 80 dan 443
    L->>W: Teruskan ke server yang sehat
    W-->>L: Halaman portal
    L-->>K: Balasan HTTPS
```

### Alamat jaringan

| Zona | Subnet | Isi (alamat) |
|---|---|---|
| Internet simulasi | `10.10.0.0/24` | fw-hq `.10`, fw-branch `.20`, outsider `.66` |
| DMZ | `10.10.10.0/24` | load balancer `.10` |
| Server | `10.10.20.0/24` | web1 `.11`, web2 `.12`, DNS `.53` |
| Management | `10.10.30.0/24` | Prometheus `.10`, Grafana `.11`, Blackbox `.12`, Alertmanager `.13`, log `.20` |
| Cabang | `10.20.10.0/24` | komputer karyawan `.100` |
| Tunnel VPN | `10.99.0.0/30` | pusat `.1`, cabang `.2` |

### Siapa boleh mengakses apa

| Dari ↓ / Ke → | DMZ | Server | Management |
|---|---|---|---|
| Internet | ✅ 80, 443 | ❌ | ❌ |
| Cabang (VPN) | ✅ 80, 443 | ✅ DNS saja | ❌ |
| DMZ | – | ✅ web dan DNS | ✅ kirim log |
| Server | ❌ | – | ✅ kirim log |
| Management | ✅ pemantauan | ✅ DNS | – |

## 📦 Instalasi

### Kebutuhan

| | Minimum |
|---|---|
| OS | Windows 10/11, macOS, atau Linux |
| RAM | 8 GB disarankan |
| Disk kosong | sekitar 5 GB untuk semua modul |
| Perangkat lunak | Docker Engine 28+, Git, Python 3.9+ |

Container lab utama hanya memakai sekitar 130 MB RAM; sisanya dipakai Docker sendiri.

### Langkah 1: pasang perangkat lunak

**Windows**

1. Pasang [Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/) (pilih backend WSL 2), lalu jalankan.
2. Pasang [Git](https://git-scm.com/downloads).
3. Pasang [Python](https://www.python.org/downloads/) dan centang **Add Python to PATH**.

**Linux (Ubuntu/Debian)**

1. Pasang Docker Engine mengikuti [panduan resmi](https://docs.docker.com/engine/install/).
2. Pasang Git dan Python:
   ```bash
   sudo apt update && sudo apt install -y git python3
   sudo usermod -aG docker $USER     # lalu logout dan login lagi
   ```
   Di Linux, gunakan `python3` pada semua perintah `python` di bawah.

Periksa hasilnya:

```bash
docker version
docker compose version
python --version
```

### Langkah 2: unduh proyek

```bash
git clone https://github.com/diobeethoven/nusaedge.git
cd nusaedge
```

### Langkah 3: siapkan konfigurasi

```bash
cp .env.example .env
```

Buka file `.env`, lalu isi `GRAFANA_ADMIN_PASSWORD` dengan password buatan Anda. File ini tidak ikut ke Git.

### Langkah 4: jalankan

```bash
docker compose up -d --build
```

Build pertama membutuhkan internet dan waktu beberapa menit.

### Langkah 5: pastikan semuanya sehat

```bash
docker compose ps
python tests/verify.py
```

Hasil yang diharapkan diakhiri dengan `Semua pengujian lulus.`

## 🎬 Menjalankan demo

Jalankan perintah dari folder proyek menggunakan **PowerShell** atau terminal Linux/macOS. Jika memakai Git Bash di Windows, jalankan dulu `export MSYS_NO_PATHCONV=1`.

Peran dalam demo:

| Container | Berperan sebagai |
|---|---|
| `branch-client` | karyawan di kantor cabang |
| `outsider` | orang asing atau penyerang di internet |
| `fw-hq`, `fw-branch` | firewall pusat dan cabang |

> Total waktu sekitar 10–15 menit. Lakukan berurutan.

### Demo 1: karyawan cabang membuka portal

**Tujuan:** membuktikan DNS, VPN, HTTPS, dan load balancing bekerja.

```bash
docker compose exec branch-client dig +short portal.nusa.lab
docker compose exec branch-client curl --cacert /pki/ca.crt https://portal.nusa.lab/
```

Jalankan perintah kedua beberapa kali. Hasilnya:

```text
10.10.10.10
NusaEdge portal - dilayani oleh web2
NusaEdge portal - dilayani oleh web1
```

✅ Server yang melayani bergantian.

### Demo 2: memeriksa terowongan VPN

```bash
docker compose exec fw-branch wg show
```

Perhatikan baris `latest handshake` dan `transfer`:

```text
peer: ...
  endpoint: 10.10.0.10:51820
  latest handshake: 30 seconds ago
  transfer: 19.86 KiB received, 92.23 KiB sent
```

✅ Tunnel aktif dan data mengalir lewat VPN.

### Demo 3: satu server mati, layanan tetap hidup

```bash
docker compose stop web1
docker compose exec branch-client curl --cacert /pki/ca.crt https://portal.nusa.lab/
```

Semua balasan kini datang dari `web2`. Tunggu sekitar 30 detik, lalu lihat alert:

```bash
docker compose exec logserver tail -n 3 /logs/alerts.log
```

```text
alerts FIRING BackendServerDown: Backend web1 keluar dari load balancer
```

Hidupkan kembali:

```bash
docker compose start web1
```

✅ Pengguna tidak merasakan gangguan, dan admin mendapat peringatan.

### Demo 4: orang luar hanya bisa lewat pintu depan

Akses yang sah dari internet:

```bash
docker compose exec outsider curl --cacert /pki/ca.crt --resolve portal.nusa.lab:443:10.10.0.10 https://portal.nusa.lab/
```

Mencoba menembus langsung ke server:

```bash
docker compose exec outsider sh -c 'curl -s -m 3 http://10.10.20.11/; echo exit=$?'
```

```text
exit=28
```

✅ Kode `28` berarti *timeout*: paket dibuang oleh firewall.

### Demo 5: penyerang melakukan port scan

```bash
docker compose exec outsider sh -c 'for p in $(seq 8000 8030); do curl -s -m 0.2 http://10.10.20.11:$p/; done'
docker compose exec fw-hq nft list set inet nusa blocklist
```

```text
elements = { 10.10.0.66 expires 4m24s }
```

Sekarang penyerang bahkan tidak bisa membuka halaman publik:

```bash
docker compose exec outsider sh -c 'curl -s -m 4 -k https://10.10.0.10/; echo exit=$?'
```

Tunggu sekitar 30 detik, lalu lihat catatan insiden dan alert:

```bash
docker compose exec logserver tail -n 3 /logs/incidents.log
docker compose exec logserver tail -n 3 /logs/alerts.log
```

```text
incidents IPSBlock ip=10.10.0.66 firewall memblokir port scanner
alerts FIRING PortScanBlocked: IPS memblokir 1 alamat IP karena port scan
```

Cabut blokir (atau tunggu 5 menit):

```bash
docker compose exec fw-hq nft flush set inet nusa blocklist
```

✅ Serangan terdeteksi, diblokir, dicatat, dan diberitahukan tanpa campur tangan manusia.

### Demo 6: VPN putus, data tidak bocor

```bash
docker compose exec fw-branch ip link set wg0 down
docker compose exec branch-client sh -c 'curl -s -m 4 -k https://10.10.10.10/; echo exit=$?'
```

Hasilnya `exit=28`: lalu lintas ke pusat **tidak** dialihkan lewat internet. Pulihkan:

```bash
docker compose restart fw-branch
```

✅ *Kill switch* bekerja.

### Demo 7: mendeteksi pengintaian DNS

Seseorang di cabang menebak-nebak nama server:

```bash
docker compose exec branch-client sh -c 'for i in $(seq 15); do dig +short nx$i.nusa.lab; done'
docker compose exec logserver tail -n 3 /logs/incidents.log
```

```text
incidents DNSRecon ip=10.20.10.100 banyak pencarian nama yang tidak ada
```

✅ Banyak baris log yang tampak biasa disimpulkan menjadi satu insiden. Insiden yang sama tidak dilaporkan lagi selama 5 menit.

### Demo 8: simulasi bencana

> ⚠️ Menghapus seluruh volume lab utama, lalu memulihkannya dari backup.

```bash
python ops/verify_dr.py
```

```text
[LULUS] Backup terenkripsi dibuat
[LULUS] Passphrase salah ditolak
[LULUS] Layanan pulih setelah volume dihapus
[LULUS] CA dan kunci VPN identik dengan sebelum bencana
```

✅ Backup terbukti bisa dipakai, bukan sekadar ada.

### Melihat dashboard

| Tampilan | Alamat |
|---|---|
| Alert di Prometheus | http://localhost:9090/alerts |
| Grafana (user `admin`, password dari `.env`) | http://localhost:3000 |

Grafana lebih berat sehingga tidak menyala secara default:

```bash
docker compose --profile dashboard up -d
```

### Selesai demo

```bash
docker compose --profile dashboard down       # kunci dan sertifikat tetap ada
docker compose --profile dashboard down -v    # hapus semuanya
```

## 🧩 Modul tambahan

Setiap modul berdiri sendiri. Jalankan satu per satu agar tetap ringan.

### VLAN 802.1Q

Staf (VLAN 10), server (VLAN 20), dan tamu (VLAN 30) berada di satu "switch", dipisahkan hanya oleh tag VLAN.

```bash
python network/vlan/verify.py
```

Yang dibuktikan: staf hanya bisa mengakses web server, tamu terisolasi total.

### Ansible: mengamankan server

Dua server Debian sengaja dibuat lemah (login root dan password terbuka), lalu diperbaiki otomatis.

```bash
python infra/ansible/verify.py
docker compose -f infra/ansible/compose.yaml --profile tools down -v    # bersihkan
```

Yang dibuktikan: setelah playbook, hanya SSH key dan grup admin yang bisa masuk; menjalankan playbook kedua kali tidak mengubah apa pun. Untuk VM sungguhan, salin `infra/ansible/inventory/vm.example.yml`.

### Kubernetes (k3s)

Memakai sekitar 500 MB RAM.

```bash
python kubernetes/verify.py
docker compose -f kubernetes/compose.yaml down -v    # bersihkan
```

Yang dibuktikan: NetworkPolicy memblokir pod asing, pod berbahaya ditolak, pod yang dihapus diganti otomatis, dan update berjalan tanpa downtime.

### Terraform

Diuji dengan provider tiruan, tanpa akun cloud dan tanpa biaya. Tidak perlu memasang Terraform:

```bash
docker run --rm -v "${PWD}/infra/terraform:/tf" -w /tf --entrypoint sh hashicorp/terraform:1.13 -c 'terraform init -backend=false && terraform test'
```

> 💰 `terraform apply` membuat server sungguhan yang **berbayar** dan membutuhkan `DIGITALOCEAN_TOKEN`, `ssh_public_key`, serta `admin_cidrs`.

### Notifikasi Telegram (opsional)

1. Di Telegram, buka `@BotFather`, kirim `/newbot`, lalu simpan token-nya.
2. Kirim satu pesan ke bot, buka `https://api.telegram.org/bot<TOKEN>/getUpdates`, ambil nilai `chat.id`.
3. Isi `TELEGRAM_BOT_TOKEN` dan `TELEGRAM_CHAT_ID` di `.env`.
4. Jalankan `docker compose up -d alertmanager`.

### Ringkasan pengujian

| Modul | Perintah | Jumlah tes |
|---|---|:---:|
| Jaringan multi-site | `python tests/verify.py` | 29 |
| Aturan korelasi log | `python -m unittest discover -s tests` | 4 |
| Disaster recovery | `python ops/verify_dr.py` | 6 |
| VLAN | `python network/vlan/verify.py` | 10 |
| Ansible | `python infra/ansible/verify.py` | 15 |
| Kubernetes | `python kubernetes/verify.py` | 9 |
| Terraform | `terraform test` | 3 |

Semua dijalankan otomatis oleh [GitHub Actions](.github/workflows/ci.yml) setiap kali ada push.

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
└── docs/               # blueprint dan gambar arsitektur
```

Penjelasan desain yang lebih dalam, roadmap, dan tingkat kesulitan ada di **[Blueprint](docs/BLUEPRINT.md)**.

## 🔒 Batasan

Ini adalah lab pembelajaran, bukan sistem produksi.

- Internet hanya simulasi; lab tidak tersambung ke internet sungguhan.
- Server web sudah redundan, tetapi firewall, load balancer, dan DNS masih tunggal.
- IPS berbasis laju percobaan, bukan signature seperti Suricata.
- Sertifikat TLS berasal dari CA buatan lab.
- Belum diuji: dashboard Grafana, pengiriman Telegram, playbook pada VM sungguhan, dan `terraform apply` ke cloud.
- Container lab memakai hak tambahan (`NET_ADMIN`, serta `privileged` untuk k3s). Jangan jalankan di server publik.

## 🛠 Troubleshooting

| Gejala | Solusi |
|---|---|
| `failed to connect to the docker API` | Jalankan Docker Desktop dan tunggu sampai siap |
| Container tidak terhubung lintas subnet | Pastikan Docker Engine versi 28+ |
| `Pool overlaps` saat `up` | Subnet `10.10.x` atau `10.20.x` sudah dipakai network lain |
| Port 3000 atau 9090 terpakai | Ubah `GRAFANA_PORT` atau `PROMETHEUS_PORT` di `.env` |
| `isi GRAFANA_ADMIN_PASSWORD di file .env` | Ulangi langkah 3 instalasi |
| `cannot allocate memory` di Windows | Aktifkan page file, restart, tutup aplikasi berat |
| Uji Ansible gagal dengan `Not live until` | Sinkronkan jam komputer |
| Demo publik gagal setelah port scan | Cabut blokir: `docker compose exec fw-hq nft flush set inet nusa blocklist` |
| Tunnel tidak handshake | `docker compose exec fw-branch wg show` |

## 📖 Referensi

**Dokumentasi teknologi**

| Topik | Sumber |
|---|---|
| Docker Compose | https://docs.docker.com/compose/ |
| nftables | https://wiki.nftables.org/ |
| WireGuard | https://www.wireguard.com/quickstart/ |
| HAProxy | https://docs.haproxy.org/ |
| Nginx | https://nginx.org/en/docs/ |
| dnsmasq | https://thekelleys.org.uk/dnsmasq/doc.html |
| Prometheus | https://prometheus.io/docs/introduction/overview/ |
| Alertmanager | https://prometheus.io/docs/alerting/latest/alertmanager/ |
| Blackbox exporter | https://github.com/prometheus/blackbox_exporter |
| Grafana | https://grafana.com/docs/grafana/latest/ |
| Ansible | https://docs.ansible.com/ |
| Terraform | https://developer.hashicorp.com/terraform/docs |
| Terraform test | https://developer.hashicorp.com/terraform/language/tests |
| Provider DigitalOcean | https://registry.terraform.io/providers/digitalocean/digitalocean/latest/docs |
| k3s | https://docs.k3s.io/ |
| Kubernetes NetworkPolicy | https://kubernetes.io/docs/concepts/services-networking/network-policies/ |
| Pod Security Standards | https://kubernetes.io/docs/concepts/security/pod-security-standards/ |

**Standar dan panduan**

| Topik | Sumber |
|---|---|
| Alamat IP privat | [RFC 1918](https://www.rfc-editor.org/rfc/rfc1918) |
| Syslog | [RFC 3164](https://www.rfc-editor.org/rfc/rfc3164) |
| TLS 1.3 | [RFC 8446](https://www.rfc-editor.org/rfc/rfc8446) |
| Pengamanan OpenSSH | [Mozilla Infosec](https://infosec.mozilla.org/guidelines/openssh) |
| Kebijakan firewall | [NIST SP 800-41](https://csrc.nist.gov/pubs/sp/800/41/r1/final) |
| Rencana pemulihan bencana | [NIST SP 800-34](https://csrc.nist.gov/pubs/sp/800/34/r1/upd1/final) |

---

<div align="center">

Dibuat oleh <a href="https://github.com/diobeethoven">diobeethoven</a>

</div>
