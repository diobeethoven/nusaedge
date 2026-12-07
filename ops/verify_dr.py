#!/usr/bin/env python3
"""Simulasi bencana: backup, HAPUS volume lab, pulihkan, lalu buktikan identik.

PERHATIAN: menghapus seluruh volume lab utama (termasuk log). Lab harus sedang berjalan.
"""
import os
import pathlib
import secrets
import subprocess
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
failures = []


def run(*cmd, env=None):
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=300, env=env)


def check(name, ok):
    print(f"[{'LULUS' if ok else 'GAGAL'}] {name}", flush=True)
    if not ok:
        failures.append(name)


def identity():
    """Sidik jari CA dan kunci publik VPN."""
    ca = run("docker", "compose", "exec", "-T", "branch-client", "openssl", "x509",
             "-noout", "-fingerprint", "-sha256", "-in", "/pki/ca.crt").stdout.strip()
    wg = run("docker", "compose", "exec", "-T", "fw-hq", "wg", "show", "wg0", "public-key").stdout.strip()
    return ca, wg


def portal_ok():
    for _ in range(30):
        p = run("docker", "compose", "exec", "-T", "branch-client", "curl", "-s", "--max-time", "4",
                "--cacert", "/pki/ca.crt", "https://portal.nusa.lab/")
        if "dilayani oleh" in p.stdout:
            return True
        time.sleep(2)
    return False


env = dict(os.environ, BACKUP_PASSPHRASE=secrets.token_urlsafe(24))
before = identity()
if not all(before):
    sys.exit("Lab belum berjalan. Jalankan dulu: docker compose up -d")

with tempfile.TemporaryDirectory() as tmp:
    archive = str(pathlib.Path(tmp) / "lab.enc")
    check("Backup terenkripsi dibuat",
          run(sys.executable, "ops/backup.py", "backup", archive, env=env).returncode == 0)
    check("Isi backup tidak terbaca tanpa dekripsi",
          b"PRIVATE KEY" not in pathlib.Path(archive).read_bytes())

    run("docker", "compose", "down", "-v")
    run("docker", "compose", "create")

    wrong = dict(env, BACKUP_PASSPHRASE="passphrase-yang-salah")
    check("Passphrase salah ditolak",
          run(sys.executable, "ops/backup.py", "restore", archive, env=wrong).returncode != 0)
    started = time.time()
    check("Restore berhasil",
          run(sys.executable, "ops/backup.py", "restore", archive, env=env).returncode == 0)
    run("docker", "compose", "up", "-d")
    check("Layanan pulih setelah volume dihapus", portal_ok())
    print(f"       waktu pemulihan: {time.time() - started:.0f} detik")
    check("CA dan kunci VPN identik dengan sebelum bencana", identity() == before)

print()
if failures:
    print(f"::error title=DR::{', '.join(failures)}")
    sys.exit(1)
print("Semua pengujian lulus.")
