# Interview notes: privacy data foundation

These are the choices I made and why, so I can defend every one of them in a conversation.

## Why protect at the door

Masking data after it lands means the raw copy existed, even for a moment, in a table, a log, or a backup. Applying
the contract before the first write means no plain email from the email field reaches the database. The files that
feed it still hold them. If they ask what happens when an analyst needs the email later, the answer is that they ask
the system that owns customer contact, not the analytics store.

## Why a keyed hash and not a plain one

A plain SHA-256 of an email can be reversed by hashing a list of known emails and matching them. A keyed hash (HMAC)
needs the key too. Someone who steals only the database cannot run that list, as long as the key is kept somewhere else
and stays secret. Someone who has both can, so the stored value is still personal data. Lowercasing and trimming
before hashing means Jo@Example.com and jo@example.com still count as one fan.

## Why refuse a field nobody classified

New columns are how personal data sneaks into a warehouse: someone adds a phone number upstream and it flows straight
through. Refusing any unknown field forces a decision in the contract first.

## Why refused lines keep no content

A line that breaks the contract may be broken precisely because it carries personal data. The log keeps where it was
and which rule broke, never the value and never an unknown field's name. A test puts a made-up email in seven wrong
places, runs both loads, and searches the whole database file for it.

## Why the stream saves its place with the rows

The rows and the new file position are committed together, so a crash can neither skip a line nor load one twice.

That has a price: a line that crashed the load would crash it again at every restart. So a line the program cannot read
is refused like any other bad line, and tests feed it nine kinds of unreadable line to check that the next one loads.

## Why the lineage page is generated

A hand-written data map is wrong the week after someone changes the pipeline. Building it from the contract and the
SQL files means it changes when they change.

## The honest limits

- File polling stands in for a real queue.
- SQLite stands in for a warehouse; the contract and checks would carry over to DuckDB or BigQuery.
- `event_id`, `event_time`, and `country` take any text, so an email typed there is stored. The daily load's last
  check catches it after the load, not before, and the streaming load runs no checks.
- Masking an IP to its network still leaves a rough location, which is a trade-off a real team would review.
