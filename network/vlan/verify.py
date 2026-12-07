#!/usr/bin/env python3
"""Uji segmentasi VLAN 802.1Q dan routing antar-VLAN."""
import pathlib
import subprocess
import sys
import time

COMPOSE = ["docker", "compose", "-f", str(pathlib.Path(__file__).resolve().with_name("compose.yaml"))]
failures = []


def sh(*args):
    return subprocess.run([*COMPOSE, *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=600)


def run(node, command):
    return sh("exec", "-T", node, "sh", "-c", command)


def check(name, condition):
    ok = False
    for _ in range(10):
        ok = condition()
        if ok:
            break
        time.sleep(1)
    print(f"[{'LULUS' if ok else 'GAGAL'}] {name}", flush=True)
    if not ok:
        failures.append(name)


up = sh("up", "-d", "--build")
if up.returncode:
    sys.exit(up.stdout + up.stderr)

ping = "ping -c1 -W1 {} >/dev/null"
http = "curl -s --max-time 3 http://172.31.20.11/"

# Gateway harus hidup dulu, agar tes "diblokir" tidak lulus hanya karena router mati.
for node, gateway in (("staff1", "172.31.10.1"), ("server", "172.31.20.1"), ("guest", "172.31.30.1")):
    check(f"{node} menjangkau gateway VLAN-nya", lambda: run(node, ping.format(gateway)).returncode == 0)
check("Antar host dalam VLAN 10 terhubung",
      lambda: run("staff1", ping.format("172.31.10.12")).returncode == 0)
check("Frame memakai tag 802.1Q VLAN 10",
      lambda: "vlan protocol 802.1Q id 10" in run("staff1", "ip -d link show eth0.10").stdout)
check("Staff (VLAN 10) mengakses server (VLAN 20) lewat router",
      lambda: "server-vlan20" in run("staff1", http).stdout)
check("Staff tidak bisa ping server (hanya HTTP yang dibuka)",
      lambda: run("staff1", ping.format("172.31.20.11")).returncode != 0)
check("Tamu (VLAN 30) tidak bisa mengakses server", lambda: run("guest", http).returncode != 0)
check("Tamu tidak bisa menjangkau staff",
      lambda: run("guest", ping.format("172.31.10.11")).returncode != 0)
check("Memalsukan alamat VLAN lain tanpa tag yang benar tidak tembus",
      lambda: run("guest", "ip addr add 172.31.10.99/24 dev eth0.30 && "
                           "! ping -c1 -W1 -I 172.31.10.99 172.31.10.11 >/dev/null; "
                           "r=$?; ip addr del 172.31.10.99/24 dev eth0.30; exit $r").returncode == 0)

sh("down")
print()
if failures:
    print(f"::error title=VLAN::{', '.join(failures)}")
    print(f"{len(failures)} pengujian gagal.")
    sys.exit(1)
print("Semua pengujian lulus.")
