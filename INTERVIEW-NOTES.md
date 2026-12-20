# Interview notes: privacy data foundation

These are the choices I made and why, so I can defend every one of them in a conversation.

## Why protect at the door

Masking data after it lands means the raw copy existed, even for a moment, in a table, a log, or a backup. Applying
the contract before the first write means there is nothing to leak. If they ask what happens when an analyst needs the
email later, the answer is that they ask the system that owns customer contact, not the analytics store.

## Why a keyed hash and not a plain one

A plain SHA-256 of an email can be reversed by hashing a list of known emails and matching them. A keyed hash (HMAC)
needs the secret salt, so the stored value is useless to anyone who steals only the database. Lowercasing and trimming
before hashing means Jo@Example.com and jo@example.com still count as one fan.

## Why refuse a field nobody classified

New columns are how personal data sneaks into a warehouse: someone adds a phone number upstream and it flows straight
through. Refusing any unknown field forces a decision in the contract first.

## Why refused lines keep no content

A line that breaks the contract may be broken precisely because it carries personal data. Logging where it was and
why it failed is enough to fix it at the source.

## Why the stream saves its place with the rows

The rows and the new file position are committed together, so a crash can neither skip a line nor load one twice.

## Why the lineage page is generated

A hand-written data map is wrong the week after someone changes the pipeline. Building it from the contract and the
SQL files means it changes when they change.

## The honest limits

- File polling stands in for a real queue.
- SQLite stands in for a warehouse; the contract and checks would carry over to DuckDB or BigQuery.
- Masking an IP to its network still leaves a rough location, which is a trade-off a real team would review.
