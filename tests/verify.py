#!/usr/bin/env python3
"""Uji end-to-end lab NusaEdge. Jalankan dari root repo: python tests/verify.py"""
import json
import subprocess
import sys
import time

CURL = ["curl", "-sS", "--max-time", "4", "--cacert", "/pki/ca.crt"]
PORTAL = "https://portal.nusa.lab/"
WAN_PORTAL = CURL + ["--resolve", "portal.nusa.lab:443:10.10.0.10", PORTAL]
failures = []


def run(service, *cmd):
    p = subprocess.run(
        ["docker", "compose", "exec", "-T", service, *cmd],
        capture_output=True, text=True, timeout=60,
    )
    return p.returncode, p.stdout.strip()


def compose(*args):
    subprocess.run(["docker", "compose", *args], check=True, capture_output=True, timeout=120)


def wait_for(condition, timeout=60):
    end = time.time() + timeout
    while time.time() < end:
        if condition():
            return True
        time.sleep(2)
    return False


def check(name, condition, timeout=60):
    ok = wait_for(condition, timeout)
    print(f"[{'LULUS' if ok else 'GAGAL'}] {name}")
    if not ok:
        failures.append(name)


def backends(n=6):
    """Kumpulkan nama backend yang menjawab; None jika ada request yang gagal."""
    seen = set()
    for _ in range(n):
        code, out = run("branch-client", *CURL, PORTAL)
        if code != 0 or "dilayani oleh" not in out:
            return None
        seen.add(out.split()[-1])
    return seen


def blocked(service, url):
    return run(service, "curl", "-s", "--max-time", "3", url)[0] != 0


def dropped(service="fw-hq"):
    _, out = run(service, "nft", "-j", "list", "counter", "inet", "nusa", "forward")
    return next(i["counter"]["packets"] for i in json.loads(out)["nftables"] if "counter" in i)


def handshake():
    _, out = run("fw-branch", "wg", "show", "wg0", "latest-handshakes")
    return bool(out) and int(out.split()[-1]) > 0


def prometheus(query):
    _, out = run("prometheus", "wget", "-qO-", f"http://127.0.0.1:9090/api/v1/query?query={query}")
    return json.loads(out)["data"]["result"] if out else []


def all_one(query, expected):
    result = prometheus(query)
    return len(result) == expected and all(r["value"][1] == "1" for r in result)


def flush_ips():
    for name in ("blocklist", "scanners"):
        run("fw-hq", "nft", "flush", "set", "inet", "nusa", name)


def log_has(name, *words):
    _, out = run("logserver", "cat", f"/logs/{name}.log")
    return any(all(w in line for w in words) for line in out.splitlines())


flush_ips()  # bersihkan sisa blokir dari pengujian sebelumnya

print("== VPN, DNS, load balancer ==")
check("Tunnel WireGuard sudah handshake", handshake)
check("Cabang me-resolve portal lewat DNS HQ",
      lambda: run("branch-client", "dig", "+short", "portal.nusa.lab")[1] == "10.10.10.10")
check("Cabang mengakses portal HTTPS dan load balancing ke web1 + web2",
      lambda: backends() == {"web1", "web2"})
check("Publik mengakses portal lewat DNAT",
      lambda: "dilayani oleh" in run("outsider", *WAN_PORTAL)[1])

check("Load balancer melihat IP asli pengunjung publik",
      lambda: "10.10.0.66:" in subprocess.run(["docker", "compose", "logs", "lb"],
                                              capture_output=True, text=True).stdout, 10)

print("== Segmentasi dan firewall ==")
before = dropped()
check("Publik TIDAK bisa menembus ke server", lambda: blocked("outsider", "http://10.10.20.11/"), 5)
check("Counter drop firewall bertambah", lambda: dropped() > before, 5)
check("Publik TIDAK bisa menembus ke monitoring",
      lambda: blocked("outsider", "http://10.10.30.10:9090/"), 5)
check("Cabang TIDAK bisa langsung ke backend",
      lambda: blocked("branch-client", "http://10.10.20.11/"), 5)
check("Cabang TIDAK bisa ke metrics load balancer",
      lambda: blocked("branch-client", "http://10.10.10.10:8404/metrics"), 5)

print("== Failover ==")
try:
    compose("stop", "web1")
    check("web1 mati, portal tetap melayani lewat web2", lambda: backends() == {"web2"})
finally:
    compose("start", "web1")
check("web1 hidup lagi dan kembali ke pool", lambda: backends() == {"web1", "web2"})

try:
    run("fw-branch", "ip", "link", "set", "wg0", "down")
    before = dropped("fw-branch")
    check("VPN mati: cabang tidak bisa ke portal",
          lambda: run("branch-client", *CURL, "--resolve", "portal.nusa.lab:443:10.10.10.10", PORTAL)[0] != 0, 5)
    check("VPN mati: kill switch menahan kebocoran ke WAN", lambda: dropped("fw-branch") > before, 5)
finally:
    # Restart router memasang ulang tunnel dan rutenya.
    compose("restart", "fw-branch")
check("VPN pulih setelah router cabang restart", lambda: backends() == {"web1", "web2"}, 90)

print("== Monitoring ==")
check("Semua target scrape UP", lambda: all_one("up", 7), 90)
check("Semua probe (HTTPS, DNS, cabang) sukses", lambda: all_one("probe_success", 3), 90)
check("Metrik firewall tersedia",
      lambda: len(prometheus("nusa_firewall_dropped_packets_total")) == 4)

print("== Log terpusat ==")
check("Log load balancer sampai ke server log", lambda: log_has("events", "10.10.10.10", "haproxy"))
check("Query DNS sampai ke server log", lambda: log_has("events", "10.10.20.53", "portal.nusa.lab"))

print("== IPS dan notifikasi ==")
try:
    run("outsider", "sh", "-c", "for p in $(seq 8000 8030); do curl -s -m 0.2 http://10.10.20.11:$p/; done")
    check("Port scanner diblokir: portal pun tidak bisa diakses",
          lambda: run("outsider", *WAN_PORTAL)[0] != 0, 10)
    check("Pengguna cabang tidak ikut terblokir", lambda: backends(2) is not None, 10)
    check("Kejadian blokir tercatat di server log", lambda: log_has("events", "IPS", "10.10.0.66"))
    check("Alert PortScanBlocked terkirim lewat Alertmanager",
          lambda: log_has("alerts", "FIRING", "PortScanBlocked"), 90)
finally:
    flush_ips()
check("Setelah blokir dicabut, portal bisa diakses lagi",
      lambda: "dilayani oleh" in run("outsider", *WAN_PORTAL)[1])

print("== Korelasi log (insiden) ==")
run("branch-client", "sh", "-c", "for i in $(seq 15); do dig +short +tries=1 nx$i.nusa.lab >/dev/null; done")
check("Pengintaian DNS dikenali", lambda: log_has("incidents", "DNSRecon", "10.20.10.100"), 30)
check("Blokir IPS tercatat sebagai insiden", lambda: log_has("incidents", "IPSBlock", "10.10.0.66"), 10)
run("branch-client", "curl", "-s", "-o", "/dev/null", "--cacert", "/pki/ca.crt", f"{PORTAL}?n=[1-160]")
check("Banjir request dikenali", lambda: log_has("incidents", "RateLimitAbuse", "10.20.10.100"), 30)
check("Insiden diteruskan ke Alertmanager", lambda: log_has("alerts", "FIRING", "DNSRecon"), 60)

print()
if failures:
    print(f"{len(failures)} pengujian gagal.")
    sys.exit(1)
print("Semua pengujian lulus.")
