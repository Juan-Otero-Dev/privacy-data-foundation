"""An email put in the wrong place must not reach the database, not even in the reason a line was refused."""
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from generate import events
from pipeline.batch import load_file
from pipeline.checks import run_all
from pipeline.contract import load
from pipeline.store import create
from pipeline.stream import read_new

CONTRACT = load()
EMAIL = "misplaced.jo@example.com"
GOOD = next(events("2026-12-01", 1, 1)) | {"fan_email": EMAIL, "fan_name": EMAIL}
MISPLACED = {
    "in a field with fixed values": json.dumps(GOOD | {"event_type": EMAIL}),
    "as a field name": json.dumps(GOOD | {EMAIL: 1}),
    "in the address": json.dumps(GOOD | {"ip_address": EMAIL}),
    "in a field of the wrong type": json.dumps(GOOD | {"fan_email": [EMAIL]}),
    "in a number field": json.dumps(GOOD | {"amount_cents": EMAIL}),
    "in a line that is not JSON": "{" + EMAIL,
    "as the whole line": json.dumps(EMAIL),
}

UNREADABLE = {
    "only a number": b"5",
    "an empty list": b"[]",
    "a list of records": b"[{}]",
    "nothing at all": b"null",
    "bytes that are not text": b'{"event_id": "\xff"}',
    "half of a character": json.dumps(GOOD | {"country": "\ud800"}).encode(),
    "a number too big to store": json.dumps(GOOD | {"amount_cents": 2 ** 63}).encode(),
    "a number with 5,000 digits": b'{"amount_cents": ' + b"9" * 5000 + b"}",
    "lists nested 100,000 deep": b"[" * 100_000,
}


class Refused(unittest.TestCase):
    def test_a_line_nobody_can_read_is_refused_and_the_next_one_loads(self):
        for loader in (load_file, read_new):
            for what, line in UNREADABLE.items():
                with self.subTest(load=loader.__name__, line=what), tempfile.TemporaryDirectory() as folder:
                    source = Path(folder, "events.jsonl")
                    after = json.dumps(GOOD | {"event_id": "after"}).encode()
                    source.write_bytes(line + b"\n" + after + b"\n")
                    db = sqlite3.connect(":memory:")
                    self.addCleanup(db.close)
                    create(db, CONTRACT)
                    self.assertEqual(loader(source, db, CONTRACT, "k"), (1, 1))
                    self.assertEqual(db.execute("SELECT event_id FROM events").fetchall(), [("after",)])

    def test_a_misplaced_email_is_nowhere_in_the_database_file(self):
        for loader in (load_file, read_new):
            for place, line in MISPLACED.items():
                with self.subTest(load=loader.__name__, place=place), tempfile.TemporaryDirectory() as folder:
                    source, path = Path(folder, "events.jsonl"), Path(folder, "fans.db")
                    source.write_text(json.dumps(GOOD) + "\n" + line + "\n")
                    db = sqlite3.connect(path)
                    create(db, CONTRACT)
                    self.assertEqual(loader(source, db, CONTRACT, "k"), (1, 1))
                    db.close()
                    self.assertNotIn(EMAIL.encode(), path.read_bytes())

    def test_an_email_in_a_free_text_field_is_stored_and_the_check_says_so(self):
        for field in ("event_id", "event_time", "country"):
            with self.subTest(field=field), tempfile.TemporaryDirectory() as folder:
                source = Path(folder, "events.jsonl")
                source.write_text(json.dumps(GOOD | {field: EMAIL}) + "\n")
                db = sqlite3.connect(":memory:")
                create(db, CONTRACT)
                load_file(source, db, CONTRACT, "k")
                self.assertEqual([c.name for c in run_all(db, CONTRACT) if not c.passed], ["no raw email in storage"])
                db.close()


if __name__ == "__main__":
    unittest.main()
