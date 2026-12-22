"""OralCare 360 event collector API.
Websites and apps POST one JSON event to /events. Every request gets a clear outcome:
  202 accepted     -> stored in raw_events
  200 duplicate    -> event_id already stored, nothing changed (safe to retry)
  422 quarantined  -> stored in quarantine_events with readable reasons
"""
import json
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse
from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool
from validator import validate_event

DB_URL = os.getenv("DATABASE_URL", "postgresql://oralcare:oralcare_dev@localhost:5433/oralcare")

pool: ConnectionPool | None = None      # FIX 2: ready-made DB connections, reused across requests


@asynccontextmanager
async def lifespan(app):
    global pool
    pool = ConnectionPool(DB_URL, min_size=2, max_size=10, open=True)   # connect once, at server start
    pool.wait()
    yield
    pool.close()                                                       # disconnect cleanly at shutdown


app = FastAPI(title="OralCare 360 Event Collector", version="0.2.0", lifespan=lifespan)


def quarantine(cur, event_id, payload, errors):
    cur.execute("""INSERT INTO quarantine_events (event_id, payload, errors) VALUES (%s, %s, %s)
                   ON CONFLICT (payload_hash) DO NOTHING""", (event_id, Jsonb(payload), errors))


@app.get("/health")
def health():
    """Is the API up, and can it reach the database?"""
    with pool.connection(timeout=3) as conn:
        conn.execute("SELECT 1")
    return {"status": "ok", "database": "reachable"}


EXAMPLE = {"event_id": "evt_web001", "event_name": "guide_downloaded", "anonymous_id": "anon_99",
           "event_timestamp": "2026-12-21T09:00:00Z", "market": "IE", "source": "web",
           "properties": {"guide_id": "G002", "guide_topic": "kids"}}


@app.post("/events", openapi_extra={"requestBody": {"required": True, "content": {
    "application/json": {"schema": {"type": "object"}, "example": EXAMPLE}}}})
async def collect_event(request: Request):
    raw = await request.body()                     # reading the body is truly async
    return await run_in_threadpool(process_event, raw)   # FIX 1: blocking DB work runs OFF the event loop


def process_event(raw: bytes) -> JSONResponse:
    with pool.connection() as conn, conn.cursor() as cur:
        # 1) Malformed JSON: still keep it, never drop it silently
        try:
            event = json.loads(raw)
        except json.JSONDecodeError:
            text = raw.decode("utf-8", errors="replace")
            quarantine(cur, None, {"raw_body": text}, ["body is not valid JSON"])
            return JSONResponse(status_code=422, content={"status": "quarantined",
                                                          "errors": ["body is not valid JSON"]})
        if not isinstance(event, dict):
            quarantine(cur, None, {"raw_body": event}, ["body must be a JSON object"])
            return JSONResponse(status_code=422, content={"status": "quarantined",
                                                          "errors": ["body must be a JSON object"]})

        # 2) Schema validation (envelope + properties)
        problems = validate_event(event)
        if problems:
            quarantine(cur, event.get("event_id"), event, problems)
            return JSONResponse(status_code=422, content={"status": "quarantined",
                                                          "event_id": event.get("event_id"), "errors": problems})

        # 3) Store; the database decides if it's a duplicate
        cur.execute("""
            INSERT INTO raw_events (event_id, event_name, anonymous_id, user_id, event_timestamp, market, source, payload)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (event_id) DO NOTHING""",
            (event["event_id"], event["event_name"], event.get("anonymous_id"), event.get("user_id"),
             event["event_timestamp"], event["market"], event["source"], Jsonb(event)))
        if cur.rowcount == 0:
            return JSONResponse(status_code=200, content={"status": "duplicate", "event_id": event["event_id"]})
    return JSONResponse(status_code=202, content={"status": "accepted", "event_id": event["event_id"]})


@app.get("/stats")
def stats():
    """Live counts: where every event went."""
    with pool.connection() as conn:
        accepted = conn.execute("SELECT count(*) FROM raw_events").fetchone()[0]
        quarantined = conn.execute("SELECT count(*) FROM quarantine_events").fetchone()[0]
        by_name = conn.execute("SELECT event_name, count(*) FROM raw_events GROUP BY 1 ORDER BY 2 DESC").fetchall()
    return {"accepted": accepted, "quarantined": quarantined, "accepted_by_event": dict(by_name)}
