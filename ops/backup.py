#!/usr/bin/env python3
"""Backup dan restore kunci serta sertifikat lab, terenkripsi AES-256.

    BACKUP_PASSPHRASE=... python ops/backup.py backup  backups/lab.enc
    BACKUP_PASSPHRASE=... python ops/backup.py restore backups/lab.enc

Restore membutuhkan volume yang sudah ada: jalankan "docker compose create" dulu.
"""
import hashlib
import os
import pathlib
import subprocess
import sys

VOLUMES = ["pki-ca", "pki-lb", "pki-public", "wg-hq", "wg-branch"]
CIPHER = "openssl enc -aes-256-cbc -pbkdf2 -iter 200000 -salt -pass env:BACKUP_PASSPHRASE"


def container(script, mode, data=None):
    mounts = [arg for v in VOLUMES for arg in ("-v", f"nusaedge_{v}:/data/{v}:{mode}")]
    return subprocess.run(
        ["docker", "run", "--rm", "-i", "--network", "none", "-e", "BACKUP_PASSPHRASE",
         *mounts, "nusaedge/netbox:local", "sh", "-c", script],
        input=data, capture_output=True, timeout=120,
    )


def backup(path):
    p = container(f"set -o pipefail; tar -C /data -czf - . | {CIPHER}", "ro")
    if p.returncode or not p.stdout:
        sys.exit(f"backup gagal: {p.stderr.decode(errors='replace')}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(p.stdout)
    pathlib.Path(f"{path}.sha256").write_text(hashlib.sha256(p.stdout).hexdigest() + "\n")
    print(f"backup tersimpan: {path} ({len(p.stdout)} byte)")


def restore(path):
    data = path.read_bytes()
    expected = pathlib.Path(f"{path}.sha256").read_text().strip()
    if hashlib.sha256(data).hexdigest() != expected:
        sys.exit("restore dibatalkan: checksum tidak cocok (file rusak)")
    # Dekripsi dan periksa seluruh arsip dulu, baru tulis ke volume.
    p = container(f"set -o pipefail; {CIPHER} -d > /tmp/a.tgz && tar -tzf /tmp/a.tgz >/dev/null "
                  "&& tar -C /data -xzf /tmp/a.tgz", "rw", data)
    if p.returncode:
        sys.exit("restore gagal: passphrase salah atau arsip rusak")
    print("restore selesai")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("backup", "restore"):
        sys.exit(__doc__)
    if len(os.environ.get("BACKUP_PASSPHRASE", "")) < 12:
        sys.exit("BACKUP_PASSPHRASE wajib diisi, minimal 12 karakter")
    {"backup": backup, "restore": restore}[sys.argv[1]](pathlib.Path(sys.argv[2]))
