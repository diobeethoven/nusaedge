# NusaEdge: Blueprint Proyek

Platform infrastruktur multi-site yang aman, otomatis, dan termonitor untuk organisasi dengan kantor pusat dan cabang.

## 1. Nama dan deskripsi

**NusaEdge** menghubungkan kantor cabang ke pusat lewat VPN, menyajikan aplikasi internal secara high availability, membatasi akses dengan firewall berlapis, dan memantau semuanya dari satu dashboard. Seluruh konfigurasi disimpan sebagai kode dalam satu repository.

## 2. Permasalahan nyata

Sekolah, klinik, ritel, koperasi, dan UKM bercabang sering mengalami:

- Jaringan datar: printer, server, dan perangkat tamu berada di satu segmen.
- Server internal dibuka langsung ke internet lewat port forwarding.
- Konfigurasi dikerjakan manual dan hanya diketahui satu orang.
- Gangguan baru diketahui setelah pengguna mengeluh.
- Satu server mati berarti layanan berhenti.

## 3. Tujuan dan manfaat

| Tujuan | Ukuran keberhasilan |
|---|---|
| Segmentasi jaringan | Alur yang tidak diizinkan ditolak, dibuktikan tes otomatis |
| Akses cabang aman | Trafik HQ hanya lewat VPN, tidak bocor saat VPN mati |
| High availability | Satu backend mati, layanan tetap jalan |
| Observability | Gangguan memicu alert dalam kurang dari 1 menit |
| Reproducibility | Seluruh lab bisa dibangun ulang dengan satu perintah |

## 4. Arsitektur sistem

| Plane | Isi |
|---|---|
| Edge | Router/firewall HQ dan cabang: nftables, NAT, WireGuard |
| Service | HAProxy (TLS, rate limit) → Nginx x2, DNS internal |
| Observability | Prometheus, Blackbox exporter, Alertmanager, server log, Grafana |
| Automation | Docker Compose (fase 1), Terraform + Ansible (fase 3), GitHub Actions |

Arsitektur client-server: klien cabang dan publik → load balancer → server aplikasi.

## 5. Diagram infrastruktur dan topologi

```mermaid
flowchart LR
    subgraph Internet["WAN simulasi 10.10.0.0/24"]
        OUT[outsider .66]
    end
    subgraph HQ["Kantor pusat"]
        FW[fw-hq<br/>nftables + WireGuard]
        subgraph DMZ["DMZ 10.10.10.0/24"]
            LB[HAProxy .10]
        end
        subgraph SRV["Server 10.10.20.0/24"]
            W1[web1 .11]
            W2[web2 .12]
            DNS[dns .53]
        end
        subgraph MGMT["Management 10.10.30.0/24"]
            PROM[Prometheus .10]
            GRAF[Grafana .11]
            BB[Blackbox .12]
        end
    end
    subgraph BR["Cabang 10.20.10.0/24"]
        FWB[fw-branch]
        CL[branch-client .100]
    end
    OUT -->|80/443 DNAT| FW
    FW --> LB
    LB --> W1 & W2
    CL --> FWB
    FWB <==>|WireGuard 10.99.0.0/30| FW
    PROM --> BB
    PROM --> AM[Alertmanager .13]
    AM --> LOG[logserver .20]
    LB & DNS & FW -.syslog.-> LOG
    GRAF --> PROM
```

### Rencana alamat

| Segmen | Subnet | ID VLAN bila di perangkat fisik | Gateway |
|---|---|---|---|
| WAN | 10.10.0.0/24 | - | simulasi ISP |
| DMZ | 10.10.10.0/24 | 10 | 10.10.10.254 |
| Server | 10.10.20.0/24 | 20 | 10.10.20.254 |
| Management | 10.10.30.0/24 | 30 | 10.10.30.254 |
| Cabang LAN | 10.20.10.0/24 | 110 | 10.20.10.254 |
| Tunnel VPN | 10.99.0.0/30 | - | - |

Di lab utama setiap segmen adalah Docker bridge terpisah, bukan VLAN. VLAN 802.1Q asli (tag, trunk, router-on-a-stick) ada di lab terpisah [`network/vlan/`](../network/vlan).

### Matriks akses

Server juga boleh mengirim syslog 514 ke server log di Management.

| Dari \ Ke | DMZ | Server | Management | Cabang |
|---|---|---|---|---|
| Internet | 80, 443 | ✗ | ✗ | ✗ |
| DMZ | - | 80, DNS | syslog 514 | ✗ |
| Cabang | 80, 443 | DNS | ✗ | - |
| Management | 443, 8404 | DNS | - | ICMP, 9100 |

## 6. Teknologi dan alasan

| Teknologi | Alasan | Fase |
|---|---|---|
| Linux (Alpine, Debian) | Ringan untuk lab, umum di produksi | 1, 3 |
| Docker Compose | Seluruh topologi muat di laptop | 1 |
| nftables | Firewall Linux modern, aturan bisa di-review di Git | 1 |
| WireGuard | VPN sederhana, cepat, konfigurasi kecil | 1 |
| dnsmasq | DNS internal ringan | 1 |
| HAProxy | Load balancing, health check, TLS, rate limit | 1 |
| Nginx | Backend web | 1 |
| Prometheus, Blackbox, Grafana | Metrik, pengujian dari sisi pengguna, visualisasi | 1 |
| GitHub Actions | Setiap perubahan diuji pada lab utuh | 1 |
| Alertmanager | Notifikasi alert, opsional ke Telegram | 2 |
| Syslog + server log Python | Log terpusat yang sangat ringan | 2 |
| nftables dynamic set | IPS: blokir otomatis port scanner | 2 |
| Loki, Suricata | Pencarian log dan IDS berbasis signature (lebih berat) | opsional |
| Ansible | Konfigurasi dan hardening server | 3 |
| Terraform | Provisioning site cloud, diuji dengan provider tiruan | 3 |
| k3s, Kustomize | Orkestrasi ringan | 4 |
| Korelasi log Python | Deteksi insiden tanpa SIEM berat | 5 |
| OpenSSL | Backup terenkripsi | 5 |
| Argo CD, Wazuh | GitOps dan SIEM penuh (butuh RAM besar) | belum |

## 7. Struktur monorepo

```
nusaedge/
├── compose.yaml              # topologi lab
├── images/
│   ├── common/routes.sh
│   └── netbox/               # router, firewall, PKI, klien uji
├── network/
│   ├── firewall/             # hq.nft, branch.nft
│   └── vlan/                 # lab VLAN 802.1Q
├── services/
│   ├── lb/                   # HAProxy
│   ├── web/                  # Nginx
│   ├── dns/                  # dnsmasq
│   └── logserver/            # syslog + webhook alert
├── monitoring/
│   ├── alertmanager/
│   ├── prometheus/           # scrape config, alert rules
│   ├── blackbox/
│   └── grafana/              # datasource, dashboard
├── infra/
│   ├── terraform/            # site cloud + tes
│   └── ansible/              # roles: base, ssh_hardening, web
├── kubernetes/               # k3s, manifest, tes
├── ops/                      # backup dan disaster recovery
├── tests/                    # uji end-to-end dan unit
├── docs/
└── .github/workflows/ci.yml
```

## 8. Modul dan fungsionalitas

| Modul | Fungsi |
|---|---|
| `images/netbox` | Membuat kunci dan sertifikat, memasang tunnel, memuat firewall, mengekspor metrik drop |
| `network/firewall` | Kebijakan default deny, DNAT, masquerade, kill switch VPN |
| `services/lb` | Terminasi TLS, redirect HTTP→HTTPS, health check, rate limit, metrik |
| `services/web` | Aplikasi contoh dengan endpoint `/healthz` |
| `services/dns` | Zona internal `nusa.lab` |
| `monitoring` | Scrape, probe, alert, dashboard |
| `services/logserver` | Log terpusat, korelasi insiden |
| `network/vlan` | Segmentasi 802.1Q dan routing antar-VLAN |
| `infra` | Hardening server (Ansible), provisioning cloud (Terraform) |
| `kubernetes` | Deployment, NetworkPolicy, Pod Security, rolling update |
| `ops` | Backup terenkripsi dan simulasi bencana |
| `tests` | Uji konektivitas, isolasi, failover, monitoring, keamanan |

## 9. Implementasi bertahap

| Fase | Isi | Selesai jika | Kebutuhan tambahan (perkiraan) |
|---|---|---|---|
| **1. Fondasi** | Topologi, firewall, VPN, DNS, LB, monitoring, tes, CI | `tests/verify.py` lulus semua | RAM di bawah 1 GB untuk container (Grafana opsional), disk ±2 GB |
| **2. Deteksi** | Alertmanager, log terpusat, IPS nftables | Port scan dari `outsider` diblokir dan memunculkan alert | RAM +±50 MB |
| **3. Otomasi dan jaringan** | Ansible hardening, VLAN 802.1Q, Terraform | Playbook idempoten, antar-VLAN terisolasi, `terraform test` lulus | RAM +±300 MB |
| **4. Orkestrasi** | k3s, NetworkPolicy, Pod Security | Rolling update tanpa downtime | RAM +±500 MB |
| **5. Ketahanan** | Korelasi log, backup terenkripsi, disaster recovery | Volume dihapus lalu pulih identik | tidak signifikan |

**Belum dikerjakan** (butuh perangkat atau biaya tambahan): playbook pada VM/Proxmox sungguhan, `terraform apply` ke cloud, tunnel hybrid ke cloud, GitOps dengan Argo CD, SIEM penuh (Wazuh), IDS signature (Suricata).

## 10. Konfigurasi server dan networking

| Topik | File |
|---|---|
| Topologi dan alamat IP | [`compose.yaml`](../compose.yaml) |
| Routing, WireGuard | [`images/netbox/router.sh`](../images/netbox/router.sh) |
| Firewall dan NAT | [`network/firewall/`](../network/firewall) |
| Reverse proxy, load balancer | [`services/lb/haproxy.cfg`](../services/lb/haproxy.cfg) |
| DNS | [`services/dns/dnsmasq.conf`](../services/dns/dnsmasq.conf) |

Baseline SSH hardening ([template lengkap](../infra/ansible/roles/ssh_hardening/templates/hardening.conf.j2)):

```
PermitRootLogin no
PasswordAuthentication no
KbdInteractiveAuthentication no
MaxAuthTries 3
AllowGroups sshadmin
```

## 11. Security dan monitoring

**Security jaringan:** default deny, segmentasi, TLS 1.2+, HSTS, rate limit, VPN dengan kill switch, kunci dibuat saat runtime (tidak ada di Git), port dashboard hanya di `127.0.0.1`.

**Alert:** target mati, probe gagal, backend keluar dari pool, sertifikat hampir habis, lonjakan paket ditolak. Alert dikirim Alertmanager ke server log, dan ke Telegram jika dikonfigurasi.

**IPS:** sumber dari WAN yang melebihi batas percobaan ke port terlarang (burst 10, lalu 20/menit) diblokir 5 menit. Ini deteksi berbasis laju, bukan signature seperti Suricata. Alamat sumber yang dipalsukan bisa membuat IP lain ikut terblokir, sehingga di produksi perlu allowlist.

**Keterbatasan yang perlu diketahui:**

- Container memakai `NET_ADMIN` untuk memasang rute.
- WAN hanya simulasi dan tidak tersambung ke internet (masquerade Docker dimatikan).
- Network lab memakai mode `nat-unprotected`. Jangan jalankan di host Linux yang terpapar jaringan tidak tepercaya.
- Redundansi baru ada di server web. fw-hq, load balancer, dan DNS masih single point of failure (rencana: keepalived/VRRP).

## 12. Skenario pengujian dan demonstrasi

Otomatis lewat `python tests/verify.py`. Urutan demo untuk wawancara (±10 menit):

1. Nyalakan dashboard (`docker compose --profile dashboard up -d`), jelaskan topologi.
2. Akses portal dari cabang beberapa kali, tunjukkan pergantian web1/web2.
3. Dari `outsider`, coba tembus server; tunjukkan grafik drop naik.
4. Matikan `web1`; tunjukkan layanan tetap jalan dan alert muncul.
5. Matikan tunnel VPN; tunjukkan kill switch bekerja.

```bash
docker compose exec branch-client curl --cacert /pki/ca.crt https://portal.nusa.lab/
docker compose exec outsider sh -c 'for p in $(seq 1 200); do curl -s -m 0.2 http://10.10.20.11:$p/; done'
docker compose stop web1
```

## 13. Tingkat kesulitan

| Fase | Tingkat | Perkiraan waktu belajar dan membangun |
|---|---|---|
| 1 | Menengah | 1-2 minggu untuk memahami dan memodifikasi |
| 2 | Menengah-lanjut | 2 minggu |
| 3 | Lanjut | 3-4 minggu |
| 4-5 | Kompleks | 3-4 minggu |

## 14. Pengembangan ke depan

- Redundansi firewall dan load balancer (keepalived/VRRP).
- Dynamic routing (FRRouting: OSPF/BGP) untuk banyak cabang.
- Manajemen secret (Vault atau SOPS).
- SSO untuk dashboard.
- Zero-trust access untuk pekerja remote.
- Portal self-service untuk mendaftarkan cabang baru.

## Relevansi ke posisi kerja

| Posisi | Bagian yang ditonjolkan |
|---|---|
| Network Engineer | Subnetting, firewall, NAT, VPN, DNS |
| System Administrator | Server Linux, TLS, hardening |
| DevOps Engineer | CI, tes otomatis, IaC, monitoring |
| Infrastructure / Cloud Engineer | High availability, provisioning, hybrid cloud |
