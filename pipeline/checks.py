"""Quality checks on what was stored. The last one is the promise the whole project makes."""
import re
from dataclasses import dataclass

EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[a-z]{2,}", re.I)


@dataclass(frozen=True)
class Check:
    name: str
    passed: bool
    detail: str


def run_all(db, contract):
    kept = [n for n, s in contract["fields"].items() if s["rule"] != "drop"]
    rows = db.execute("SELECT COUNT(*) FROM events").fetchone()[0]
    checks = [Check("rows stored", rows > 0, f"{rows} rows")]
    required = [n for n in kept if not contract["fields"][n].get("nullable")]
    empty = sum(db.execute(f"SELECT COUNT(*) FROM events WHERE {n} IS NULL OR {n} = ''").fetchone()[0] for n in required)
    checks.append(Check("required fields filled", empty == 0, f"{empty} empty values"))
    columns = [r[1] for r in db.execute("PRAGMA table_info(events)")]
    extra = sorted(set(columns) - set(kept))
    checks.append(Check("columns match the contract", not extra, f"extra columns: {extra or 'none'}"))
    text = [n for n in kept if contract["fields"][n]["type"] == "str"]
    leaks = sum(1 for row in db.execute(f"SELECT {', '.join(text)} FROM events") for v in row if v and EMAIL.search(v))
    checks.append(Check("no raw email in storage", leaks == 0, f"{leaks} values look like an email"))
    return checks
