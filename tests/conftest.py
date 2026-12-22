"""Shared test setup. Tests use a SEPARATE database (oralcare_test) so they never touch your real data."""
import os
import sys
from pathlib import Path

TEST_DB = "postgresql://oralcare:oralcare_dev@localhost:5433/oralcare_test"
os.environ["DATABASE_URL"] = TEST_DB                       # must be set BEFORE api.py is imported
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # lets tests import api.py and validator.py

import psycopg
import pytest
from fastapi.testclient import TestClient
import api


@pytest.fixture
def client():
    """A fake browser that calls the API without starting a server."""
    with TestClient(api.app) as c:     # 'with' runs app startup, which opens the DB pool
        yield c


@pytest.fixture(autouse=True)
def clean_tables():
    """Empty the event tables before EVERY test, so tests can't affect each other."""
    with psycopg.connect(TEST_DB) as conn:
        conn.execute("TRUNCATE raw_events, quarantine_events, load_runs RESTART IDENTITY")
    yield


def count(table: str) -> int:
    with psycopg.connect(TEST_DB) as conn:
        return conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0]


def good_event(**changes) -> dict:
    """A valid event; pass keyword arguments to change any field."""
    event = {"event_id": "evt_test001", "event_name": "guide_downloaded", "anonymous_id": "anon_1",
             "event_timestamp": "2026-12-22T10:00:00Z", "market": "IE", "source": "web",
             "properties": {"guide_id": "G001", "guide_topic": "sensitivity"}}
    event.update(changes)
    return event
