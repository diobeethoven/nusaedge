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

| Segmen | Subnet | VLAN (fase 3) | Gateway |
|---|---|---|---|
| WAN | 10.10.0.0/24 | - | simulasi ISP |
| DMZ | 10.10.10.0/24 | 10 | 10.10.10.254 |
| Server | 10.10.20.0/24 | 20 | 10.10.20.254 |
| Management | 10.10.30.0/24 | 30 | 10.10.30.254 |
| Cabang LAN | 10.20.10.0/24 | 110 | 10.20.10.254 |
| Tunnel VPN | 10.99.0.0/30 | - | - |

Di fase 1 setiap segmen adalah Docker bridge terpisah. Itu mensimulasikan pemisahan layer 2, **bukan** VLAN 802.1Q asli. VLAN asli masuk di fase 3 (Proxmox/VM).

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
| Linux (Alpine di lab, Ubuntu Server di VM) | Ringan untuk lab, umum di produksi | 1, 3 |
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
| Terraform, Ansible | Provisioning dan konfigurasi VM | 3 |
| k3s, Argo CD | Orkestrasi ringan dan GitOps | 4 |
| Wazuh | SIEM (butuh RAM besar, sebaiknya VM terpisah/cloud) | 5 |

## 7. Struktur monorepo

Yang bertanda `(fase N)` belum dibuat.

```
nusaedge/
├── compose.yaml              # topologi lab
├── images/
│   ├── common/routes.sh
│   └── netbox/               # router, firewall, PKI, klien uji
├── network/firewall/         # hq.nft, branch.nft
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
├── security/                 # (opsional) rule Suricata, skrip audit
├── infra/
│   ├── terraform/            # (fase 3)
│   └── ansible/              # roles: base, ssh_hardening, web
├── kubernetes/               # (fase 4)
├── tests/verify.py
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
| `tests` | Uji konektivitas, isolasi, failover, monitoring |

## 9. Implementasi bertahap

| Fase | Isi | Selesai jika | Kebutuhan tambahan (perkiraan) |
|---|---|---|---|
| **1. Fondasi** | Topologi, firewall, VPN, DNS, LB, monitoring, tes, CI | `tests/verify.py` lulus semua | RAM di bawah 1 GB untuk container (Grafana opsional), disk ±2 GB |
| **2. Deteksi** | Alertmanager, log terpusat, IPS nftables | Port scan dari `outsider` diblokir dan memunculkan alert | RAM +±50 MB |
| **3. Otomasi server** | Ansible: baseline, SSH hardening, web (target container; VM opsional) | Run kedua `ansible-playbook` tanpa perubahan | RAM +±300 MB |
| **3b. VM nyata** | 3-4 VM Ubuntu, VLAN, Terraform | Playbook fase 3 berjalan di VM | RAM 8 GB, disk 40 GB+ |
| **4. Orkestrasi** | Backend pindah ke k3s, GitOps dengan Argo CD | Rolling update tanpa downtime | RAM +4 GB |
| **5. Hybrid cloud & SIEM** | Satu site di VPS/cloud, Wazuh, backup dan disaster recovery | Restore dari backup teruji | VPS berbayar |

Perhatikan disk: fase 3 ke atas tidak muat jika ruang kosong di bawah 40 GB. Gunakan SSD eksternal atau mesin lain.

## 10. Konfigurasi server dan networking

| Topik | File |
|---|---|
| Topologi dan alamat IP | [`compose.yaml`](../compose.yaml) |
| Routing, WireGuard | [`images/netbox/router.sh`](../images/netbox/router.sh) |
| Firewall dan NAT | [`network/firewall/`](../network/firewall) |
| Reverse proxy, load balancer | [`services/lb/haproxy.cfg`](../services/lb/haproxy.cfg) |
| DNS | [`services/dns/dnsmasq.conf`](../services/dns/dnsmasq.conf) |

Baseline SSH hardening untuk VM fase 3:

```
PermitRootLogin no
PasswordAuthentication no
KbdInteractiveAuthentication no
MaxAuthTries 3
AllowGroups sshadmin
```

## 11. Security dan monitoring

**Security fase 1:** default deny, segmentasi, TLS 1.2+, HSTS, rate limit, VPN dengan kill switch, kunci dibuat saat runtime (tidak ada di Git), port dashboard hanya di `127.0.0.1`.

**Alert:** target mati, probe gagal, backend keluar dari pool, sertifikat hampir habis, lonjakan paket ditolak. Alert dikirim Alertmanager ke server log, dan ke Telegram jika dikonfigurasi.

**IPS:** sumber dari WAN yang melebihi batas percobaan ke port terlarang (burst 10, lalu 20/menit) diblokir 5 menit. Ini deteksi berbasis laju, bukan signature seperti Suricata. Alamat sumber yang dipalsukan bisa membuat IP lain ikut terblokir, sehingga di produksi perlu allowlist.

**Keterbatasan yang perlu diketahui:**

- Container memakai `NET_ADMIN` untuk memasang rute.
- WAN hanya simulasi dan tidak tersambung ke internet (masquerade Docker dimatikan).
- Network lab memakai mode `nat-unprotected`. Jangan jalankan di host Linux yang terpapar jaringan tidak tepercaya.
- Redundansi baru ada di server web. fw-hq, load balancer, dan DNS masih single point of failure; fase 3 menambahkan keepalived/VRRP.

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
| 4-5 | Kompleks | 1-2 bulan |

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
