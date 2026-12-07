#!/usr/bin/env python3
"""Uji klaster: deployment, network policy, self-healing, rolling update."""
import json
import pathlib
import subprocess
import sys
import time

COMPOSE = ["docker", "compose", "-f", str(pathlib.Path(__file__).resolve().with_name("compose.yaml"))]
failures = []


def sh(*args, timeout=300):
    return subprocess.run([*COMPOSE, *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=timeout)


def kubectl(*args):
    return sh("exec", "-T", "k3s", "kubectl", *args)


def wait_for(condition, timeout=240):
    end = time.time() + timeout
    while time.time() < end:
        if condition():
            return True
        time.sleep(3)
    return False


def check(name, ok):
    print(f"[{'LULUS' if ok else 'GAGAL'}] {name}", flush=True)
    if not ok:
        failures.append(name)


def in_pod(pod, command):
    return kubectl("-n", "nusaedge", "exec", pod, "--", "sh", "-c", command)


def client(name, labels):
    overrides = {"spec": {
        "securityContext": {"runAsNonRoot": True, "runAsUser": 101,
                            "seccompProfile": {"type": "RuntimeDefault"}},
        "containers": [{"name": name, "image": "nginxinc/nginx-unprivileged:1.28-alpine",
                        "command": ["sleep", "3600"],
                        "securityContext": {"allowPrivilegeEscalation": False,
                                            "capabilities": {"drop": ["ALL"]}}}]}}
    kubectl("-n", "nusaedge", "run", name, "--image=nginxinc/nginx-unprivileged:1.28-alpine",
            f"--labels={labels}", "--restart=Never", f"--overrides={json.dumps(overrides)}")


def web_pods():
    out = kubectl("-n", "nusaedge", "get", "pods", "-l", "app=web", "-o", "json").stdout
    items = json.loads(out)["items"] if out else []
    return [p["metadata"]["name"] for p in items
            if not p["metadata"].get("deletionTimestamp")
            and all(c["ready"] for c in p["status"].get("containerStatuses", [{"ready": False}]))]


up = sh("up", "-d")
if up.returncode:
    sys.exit(up.stdout + up.stderr)

print("== Klaster ==")
check("Node k3s Ready", wait_for(lambda: " Ready " in kubectl("get", "nodes", "--no-headers").stdout))
check("Manifest diterapkan", wait_for(lambda: kubectl("apply", "-k", "/manifests").returncode == 0, 60))
check("Deployment 2 replika siap",
      kubectl("-n", "nusaedge", "rollout", "status", "deploy/web", "--timeout=240s").returncode == 0)

client("allowed", "access=web")
client("denied", "access=none")
kubectl("-n", "nusaedge", "wait", "--for=condition=Ready", "pod/allowed", "pod/denied", "--timeout=120s")
fetch = "wget -qO- -T 3 http://web/"

print("== Keamanan ==")
check("Pod berlabel access=web bisa mengakses aplikasi",
      wait_for(lambda: "NusaEdge" in in_pod("allowed", fetch).stdout, 60))
check("Pod lain diblokir NetworkPolicy",
      wait_for(lambda: in_pod("denied", fetch).returncode != 0, 60))
rejected = kubectl("-n", "nusaedge", "run", "rootpod", "--image=alpine:3.23", "--restart=Never")
check("Pod tanpa pengaman ditolak (Pod Security restricted)",
      rejected.returncode != 0 and "violates PodSecurity" in rejected.stderr)

print("== Self-healing dan rolling update ==")
before = web_pods()
kubectl("-n", "nusaedge", "delete", "pod", before[0] if before else "tidak-ada", "--wait=false")
check("Pod yang dihapus otomatis diganti",
      wait_for(lambda: len(web_pods()) == 2 and set(web_pods()) != set(before), 120))

loop = ("ok=0; fail=0; end=$(($(date +%s)+40)); while [ $(date +%s) -lt $end ]; do "
        "if wget -qO- -T 2 http://web/ >/dev/null 2>&1; then ok=$((ok+1)); else fail=$((fail+1)); fi; "
        "sleep 0.2; done; echo $ok $fail")
traffic = subprocess.Popen([*COMPOSE, "exec", "-T", "k3s", "kubectl", "-n", "nusaedge", "exec",
                            "allowed", "--", "sh", "-c", loop], stdout=subprocess.PIPE, text=True)
time.sleep(3)
old = set(web_pods())
kubectl("-n", "nusaedge", "rollout", "restart", "deploy/web")
rolled = kubectl("-n", "nusaedge", "rollout", "status", "deploy/web", "--timeout=120s").returncode == 0
check("Rolling update selesai", rolled and wait_for(lambda: not old & set(web_pods()), 60))
ok, fail = map(int, traffic.communicate(timeout=120)[0].split())
check(f"Tanpa downtime selama update ({ok} request sukses, {fail} gagal)", ok > 50 and fail == 0)

print()
if failures:
    print(f"::error title=Kubernetes::{', '.join(failures)}")
    print(f"{len(failures)} pengujian gagal.")
    sys.exit(1)
print("Semua pengujian lulus.")
