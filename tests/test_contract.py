"""The contract decides what may be stored. These tests break it on purpose."""
import json
import unittest

from generate import events
from pipeline.contract import ContractError, hashed, load, protect

CONTRACT = load()
KEY = "test-salt"
EVENT = {"event_id": "e1", "event_time": "2026-12-01T09:00:00", "event_type": "purchase",
         "fan_email": "Jo@Example.com ", "fan_name": "Jo Reyes", "ip_address": "203.0.113.57",
         "country": "US", "amount_cents": 999}


class Protect(unittest.TestCase):
    def test_each_rule(self):
        stored = protect(EVENT, CONTRACT, KEY)
        self.assertNotIn("fan_name", stored)
        self.assertEqual(stored["ip_address"], "203.0.113.0")
        self.assertEqual(stored["fan_email"], hashed("jo@example.com", KEY))
        self.assertEqual(stored["amount_cents"], 999)

    def test_same_fan_matches_whatever_the_case(self):
        a = protect(EVENT, CONTRACT, KEY)["fan_email"]
        b = protect(EVENT | {"fan_email": "jo@example.com"}, CONTRACT, KEY)["fan_email"]
        self.assertEqual(a, b)

    def test_another_salt_gives_another_hash(self):
        self.assertNotEqual(protect(EVENT, CONTRACT, KEY)["fan_email"],
                            protect(EVENT, CONTRACT, "other")["fan_email"])

    def test_broken_records_are_refused(self):
        for broken in (EVENT | {"phone": "555-0100"}, {k: v for k, v in EVENT.items() if k != "event_id"},
                       EVENT | {"amount_cents": "999"}, EVENT | {"event_type": "refund"},
                       EVENT | {"ip_address": "not an address"}):
            with self.assertRaises(ContractError):
                protect(broken, CONTRACT, KEY)


class Generator(unittest.TestCase):
    def test_same_day_and_seed_repeat(self):
        self.assertEqual(list(events("2026-12-01", 50, 1)), list(events("2026-12-01", 50, 1)))

    def test_every_invented_event_passes_and_no_email_survives(self):
        raw = list(events("2026-12-01", 500, 1))
        stored = json.dumps([protect(e, CONTRACT, KEY) for e in raw])
        self.assertNotIn("@", stored)
        self.assertNotIn("Reyes", stored)


if __name__ == "__main__":
    unittest.main()
