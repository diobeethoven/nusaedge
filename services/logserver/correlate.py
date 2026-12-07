"""Aturan korelasi log: dari banyak baris log menjadi satu insiden keamanan."""
import re
from collections import defaultdict, deque

# nama: (sumber tepercaya, pola, ambang, jendela detik, keterangan)
# Baris hanya dihitung jika berasal dari perangkat yang memang berhak mengirimnya.
RULES = {
    "IPSBlock": ("10.10.30.254", re.compile(r"IPS: memblokir ([\d.]+)"), 1, 60,
                 "firewall memblokir port scanner"),
    "DNSRecon": ("10.10.20.53", re.compile(r"dnsmasq\[\d+\]: \d+ ([\d.]+)/\d+ .* is NXDOMAIN"), 10, 60,
                 "banyak pencarian nama yang tidak ada"),
    "RateLimitAbuse": ("10.10.10.10", re.compile(r"haproxy\[\d+\]: ([\d.]+):\d+ .* 429 "), 10, 60,
                       "banyak request ditolak karena melewati batas laju"),
}
COOLDOWN = 300  # satu insiden per aturan dan IP dalam 5 menit


class Correlator:
    def __init__(self):
        self.hits = defaultdict(deque)
        self.reported = {}

    def feed(self, source, message, now):
        """Kembalikan (aturan, ip, keterangan) bila ambang terlampaui, selain itu None."""
        for name, (trusted, pattern, threshold, window, text) in RULES.items():
            if source != trusted:
                continue
            match = pattern.search(message)
            if not match:
                continue
            key = (name, match.group(1))
            if now - self.reported.get(key, -COOLDOWN) < COOLDOWN:
                return None
            hits = self.hits[key]
            hits.append(now)
            while hits and now - hits[0] > window:
                hits.popleft()
            if len(hits) >= threshold:
                hits.clear()
                self.reported[key] = now
                return name, match.group(1), text
        return None
