"""API tests: each test sends real HTTP requests to the collector and checks the database afterwards."""
from conftest import count, good_event


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["database"] == "reachable"


def test_valid_event_is_accepted_and_stored(client):
    r = client.post("/events", json=good_event())
    assert r.status_code == 202
    assert r.json()["status"] == "accepted"
    assert count("raw_events") == 1


def test_retry_is_idempotent(client):
    client.post("/events", json=good_event())
    r = client.post("/events", json=good_event())          # the app retries the same event
    assert r.status_code == 200
    assert r.json()["status"] == "duplicate"
    assert count("raw_events") == 1                         # still one row, not two


def test_invalid_event_is_quarantined_not_dropped(client):
    r = client.post("/events", json=good_event(market="FR"))
    assert r.status_code == 422
    assert "market" in r.json()["errors"][0]
    assert count("raw_events") == 0
    assert count("quarantine_events") == 1


def test_malformed_json_is_kept_once_even_if_resent(client):
    broken = b'{"event_id": "evt_x", oops'
    for _ in range(3):
        r = client.post("/events", content=broken, headers={"Content-Type": "application/json"})
        assert r.status_code == 422
    assert count("quarantine_events") == 1


def test_non_object_body_is_quarantined(client):
    r = client.post("/events", json=["not", "an", "object"])
    assert r.status_code == 422
    assert count("quarantine_events") == 1


def test_consent_withdrawal_is_accepted(client):
    event = good_event(event_id="evt_test002", event_name="consent_updated", user_id="CUST001",
                       properties={"purpose": "email", "status": "withdrawn", "channel_source": "app"})
    assert client.post("/events", json=event).status_code == 202


def test_stats_reconcile_with_what_was_sent(client):
    client.post("/events", json=good_event(event_id="evt_a1"))
    client.post("/events", json=good_event(event_id="evt_a1"))   # duplicate
    client.post("/events", json=good_event(event_id="evt_a2"))
    client.post("/events", json=good_event(event_id="evt_a3", market="FR"))
    stats = client.get("/stats").json()
    assert stats["accepted"] == 2
    assert stats["quarantined"] == 1
