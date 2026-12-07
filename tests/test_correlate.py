"""Unit test aturan korelasi: python -m unittest discover -s tests -p "test_*.py" """
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "services" / "logserver"))
from correlate import Correlator  # noqa: E402

NX = "<30>dnsmasq[7]: 4 10.20.10.100/5353 config x.nusa.lab is NXDOMAIN"
IPS = "<12>fw-hq: IPS: memblokir 10.10.0.66 (port scan)"


class CorrelatorTest(unittest.TestCase):
    def test_threshold(self):
        c = Correlator()
        results = [c.feed("10.10.20.53", NX, t) for t in range(10)]
        self.assertEqual(results[:9], [None] * 9)
        self.assertEqual(results[9][:2], ("DNSRecon", "10.20.10.100"))

    def test_slow_events_do_not_trigger(self):
        c = Correlator()
        self.assertTrue(all(c.feed("10.10.20.53", NX, t * 30) is None for t in range(20)))

    def test_untrusted_source_is_ignored(self):
        self.assertIsNone(Correlator().feed("10.20.10.100", IPS, 0))

    def test_cooldown(self):
        c = Correlator()
        self.assertIsNotNone(c.feed("10.10.30.254", IPS, 0))
        self.assertIsNone(c.feed("10.10.30.254", IPS, 10))
        self.assertIsNotNone(c.feed("10.10.30.254", IPS, 400))


if __name__ == "__main__":
    unittest.main()
