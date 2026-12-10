"""Write a day of invented fan events, seeded so the same day always gives the same file.

    python3 generate.py 2026-12-01 --events 500

Names are made up, emails use example.com and addresses come from the blocks set aside for documentation
(RFC 5737), so no real person or device appears anywhere.
"""
import argparse
import json
import random
from datetime import datetime, timedelta
from pathlib import Path

FIRST = ["Ana", "Ben", "Cam", "Dee", "Eli", "Fay", "Gus", "Hana", "Ivo", "Jun", "Kai", "Lena"]
LAST = ["Reyes", "Okafor", "Lind", "Moreau", "Tanaka", "Silva", "Novak", "Haddad"]
NETWORKS = ["192.0.2", "198.51.100", "203.0.113"]
COUNTRIES = ["US", "MX", "CA", "BR", "GB"]


def events(day, count, seed):
    rng = random.Random(f"{day}:{seed}")
    fans = [(f"{f} {l}", f"{f.lower()}.{l.lower()}{n}@example.com") for n, (f, l) in
            enumerate((rng.choice(FIRST), rng.choice(LAST)) for _ in range(count // 5 + 1))]
    start = datetime.fromisoformat(day)
    for n in range(count):
        name, email = rng.choice(fans)
        kind = rng.choices(["view", "signup", "purchase"], weights=[80, 15, 5])[0]
        yield {
            "event_id": f"{day}-{n:05d}",
            "event_time": (start + timedelta(seconds=rng.randrange(86_400))).isoformat(),
            "event_type": kind,
            "fan_email": email.upper() if rng.random() < 0.1 else email,  # some apps send it shouting
            "fan_name": name,
            "ip_address": f"{rng.choice(NETWORKS)}.{rng.randrange(1, 255)}",
            "country": rng.choice(COUNTRIES),
            "amount_cents": rng.choice([499, 999, 1999]) if kind == "purchase" else None,
        }


def main():
    parser = argparse.ArgumentParser(description="Write a day of invented fan events.")
    parser.add_argument("day", help="YYYY-MM-DD")
    parser.add_argument("--events", type=int, default=500)
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args()
    out = Path("data/raw") / f"events-{args.day}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(json.dumps(e) + "\n" for e in events(args.day, args.events, args.seed)))
    print(f"Wrote {args.events} invented events to {out}")


if __name__ == "__main__":
    main()
