"""Creates data/sample_events.jsonl: 50 events with realistic problems mixed in.
40 good events + 6 re-sends of the same event (duplicates) + 4 broken events."""
import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

random.seed(7)
START = datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc)
CATEGORIES = ["sensitivity_toothpaste", "whitening_toothpaste", "kids_oral_care",
              "electric_toothbrush", "mouthwash", "gum_care"]


def ts(minutes):
    return (START + timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%SZ")


good = []
for i in range(1, 41):
    market = random.choice(["IE", "UK", "DE"])
    kind = random.choices(["product_viewed", "guide_downloaded", "order_completed"], weights=[6, 3, 1])[0]
    if kind == "product_viewed":
        props = {"product_id": f"P000{random.randint(1, 6)}", "product_category": random.choice(CATEGORIES)}
    elif kind == "guide_downloaded":
        props = {"guide_id": f"G00{random.randint(1, 4)}",
                 "guide_topic": random.choice(["sensitivity", "whitening", "kids", "gum_health"])}
    else:
        price = random.choice([3.5, 4.99, 6.0, 59.0])
        props = {"order_id": f"ORD{1000 + i}", "order_value": price, "currency": "GBP" if market == "UK" else "EUR",
                 "items": [{"product_id": "P0001", "quantity": 1, "unit_price": price}]}
    good.append({"event_id": f"evt_{i:05d}", "event_name": kind, "anonymous_id": f"anon_{random.randint(1, 15)}",
                 "event_timestamp": ts(i * 7), "market": market, "source": random.choice(["web", "app"]),
                 "properties": props})

duplicates = [dict(e) for e in random.sample(good, 6)]       # the app retried: same event_id sent again

broken = [
    {"event_name": "product_viewed", "anonymous_id": "anon_3", "event_timestamp": ts(5), "market": "IE",
     "source": "web", "properties": {"product_id": "P0001", "product_category": "mouthwash"}},          # no event_id
    {"event_id": "evt_90001", "event_name": "product_viewed", "anonymous_id": "anon_4",
     "event_timestamp": "01/12/2026 10:00", "market": "UK", "source": "web",
     "properties": {"product_id": "P0002", "product_category": "mouthwash"}},                           # bad date
    {"event_id": "evt_90002", "event_name": "product_viewed", "anonymous_id": "anon_5",
     "event_timestamp": ts(9), "market": "FR", "source": "web",
     "properties": {"product_id": "P0003", "product_category": "mouthwash"}},                           # FR market
    {"event_id": "evt_90003", "event_name": "order_completed", "anonymous_id": "anon_6",
     "event_timestamp": ts(11), "market": "DE", "source": "app",
     "properties": {"order_id": "ORD9", "order_value": 5, "currency": "USD",
                    "items": [{"product_id": "P0001", "quantity": 0, "unit_price": 5}]}},               # USD + qty 0
]

events = good + duplicates + broken
random.shuffle(events)
Path("data").mkdir(exist_ok=True)
with open("data/sample_events.jsonl", "w", encoding="utf-8") as f:
    for e in events:
        f.write(json.dumps(e) + "\n")
print(f"wrote {len(events)} events: {len(good)} good, {len(duplicates)} duplicates, {len(broken)} broken")
