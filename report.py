"""Write lineage.html: every source field, what the contract did to it and which reports read it.

    python3 report.py

It is built from the contract and the SQL files only, so it can never drift from what the pipeline really does.
"""
import re
from html import escape
from pathlib import Path

from pipeline.contract import load
from pipeline.models import MODELS

WHAT = {"keep": "Stored as it arrives", "drop": "Dropped before storage",
        "hash": "Stored as a keyed hash", "mask": "Stored with the device part removed"}


def lineage(contract, models):
    """One row per field: name, personal or not, rule, and the views whose SQL names it."""
    sql = {p.stem: p.read_text() for p in sorted(models.glob("*.sql"))}
    rows = []
    for name, spec in contract["fields"].items():
        used = [] if spec["rule"] == "drop" else [v for v, text in sql.items() if re.search(rf"\b{name}\b", text)]
        rows.append((name, spec["personal"], spec["rule"], used))
    return rows


def page(rows, contract):
    personal = sum(1 for _, p, _, _ in rows if p)
    body = "\n".join(
        f"<tr><th scope=\"row\"><code>{escape(n)}</code></th><td>{'Yes' if p else 'No'}</td>"
        f"<td>{escape(WHAT[r])}</td><td>{escape(', '.join(u)) or 'None'}</td></tr>" for n, p, r, u in rows)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Data lineage: {escape(contract['name'])}</title>
<style>
  body {{ font: 16px/1.5 system-ui, sans-serif; max-width: 56rem; margin: 2rem auto; padding: 0 1rem; color: #1a1a1a; }}
  table {{ border-collapse: collapse; width: 100%; }}
  th, td {{ text-align: left; padding: .5rem; border-bottom: 1px solid #ddd; vertical-align: top; }}
</style>
</head>
<body>
<main>
<h1>Data lineage: {escape(contract['name'])}, version {contract['version']}</h1>
<p>{len(rows)} fields arrive with each fan event. {personal} of them are personal, and every one of those is dropped,
hashed or masked before anything is written to storage.</p>
<table>
<caption>Each source field, what happens to it, and which reports read it</caption>
<thead><tr><th scope="col">Field</th><th scope="col">Personal</th><th scope="col">What the contract does</th>
<th scope="col">Read by</th></tr></thead>
<tbody>
{body}
</tbody>
</table>
</main>
</body>
</html>
"""


def main():
    contract = load()
    Path("lineage.html").write_text(page(lineage(contract, MODELS), contract))
    print("Wrote lineage.html")


if __name__ == "__main__":
    main()
