"""Build the reporting views from the SQL files in models/. They read only protected columns, so a report can never
show more than the store holds.

    python3 -m pipeline.models --db data/fans.db
"""
import argparse
from pathlib import Path

from .store import connect

MODELS = Path(__file__).resolve().parent.parent / "models"


def build(db):
    """Create every view, in name order, and return their names."""
    names = []
    for sql in sorted(MODELS.glob("*.sql")):
        db.executescript(sql.read_text())
        names.append(sql.stem)
    return names


def main():
    parser = argparse.ArgumentParser(description="Build and print the reporting views.")
    parser.add_argument("--db", default="data/fans.db")
    args = parser.parse_args()
    db = connect(args.db)
    for name in build(db):
        cursor = db.execute(f"SELECT * FROM {name}")
        print(name)
        print("  " + " | ".join(c[0] for c in cursor.description))
        for row in cursor:
            print("  " + " | ".join(str(v) for v in row))


if __name__ == "__main__":
    main()
