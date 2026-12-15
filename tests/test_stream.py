"""The streaming load: new lines only, half-written lines wait, and a restart resumes without repeats."""
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from generate import events
from pipeline.contract import load
from pipeline.store import create
from pipeline.stream import read_new

CONTRACT = load()


def count(db):
    return db.execute("SELECT COUNT(*) FROM events").fetchone()[0]


class Stream(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.source = Path(self.folder.name, "live.jsonl")
        self.db_path = Path(self.folder.name, "fans.db")
        self.lines = [json.dumps(e) for e in events("2026-12-02", 160, 2)]
        self.db = sqlite3.connect(self.db_path)
        create(self.db, CONTRACT)

    def tearDown(self):
        self.db.close()
        self.folder.cleanup()

    def append(self, text):
        with open(self.source, "a") as f:
            f.write(text)

    def test_only_new_complete_lines_are_loaded(self):
        self.append("".join(l + "\n" for l in self.lines[:100]))
        self.assertEqual(read_new(self.source, self.db, CONTRACT, "k"), (100, 0))
        self.append("".join(l + "\n" for l in self.lines[100:150]) + self.lines[150][:40])
        self.assertEqual(read_new(self.source, self.db, CONTRACT, "k"), (50, 0))
        self.append(self.lines[150][40:] + "\n")
        self.assertEqual(read_new(self.source, self.db, CONTRACT, "k"), (1, 0))
        self.assertEqual(count(self.db), 151)

    def test_restart_resumes_without_repeats(self):
        self.append("".join(l + "\n" for l in self.lines[:80]))
        read_new(self.source, self.db, CONTRACT, "k")
        self.db.close()
        self.db = sqlite3.connect(self.db_path)
        self.append("".join(l + "\n" for l in self.lines[80:]))
        self.assertEqual(read_new(self.source, self.db, CONTRACT, "k"), (80, 0))
        self.assertEqual(count(self.db), 160)

    def test_bad_line_is_refused_and_the_stream_moves_on(self):
        self.append(self.lines[0] + "\n{broken\n" + self.lines[1] + "\n")
        self.assertEqual(read_new(self.source, self.db, CONTRACT, "k"), (2, 1))


if __name__ == "__main__":
    unittest.main()
