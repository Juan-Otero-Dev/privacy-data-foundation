"""The data contract: one file says what every field is, whether it is personal and how it is protected.
Every load calls protect() on every record before the first write, so no plain email from the email
field is stored. That protects people only while the key is kept somewhere else and stays secret."""
import hashlib
import hmac
import ipaddress
import json
import os
from pathlib import Path

CONTRACT = Path(__file__).resolve().parent.parent / "contracts" / "events.json"
TYPES = {"str": str, "int": int}
# shortcut: the demo salt is public on purpose so anyone can run this; a real deployment sets PRIVACY_SALT
DEMO_SALT = "demo-salt-not-a-secret"


class ContractError(ValueError):
    """A record that breaks the contract. It is refused whole, never stored in part. The message is stored, so it names
    the rule that broke and never the value or an unknown field's name."""


def load(path=CONTRACT):
    return json.loads(Path(path).read_text())


def salt():
    return os.environ.get("PRIVACY_SALT", DEMO_SALT)


def hashed(value, key):
    """A keyed hash, so the same fan matches across tables and the email itself is not stored. Whoever holds the key
    can still test a guess, so the key has to stay secret and away from the database.
    Case and spaces are ignored, because Jo@Example.com and jo@example.com are the same person."""
    return hmac.new(key.encode(), value.strip().lower().encode(), hashlib.sha256).hexdigest()


def masked(ip):
    """Keep the network and drop the device: 203.0.113.57 becomes 203.0.113.0."""
    return str(ipaddress.IPv4Network(f"{ip}/24", strict=False).network_address)


def read(line):
    """Turn one line of bytes into a record, or refuse it, so a bad line does not stop the lines after it."""
    try:
        record = json.loads(line.decode())
    except (ValueError, RecursionError) as error:
        raise ContractError("the line is not readable JSON") from error
    if type(record) is not dict:
        raise ContractError("the line is not a record")
    return record


def storable(value):
    """SQLite holds 64-bit whole numbers and valid text. JSON allows more than that."""
    if type(value) is int:
        return -2**63 <= value < 2**63
    return not any("\ud800" <= c <= "\udfff" for c in value)


def protect(record, contract, key):
    """Return the record as it may be stored, or refuse it. A field the contract does not name is refused too,
    because a new column nobody classified is exactly how personal data slips into a warehouse."""
    fields = contract["fields"]
    unknown = set(record) - set(fields)
    if unknown:
        raise ContractError(f"fields not in the contract: {len(unknown)}")
    stored = {}
    for name, spec in fields.items():
        value = record.get(name)
        if value is None:
            if not spec.get("nullable"):
                raise ContractError(f"{name} is required")
        elif type(value) is not TYPES[spec["type"]]:
            raise ContractError(f"{name} should be {spec['type']}, got {type(value).__name__}")
        elif not storable(value):
            raise ContractError(f"{name} cannot be stored")
        elif value not in spec.get("allowed", [value]):
            raise ContractError(f"{name} is not an allowed value")
        rule = spec["rule"]
        if rule == "drop":
            continue
        if value is not None and rule == "hash":
            value = hashed(value, key)
        elif value is not None and rule == "mask":
            try:
                value = masked(value)
            except ValueError as error:
                raise ContractError(f"{name} is not an IPv4 address") from error
        stored[name] = value
    return stored
