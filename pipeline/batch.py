"""Load one day's file into SQLite, through the contract, before a record reaches the database.

    python3 -m pipeline.batch data/raw/events-2026-12-01.jsonl --db data/fans.db
"""
import argparse
import json
from pathlib import Path

from .checks import run_all
from .contract import ContractError, load, protect, salt
from .store import connect, create, insert


def load_file(source, db, contract, key):
    """Protect and store every line. Returns how many were stored and how many were refused."""
    stored = refused = 0
    for number, line in enumerate(Path(source).read_text().splitlines(), start=1):
        try:
            record = protect(json.loads(line), contract, key)
        except (ContractError, json.JSONDecodeError) as error:
            db.execute("INSERT INTO refused VALUES (?, ?, ?)", (Path(source).name, number, str(error)))
            refused += 1
            continue
        insert(db, record)
        stored += 1
    db.commit()
    return stored, refused


def main():
    parser = argparse.ArgumentParser(description="Load a day of fan events through the data contract.")
    parser.add_argument("source")
    parser.add_argument("--db", default="data/fans.db")
    args = parser.parse_args()
    contract = load()
    Path(args.db).parent.mkdir(parents=True, exist_ok=True)
    db = connect(args.db)
    create(db, contract)
    stored, refused = load_file(args.source, db, contract, salt())
    print(f"Stored {stored}, refused {refused}.")
    for check in run_all(db, contract):
        print(f"  {'pass' if check.passed else 'FAIL'}  {check.name}: {check.detail}")


if __name__ == "__main__":
    main()
