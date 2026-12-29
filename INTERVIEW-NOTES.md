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

## What a refused line leaves behind

A line that breaks the contract may be broken precisely because it carries personal data. The log keeps where it was
and why it failed, not the whole line. The reason can still quote the value or the field name that broke the rule, so
the refused table needs the same care as the source files.

## Why the stream saves its place with the rows

The rows and the new file position are committed together, so a crash can neither skip a line nor load one twice.

## Why the lineage page is generated

A hand-written data map is wrong the week after someone changes the pipeline. Building it from the contract and the
SQL files means it changes when they change.

## The honest limits

- File polling stands in for a real queue.
- SQLite stands in for a warehouse; the contract and checks would carry over to DuckDB or BigQuery.
- Masking an IP to its network still leaves a rough location, which is a trade-off a real team would review.
