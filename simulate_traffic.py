"""M4: fires 10,000 realistic events (with faults) at the LIVE API and measures what happened.

Traffic mix (like a real website + app):
  ~88% valid new events      -> should be accepted (202)
  ~ 6% retries of a sent event -> should be duplicate (200)
  ~ 4% schema-invalid events  -> should be quarantined (422)
  ~ 2% malformed JSON         -> should be quarantined (422)
Writes a report to reports/load_test_<run>.md
"""
import json
import random
import statistics
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
import httpx
import psycopg

API = "http://127.0.0.1:8000"
DB_URL = "postgresql://oralcare:oralcare_dev@localhost:5433/oralcare"
TOTAL = 10_000
WORKERS = 8                       # 8 senders at once, like many visitors at the same time
random.seed(42)
RUN = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
START = datetime(2026, 12, 1, tzinfo=timezone.utc)
CATEGORIES = ["sensitivity_toothpaste", "whitening_toothpaste", "kids_oral_care",
              "electric_toothbrush", "mouthwash", "gum_care"]
TOPICS = ["sensitivity", "whitening", "kids", "gum_health"]


def valid_event(n: int) -> dict:
    market = random.choices(["IE", "UK", "DE"], weights=[3, 4, 3])[0]
    kind = random.choices(["product_viewed", "guide_downloaded", "order_completed", "consent_updated"],
                          weights=[60, 25, 10, 5])[0]
    if kind == "product_viewed":
        props = {"product_id": f"P000{random.randint(1, 6)}", "product_category": random.choice(CATEGORIES)}
    elif kind == "guide_downloaded":
        props = {"guide_id": f"G00{random.randint(1, 4)}", "guide_topic": random.choice(TOPICS)}
    elif kind == "order_completed":
        qty, price = random.randint(1, 3), random.choice([3.5, 4.99, 6.0, 59.0])
        props = {"order_id": f"ORD{RUN}{n}", "order_value": round(qty * price, 2),
                 "currency": "GBP" if market == "UK" else "EUR",
                 "items": [{"product_id": f"P000{random.randint(1, 6)}", "quantity": qty, "unit_price": price}]}
    else:
        props = {"purpose": "email", "status": random.choice(["granted", "withdrawn"]),
                 "channel_source": random.choice(["web", "app", "crm"])}
    ts = START + timedelta(seconds=random.randint(0, 20 * 86400))
    return {"event_id": f"evt_r{RUN}n{n:05d}", "event_name": kind, "anonymous_id": f"anon_{random.randint(1, 2000)}",
            "event_timestamp": ts.strftime("%Y-%m-%dT%H:%M:%SZ"), "market": market,
            "source": random.choice(["web", "app"]), "properties": props}


def break_event(e: dict) -> dict:
    e = json.loads(json.dumps(e))
    fault = random.choice(["no_event_id", "bad_timestamp", "bad_market", "bad_category", "no_identity"])
    if fault == "no_event_id":
        del e["event_id"]
    elif fault == "bad_timestamp":
        e["event_timestamp"] = "01/12/2026 10:00"
    elif fault == "bad_market":
        e["market"] = "FR"
    elif fault == "bad_category":
        e["event_name"], e["properties"] = "product_viewed", {"product_id": "P0001", "product_category": "shampoo"}
    else:
        del e["anonymous_id"]
    e["_fault"] = f"{fault}-{RUN}"          # unknown field -> also invalid; makes every broken payload unique
    return e


def build_traffic():
    traffic, sent_valid = [], []
    for n in range(TOTAL):
        r = random.random()
        if r < 0.06 and sent_valid:                       # retry of something already sent
            traffic.append(("duplicate", random.choice(sent_valid)))
        elif r < 0.10:
            traffic.append(("quarantined", json.dumps(break_event(valid_event(n))).encode()))
        elif r < 0.12:
            traffic.append(("quarantined", f'{{"event_id": "evt_bad{RUN}n{n}", "oops'.encode()))
        else:
            body = json.dumps(valid_event(n)).encode()
            sent_valid.append(body)
            traffic.append(("accepted", body))
    return traffic


def db_counts():
    with psycopg.connect(DB_URL) as conn:
        return (conn.execute("SELECT count(*) FROM raw_events").fetchone()[0],
                conn.execute("SELECT count(*) FROM quarantine_events").fetchone()[0])


def main():
    traffic = build_traffic()
    expected = Counter(kind for kind, _ in traffic)
    raw_before, q_before = db_counts()
    client = httpx.Client(base_url=API, headers={"Content-Type": "application/json"}, timeout=10)

    def send(item):
        _, body = item
        t0 = time.perf_counter()
        try:
            r = client.post("/events", content=body)
            return r.json().get("status", f"http_{r.status_code}"), (time.perf_counter() - t0) * 1000
        except Exception as exc:                              # network error = a LOST event; must be reported
            return f"error:{type(exc).__name__}", (time.perf_counter() - t0) * 1000

    print(f"Sending {TOTAL:,} events with {WORKERS} parallel senders...")
    t_start = time.perf_counter()
    # originals first, then retries, so every duplicate's original has already arrived
    ordered = [t for t in traffic if t[0] != "duplicate"] + [t for t in traffic if t[0] == "duplicate"]
    with ThreadPoolExecutor(WORKERS) as pool:
        results = list(pool.map(send, ordered))
    seconds = time.perf_counter() - t_start

    actual = Counter(status for status, _ in results)
    lat = sorted(ms for _, ms in results)
    p = lambda q: lat[min(len(lat) - 1, int(q * len(lat)))]
    raw_after, q_after = db_counts()
    db_raw, db_q = raw_after - raw_before, q_after - q_before
    errors = sum(v for k, v in actual.items() if k.startswith("error"))
    reconciled = (TOTAL == actual["accepted"] + actual["duplicate"] + actual["quarantined"]
                  and db_raw == actual["accepted"] and db_q == actual["quarantined"] and errors == 0)

    lines = [
        f"# Load test {RUN}", "",
        f"- Events sent: **{TOTAL:,}** in {seconds:.1f}s (**{TOTAL / seconds:,.0f} events/sec**, {WORKERS} parallel senders)",
        f"- Latency: p50 **{p(0.50):.1f} ms**, p95 **{p(0.95):.1f} ms**, p99 **{p(0.99):.1f} ms**", "",
        "| Outcome | Expected | API said | Database delta |", "|---|---|---|---|",
        f"| accepted | {expected['accepted']:,} | {actual['accepted']:,} | raw_events +{db_raw:,} |",
        f"| duplicate | {expected['duplicate']:,} | {actual['duplicate']:,} | (no new rows) |",
        f"| quarantined | {expected['quarantined']:,} | {actual['quarantined']:,} | quarantine_events +{db_q:,} |",
        f"| network errors | 0 | {errors:,} | - |", "",
        f"- Acceptance rate: **{actual['accepted'] / TOTAL:.1%}** | duplicates prevented: **{actual['duplicate']:,}**"
        f" | quarantined with reason: **{actual['quarantined']:,}**",
        f"- Reconciliation: **{'PASS - every event accounted for' if reconciled else 'FAIL - investigate'}**",
    ]
    Path("reports").mkdir(exist_ok=True)
    Path(f"reports/load_test_{RUN}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
