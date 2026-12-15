"""Follow a growing file and load each new line through the same contract as the batch load.

    python3 -m pipeline.stream data/raw/live.jsonl --db data/fans.db

It remembers how far it read, in the database itself, so a restart picks up where it stopped and never loads a line
twice. A line still being written (no newline yet) waits for the next pass.
"""
import argparse
import json
import time
from pathlib import Path

from .contract import ContractError, load, protect, salt
from .store import connect, create, insert


def offset(db, source):
    db.execute("CREATE TABLE IF NOT EXISTS stream_state (source TEXT PRIMARY KEY, offset INTEGER)")
    row = db.execute("SELECT offset FROM stream_state WHERE source = ?", (source,)).fetchone()
    return row[0] if row else 0


def read_new(source, db, contract, key):
    """Load every complete line added since the last pass. Returns how many were stored and refused."""
    name = str(Path(source).resolve())
    start = offset(db, name)
    with open(source, "rb") as f:
        f.seek(start)
        chunk = f.read()
    complete = chunk[: chunk.rfind(b"\n") + 1]
    stored = refused = 0
    for line in complete.decode().splitlines():
        try:
            insert(db, protect(json.loads(line), contract, key))
            stored += 1
        except (ContractError, json.JSONDecodeError) as error:
            # like the batch load: where and why, never what the line said
            db.execute("INSERT INTO refused VALUES (?, ?, ?)", (Path(source).name, None, str(error)))
            refused += 1
    db.execute("INSERT OR REPLACE INTO stream_state VALUES (?, ?)", (name, start + len(complete)))
    db.commit()  # the rows and the new position are saved together, so a crash cannot skip or repeat a line
    return stored, refused


def main():
    parser = argparse.ArgumentParser(description="Follow a growing file of fan events.")
    parser.add_argument("source")
    parser.add_argument("--db", default="data/fans.db")
    parser.add_argument("--every", type=float, default=1.0, help="seconds between passes")
    args = parser.parse_args()
    contract = load()
    Path(args.db).parent.mkdir(parents=True, exist_ok=True)
    db = connect(args.db)
    create(db, contract)
    # shortcut: polling a file stands in for a message queue such as Kafka; the contract step would not change
    while True:
        stored, refused = read_new(args.source, db, contract, salt())
        if stored or refused:
            print(f"+{stored} stored, +{refused} refused")
        time.sleep(args.every)


if __name__ == "__main__":
    main()
