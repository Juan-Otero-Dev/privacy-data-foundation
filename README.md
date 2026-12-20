# Privacy data foundation

A data pipeline that still counts fans, sign-ups and sales, while the database never learns who anyone is.

Every company that counts its customers keeps a database full of their emails, and every one of those databases is a
leak waiting for a bad day. This project shows a different way to build it. Personal data is decided at the door, by
one contract file, before a single byte is written, so the reports still count fans, sign-ups, and sales while the
database never learns who anyone is.

![The lineage page: 8 fields arrive, and the 3 personal ones are dropped, hashed or masked before storage](docs/lineage.png)

## See it in one minute

You need Python 3.10 or newer and nothing else.

```sh
python3 generate.py 2026-12-01
python3 -m pipeline.batch data/raw/events-2026-12-01.jsonl
python3 -m pipeline.models
python3 report.py && open lineage.html
```

The batch load stores 500 invented fan events and runs four checks, and the last one is the promise this whole
project makes: no raw email in storage. The reports show daily active fans and sign-up conversion, and the lineage page
lists every field, what the contract did to it, and which report reads it.

## How it works

| Piece | What it does |
|---|---|
| `contracts/events.json` | Names every field, says whether it is personal, and picks its rule: keep, drop, mask, or keyed hash |
| `pipeline/contract.py` | Applies the contract to a record and refuses any record that breaks it, including a field nobody classified |
| `pipeline/batch.py` | Loads a day's file; refused lines are logged by position and reason, never by content |
| `pipeline/stream.py` | Follows a growing file, saves its place with each pass, and never loads a line twice |
| `pipeline/checks.py` | Row count, required fields, columns that match the contract, and no raw email |
| `models/*.sql` | Two reporting views built only on protected columns |
| `report.py` | Writes the lineage page from the contract and the SQL, so it cannot drift from the truth |

Both loads call the same `protect()` function, so batch and streaming can never disagree about what is private.

## Tests

```sh
python3 -m unittest discover tests
```

## What it is not

The streaming load polls a file. A production system would read from a queue such as Kafka, and the contract step
would carry over unchanged. The demo salt for the keyed hash is public on purpose so anyone can run this; a real
deployment sets `PRIVACY_SALT` and keeps it out of the code. Every fan here is invented, with example.com emails and
addresses from the blocks reserved for documentation.

## What I would add next

I bet the next question from any data team is how a contract changes without breaking old data, so versioned
contracts with a migration check come first. The idea underneath stays the same: decide what is private once, at the
door, and let every report downstream inherit that decision.
