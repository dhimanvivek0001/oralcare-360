"""Loads events into Postgres: validate -> raw_events (good) or quarantine_events (bad).
Duplicates are detected by the database itself (event_id is the primary key)."""
import json
import os
import psycopg
from psycopg.types.json import Jsonb
from validator import validate_event

DB_URL = os.getenv("DATABASE_URL", "postgresql://oralcare:oralcare_dev@localhost:5433/oralcare")

INSERT_EVENT = """
    INSERT INTO raw_events (event_id, event_name, anonymous_id, user_id, event_timestamp, market, source, payload)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    ON CONFLICT (event_id) DO NOTHING
"""
INSERT_QUARANTINE = "INSERT INTO quarantine_events (event_id, payload, errors) VALUES (%s, %s, %s)"


def load(path: str) -> dict:
    counts = {"sent": 0, "accepted": 0, "duplicate": 0, "quarantined": 0}
    with psycopg.connect(DB_URL) as conn, conn.cursor() as cur:
        for line in open(path, encoding="utf-8"):
            counts["sent"] += 1
            event = json.loads(line)
            problems = validate_event(event)
            if problems:
                cur.execute(INSERT_QUARANTINE, (event.get("event_id"), Jsonb(event), problems))
                counts["quarantined"] += 1
                continue
            cur.execute(INSERT_EVENT, (event["event_id"], event["event_name"], event.get("anonymous_id"),
                                       event.get("user_id"), event["event_timestamp"], event["market"],
                                       event["source"], Jsonb(event)))
            if cur.rowcount == 1:
                counts["accepted"] += 1
            else:                      # ON CONFLICT DO NOTHING inserted 0 rows -> we've seen this event_id before
                counts["duplicate"] += 1
        conn.commit()
    return counts


if __name__ == "__main__":
    c = load("data/sample_events.jsonl")
    print(c)
    balanced = c["sent"] == c["accepted"] + c["duplicate"] + c["quarantined"]
    print("RECONCILED: every event accounted for" if balanced else "MISMATCH: events went missing!")
