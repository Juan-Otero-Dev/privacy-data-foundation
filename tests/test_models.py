"""The reporting views, checked against counts worked out by hand."""
import sqlite3
import unittest

from pipeline.contract import load
from pipeline.models import build
from pipeline.store import create, insert

CONTRACT = load()


def event(n, fan, kind, time):
    return {"event_id": f"e{n}", "event_time": time, "event_type": kind, "fan_email": fan,
            "ip_address": "192.0.2.0", "country": "US", "amount_cents": 999 if kind == "purchase" else None}


class Models(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        create(self.db, CONTRACT)
        rows = [
            ("a", "signup", "2026-12-01T09:00:00"), ("a", "purchase", "2026-12-01T10:00:00"),
            ("b", "signup", "2026-12-01T11:00:00"), ("b", "view", "2026-12-01T12:00:00"),
            ("c", "purchase", "2026-12-01T08:00:00"), ("c", "signup", "2026-12-01T09:30:00"),
            ("a", "view", "2026-12-02T09:00:00"),
        ]
        for n, (fan, kind, time) in enumerate(rows):
            insert(self.db, event(n, fan, kind, time))
        self.names = build(self.db)

    def tearDown(self):
        self.db.close()

    def test_both_views_build(self):
        self.assertEqual(self.names, ["daily_active_fans", "signup_conversion"])

    def test_daily_active_fans(self):
        rows = self.db.execute("SELECT * FROM daily_active_fans ORDER BY day").fetchall()
        self.assertEqual(rows, [("2026-12-01", 3, 6), ("2026-12-02", 1, 1)])

    def test_a_purchase_before_sign_up_does_not_count(self):
        # a and c both bought, but c bought before signing up, so only a converted
        rows = self.db.execute("SELECT * FROM signup_conversion").fetchall()
        self.assertEqual(rows, [("2026-12-01", 3, 1, 33.3)])


if __name__ == "__main__":
    unittest.main()
