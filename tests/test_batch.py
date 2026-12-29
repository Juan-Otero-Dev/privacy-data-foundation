"""The batch load: everything stored went through the contract, and the checks look for a plain email in it."""
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from generate import events
from pipeline.batch import load_file
from pipeline.checks import run_all
from pipeline.contract import load
from pipeline.store import create, insert

CONTRACT = load()


class Batch(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.source = Path(self.folder.name, "events.jsonl")
        lines = [json.dumps(e) for e in events("2026-12-01", 300, 1)]
        lines.insert(10, json.dumps({"event_id": "bad", "phone": "555-0100"}))
        lines.insert(20, "{not json")
        self.source.write_text("\n".join(lines) + "\n")
        self.db = sqlite3.connect(":memory:")
        create(self.db, CONTRACT)

    def tearDown(self):
        self.db.close()
        self.folder.cleanup()

    def test_good_lines_stored_bad_lines_refused_without_their_data(self):
        self.assertEqual(load_file(self.source, self.db, CONTRACT, "k"), (300, 2))
        refused = self.db.execute("SELECT * FROM refused").fetchall()
        self.assertEqual([r[1] for r in refused], [11, 21])
        self.assertNotIn("555-0100", json.dumps(refused))

    def test_loading_twice_changes_nothing(self):
        load_file(self.source, self.db, CONTRACT, "k")
        load_file(self.source, self.db, CONTRACT, "k")
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM events").fetchone()[0], 300)

    def test_every_check_passes(self):
        load_file(self.source, self.db, CONTRACT, "k")
        self.assertEqual([c.name for c in run_all(self.db, CONTRACT) if not c.passed], [])

    def test_the_email_check_catches_a_leak(self):
        load_file(self.source, self.db, CONTRACT, "k")
        insert(self.db, {"event_id": "leak", "event_time": "t", "event_type": "view",
                         "fan_email": "jo@example.com", "ip_address": "x", "country": "US", "amount_cents": None})
        failed = [c.name for c in run_all(self.db, CONTRACT) if not c.passed]
        self.assertEqual(failed, ["no raw email in storage"])

    def test_no_column_for_a_dropped_field(self):
        columns = [r[1] for r in self.db.execute("PRAGMA table_info(events)")]
        self.assertNotIn("fan_name", columns)


if __name__ == "__main__":
    unittest.main()
