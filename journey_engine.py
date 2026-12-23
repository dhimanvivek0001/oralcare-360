"""M6 journey engine: decides who gets which email today, then sends it safely.

Decision rules, applied to every audience member, in this order:
  1. no consent                         -> suppressed (reason from email_eligibility)
  2. contacted in the last N days       -> suppressed: frequency cap
  3. in several audiences               -> only the highest-priority journey; others suppressed
  4. deterministic 10% of the rest      -> holdout (gets nothing; lets us measure impact later)
  5. everyone else                      -> enrolled, then sent via the email provider with retries
Re-running for the same date is safe: decisions are unique per customer + journey + day,
and sends use an idempotency key, so nobody is ever emailed twice.
Usage:  python journey_engine.py 2026-12-22
"""
import hashlib
import json
import os
import sys
import time
from collections import Counter
from datetime import date, timedelta
import httpx
import psycopg

DB_URL = os.getenv("DATABASE_URL", "postgresql://oralcare:oralcare_dev@localhost:5433/oralcare")
ESP = os.getenv("ESP_URL", "http://127.0.0.1:8001")
CFG = json.load(open("config/journeys.json"))
PRIORITY = {j["audience"]: j for j in CFG["journeys"]}


def in_holdout(customer_id: str, journey: str) -> bool:
    """Same customer + journey always lands in the same group (a hash, not random)."""
    h = int(hashlib.sha256(f"{customer_id}:{journey}".encode()).hexdigest(), 16)
    return h % 100 < CFG["holdout_percent"]


def decide(cur, run_date: date):
    cur.execute("""SELECT customer_id, audience_name, personalisation, email, language, eligible, decision
                   FROM analytics.audience_members""")
    members = cur.fetchall()
    cap_from = run_date - timedelta(days=CFG["frequency_cap_days"])
    cur.execute("""SELECT DISTINCT customer_id FROM journey_enrolments
                   WHERE decision IN ('enrolled', 'holdout') AND run_date >= %s AND run_date < %s""",
                (cap_from, run_date))
    recently_contacted = {r[0] for r in cur.fetchall()}

    best = {}                                     # customer -> their highest-priority eligible audience
    for m in members:
        if m[5] and (m[0] not in best or PRIORITY[m[1]]["priority"] < PRIORITY[best[m[0]]]["priority"]):
            best[m[0]] = m[1]

    decisions = []
    for cust, audience, pers, email, lang, eligible, eligibility_decision in members:
        journey = PRIORITY[audience]["name"]
        if not eligible:
            d, why = "suppressed", eligibility_decision.replace("suppressed: ", "")
        elif cust in recently_contacted:
            d, why = "suppressed", f"frequency cap: contacted in last {CFG['frequency_cap_days']} days"
        elif best[cust] != audience:
            d, why = "suppressed", f"higher-priority journey: {PRIORITY[best[cust]]['name']}"
        elif in_holdout(cust, journey):
            d, why = "holdout", "random 10% control group"
        else:
            d, why = "enrolled", "eligible"
        decisions.append((cust, journey, d, why, run_date, pers))
    cur.executemany("""INSERT INTO journey_enrolments (customer_id, journey_name, decision, reason, run_date, personalisation)
                       VALUES (%s, %s, %s, %s, %s, %s)
                       ON CONFLICT (customer_id, journey_name, run_date) DO NOTHING""", decisions)
    cur.execute("""SELECT journey_name, decision, count(*) FROM journey_enrolments
                   WHERE run_date = %s GROUP BY 1, 2 ORDER BY 1, 2""", (run_date,))
    return cur.fetchall()                       # what is STORED for this day (re-runs add nothing)


def send_all(conn, run_date: date):
    """Send every enrolled-but-not-yet-delivered email, retrying temporary failures."""
    rows = conn.execute("""
        SELECT e.id, e.customer_id, e.journey_name, e.personalisation, c.email, c.language
        FROM journey_enrolments e JOIN analytics.customers c USING (customer_id)
        WHERE e.decision = 'enrolled' AND e.run_date = %s
          AND NOT EXISTS (SELECT 1 FROM activation_logs a
                          WHERE a.enrolment_id = e.id AND a.outcome IN ('delivered', 'failed'))""",
        (run_date,)).fetchall()
    outcomes = Counter()
    client = httpx.Client(base_url=ESP, timeout=5)
    for enrol_id, cust, journey, pers, email, lang in rows:
        cfg = next(j for j in CFG["journeys"] if j["name"] == journey)
        subject = cfg["subject"].get(lang, cfg["subject"]["en"]).format(p=(pers or "").replace("_", " "))
        start = conn.execute("SELECT coalesce(max(attempt), 0) FROM activation_logs WHERE enrolment_id = %s",
                             (enrol_id,)).fetchone()[0]
        for attempt in range(start + 1, CFG["max_send_attempts"] + 1):
            try:
                r = client.post("/send", headers={"Idempotency-Key": f"enrol-{enrol_id}"},
                                json={"to": email, "subject": subject, "journey": journey})
                ok, detail = r.status_code == 200, r.text[:200]
            except httpx.HTTPError as exc:
                ok, detail = False, type(exc).__name__
            last = attempt == CFG["max_send_attempts"]
            outcome = "delivered" if ok else ("failed" if last else "retrying")
            conn.execute("""INSERT INTO activation_logs (enrolment_id, destination, attempt, outcome, message_id, detail)
                            VALUES (%s, 'email', %s, %s, %s, %s)""",
                         (enrol_id, attempt, outcome, r.json()["message_id"] if ok else None, None if ok else detail))
            conn.commit()
            if ok or last:
                outcomes[outcome] += 1
                break
            time.sleep(0.1 * 2 ** (attempt - 1))       # exponential backoff: 0.1s, 0.2s, ...
    return outcomes


if __name__ == "__main__":
    run_date = date.fromisoformat(sys.argv[1] if len(sys.argv) > 1 else "2026-12-22")
    with psycopg.connect(DB_URL) as conn:
        with conn.cursor() as cur:
            decided = decide(cur, run_date)
        conn.commit()
        print(f"Decisions stored for {run_date}:")
        for journey, d, n in decided:
            print(f"  {journey:<20} {d:<11} {n:>4}")
        sent = send_all(conn, run_date)
        print("Sending:", dict(sent))
