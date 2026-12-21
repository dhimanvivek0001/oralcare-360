"""Loads events into Postgres: validate -> raw_events (good) or quarantine_events (bad).
Re-running is safe: duplicates are skipped in BOTH tables, and every run is logged in load_runs."""
import json
import os
from datetime import datetime, timezone
import psycopg
from psycopg.types.json import Jsonb
from validator import validate_event

DB_URL = os.getenv("DATABASE_URL", "postgresql://oralcare:oralcare_dev@localhost:5433/oralcare")
SOURCE = "data/sample_events.jsonl"

INSERT_EVENT = """
    INSERT INTO raw_events (event_id, event_name, anonymous_id, user_id, event_timestamp, market, source, payload)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    ON CONFLICT (event_id) DO NOTHING
"""
INSERT_QUARANTINE = """
    INSERT INTO quarantine_events (event_id, payload, errors) VALUES (%s, %s, %s)
    ON CONFLICT (payload_hash) DO NOTHING
"""
INSERT_RUN = """
    INSERT INTO load_runs (source_file, sent, accepted, duplicate, quarantined, started_at)
    VALUES (%s, %s, %s, %s, %s, %s)
    RETURNING run_id, reconciled
"""


def load(path: str) -> dict:
    started = datetime.now(timezone.utc)
    counts = {"sent": 0, "accepted": 0, "duplicate": 0, "quarantined": 0}
    with psycopg.connect(DB_URL) as conn, conn.cursor() as cur:
        for line in open(path, encoding="utf-8"):
            counts["sent"] += 1
            event = json.loads(line)
            problems = validate_event(event)
            if problems:
                cur.execute(INSERT_QUARANTINE, (event.get("event_id"), Jsonb(event), problems))
                counts["quarantined"] += 1          # rejected in this run (stored once, however often it's sent)
                continue
            cur.execute(INSERT_EVENT, (event["event_id"], event["event_name"], event.get("anonymous_id"),
                                       event.get("user_id"), event["event_timestamp"], event["market"],
                                       event["source"], Jsonb(event)))
            if cur.rowcount == 1:
                counts["accepted"] += 1
            else:                                   # 0 rows inserted -> we've seen this event_id before
                counts["duplicate"] += 1
        cur.execute(INSERT_RUN, (path, counts["sent"], counts["accepted"], counts["duplicate"],
                                 counts["quarantined"], started))
        run_id, reconciled = cur.fetchone()
        conn.commit()
    counts["run_id"], counts["reconciled"] = run_id, reconciled
    return counts


if __name__ == "__main__":
    c = load(SOURCE)
    print(c)
    print("RECONCILED: every event accounted for" if c["reconciled"] else "MISMATCH: events went missing!")
