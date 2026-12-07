#!/usr/bin/env python3
"""Uji lab Ansible. Lab Ansible di-reset dari awal setiap kali dijalankan."""
import pathlib
import re
import subprocess
import sys

COMPOSE = ["docker", "compose", "-f", str(pathlib.Path(__file__).resolve().with_name("compose.yaml"))]
failures = []


def annotate(title, text):
    """Tampilkan penyebab gagal di halaman ringkasan GitHub Actions."""
    tail = chr(10).join(text.splitlines()[-30:])[-3000:]
    escaped = tail.replace("%", "%25").replace(chr(10), "%0A")
    print(f"::error title={title}::{escaped}", flush=True)


def compose(*args, check=False):
    p = subprocess.run([*COMPOSE, *args], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=600)
    if check and p.returncode:
        annotate("compose " + " ".join(args), p.stdout + p.stderr)
        sys.exit(p.stdout + p.stderr)
    return p


def control(*cmd):
    return compose("--profile", "tools", "run", "--rm", "-T", "control", *cmd)


def ssh_ok(user, host):
    return control("ssh", "-i", "/keys/id_ed25519", "-o", "BatchMode=yes",
                   "-o", "ConnectTimeout=5", f"{user}@{host}", "true").returncode == 0


def auth_methods(host):
    """Metode login yang ditawarkan server."""
    p = control("ssh", "-o", "BatchMode=yes", "-o", "PreferredAuthentications=none",
                f"deploy@{host}", "true")
    m = re.search(r"Permission denied \(([^)]*)\)", p.stderr)
    return m.group(1).split(",") if m else []


def check(name, ok):
    print(f"[{'LULUS' if ok else 'GAGAL'}] {name}", flush=True)
    if not ok:
        failures.append(name)


def recap(output):
    """{host: (changed, unreachable, failed)} dari PLAY RECAP."""
    rows = re.findall(r"^(\S+)\s*:\s*ok=\d+\s+changed=(\d+)\s+unreachable=(\d+)\s+failed=(\d+)",
                      output, re.M)
    return {h: (int(c), int(u), int(f)) for h, c, u, f in rows}


compose("--profile", "tools", "down", "-v", check=True)
compose("--profile", "tools", "build", check=True)
control("true")  # buat kunci SSH
compose("up", "-d", check=True)

print("== Kondisi awal (sengaja lemah) ==")
check("Password login masih ditawarkan", "password" in auth_methods("srv1"))
check("Root bisa login lewat SSH", ssh_ok("root", "srv1"))
check("User biasa bisa login lewat SSH", ssh_ok("intern", "srv1"))

print("== Menjalankan playbook ==")
first = control("ansible-playbook", "site.yml")
if first.returncode:
    print(first.stdout + first.stderr)
check("Playbook pertama sukses", first.returncode == 0)
second = control("ansible-playbook", "site.yml")
result = recap(second.stdout)
idempotent = second.returncode == 0 and len(result) == 2 and all(v == (0, 0, 0) for v in result.values())
if not idempotent:
    print(second.stdout + second.stderr)
check("Idempoten: run kedua tanpa perubahan", idempotent)

print("== Sesudah hardening ==")
for host in ("srv1", "srv2"):
    check(f"{host}: hanya login dengan SSH key", auth_methods(host) == ["publickey"])
    check(f"{host}: root ditolak", not ssh_ok("root", host))
    check(f"{host}: user di luar grup sshadmin ditolak", not ssh_ok("intern", host))
    check(f"{host}: admin tetap bisa masuk", ssh_ok("deploy", host))
    page = control("python", "-c",
                   f"import urllib.request as u; r=u.urlopen('http://{host}/', timeout=5);"
                   "print(r.headers['Server']); print(r.read().decode())").stdout
    check(f"{host}: web aktif tanpa membocorkan versi",
          f"NusaEdge {host}" in page and page.splitlines()[0] == "nginx")

print()
if failures:
    annotate("Ansible", ", ".join(failures) + chr(10) + first.stdout + first.stderr)
    print(f"{len(failures)} pengujian gagal.")
    sys.exit(1)
print("Semua pengujian lulus.")
