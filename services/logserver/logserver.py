#!/usr/bin/env python3
"""Server log terpusat ringan: syslog UDP :514 dan webhook alert HTTP :8080."""
import json
import logging
import socket
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from logging.handlers import RotatingFileHandler

from correlate import Correlator

ALERTMANAGER = "http://10.10.30.13:9093/api/v2/alerts"


def make_logger(name):
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    fmt = logging.Formatter(f"%(asctime)s {name} %(message)s")
    # Dirotasi agar log tidak memenuhi disk.
    for handler in (RotatingFileHandler(f"/logs/{name}.log", maxBytes=1_000_000, backupCount=3),
                    logging.StreamHandler()):
        handler.setFormatter(fmt)
        logger.addHandler(handler)
    return logger


events = make_logger("events")
alerts = make_logger("alerts")
incidents = make_logger("incidents")


def clean(text):
    """Buang karakter kontrol agar pengirim tidak bisa memalsukan baris log."""
    return "".join(c if c.isprintable() else " " for c in str(text)).strip()


def raise_incident(rule, ip, text):
    incidents.info("%s ip=%s %s", rule, ip, text)
    body = json.dumps([{"labels": {"alertname": rule, "severity": "critical", "ip": ip},
                        "annotations": {"summary": f"{text} (IP {ip})"}}]).encode()
    try:
        urllib.request.urlopen(urllib.request.Request(
            ALERTMANAGER, body, {"Content-Type": "application/json"}), timeout=3)
    except OSError as error:
        incidents.info("gagal mengirim ke Alertmanager: %s", error)


def syslog_server():
    correlator = Correlator()
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("0.0.0.0", 514))
    while True:
        data, (source, _) = sock.recvfrom(8192)
        message = clean(data.decode(errors="replace"))
        events.info("%s %s", source, message)
        found = correlator.feed(source, message, time.monotonic())
        if found:
            threading.Thread(target=raise_incident, args=found, daemon=True).start()


class AlertWebhook(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 < length <= 1_000_000:
                raise ValueError("ukuran body tidak wajar")
            for alert in json.loads(self.rfile.read(length))["alerts"]:
                alerts.info("%s %s: %s", clean(alert["status"]).upper(),
                            clean(alert["labels"].get("alertname", "?")),
                            clean(alert.get("annotations", {}).get("summary", "")))
            self.send_response(204)
        except (ValueError, KeyError, TypeError, AttributeError):
            self.send_response(400)
        self.end_headers()

    def log_message(self, *args):
        pass


threading.Thread(target=syslog_server, daemon=True).start()
ThreadingHTTPServer(("0.0.0.0", 8080), AlertWebhook).serve_forever()
