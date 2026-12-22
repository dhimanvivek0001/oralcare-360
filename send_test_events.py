"""Sends 4 test events to the running API and prints what happened to each."""
import httpx

API = "http://127.0.0.1:8000/events"
good = {"event_id": "evt_web001", "event_name": "guide_downloaded", "anonymous_id": "anon_99",
        "event_timestamp": "2026-12-21T09:00:00Z", "market": "IE", "source": "web",
        "properties": {"guide_id": "G002", "guide_topic": "kids"}}

tests = [
    ("new event",        {"json": good}),
    ("same event again", {"json": good}),
    ("FR market",        {"json": {**good, "event_id": "evt_web002", "market": "FR"}}),
    ("broken JSON",      {"content": b'{"event_id": "evt_x", oops', "headers": {"Content-Type": "application/json"}}),
]
for name, kwargs in tests:
    r = httpx.post(API, **kwargs)
    print(f"{name:<17} HTTP {r.status_code}  {r.json()}")
print("stats:", httpx.get("http://127.0.0.1:8000/stats").json())
