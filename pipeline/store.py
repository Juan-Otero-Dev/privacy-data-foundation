"""The SQLite store. Its columns come from the contract, so a dropped field has no column to land in."""
import sqlite3

SQL_TYPES = {"str": "TEXT", "int": "INTEGER"}


def connect(path):
    return sqlite3.connect(path)


def create(db, contract):
    """Make the events table from the contract's kept fields, plus a table for why lines were refused."""
    columns = [f"{name} {SQL_TYPES[spec['type']]}{' NOT NULL' if not spec.get('nullable') else ''}"
               for name, spec in contract["fields"].items() if spec["rule"] != "drop"]
    columns[0] += " PRIMARY KEY"  # event_id comes first in the contract
    db.execute(f"CREATE TABLE IF NOT EXISTS events ({', '.join(columns)})")
    # a refused line is recorded by where it was and why; the reason can quote the value or
    # field name that broke the rule
    db.execute("CREATE TABLE IF NOT EXISTS refused (source TEXT, line INTEGER, reason TEXT)")


def insert(db, record):
    names = ", ".join(record)
    marks = ", ".join("?" for _ in record)
    # shortcut: a repeated event_id is skipped, so loading the same day twice changes nothing
    db.execute(f"INSERT OR IGNORE INTO events ({names}) VALUES ({marks})", list(record.values()))
