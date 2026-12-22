"""M5: sends newsletter sign-ups (and later consent changes) to the LIVE API.
This is the moment anonymous visitors become known customers.

Built-in identity puzzles, so dbt has real work to do:
  normal       - one browser (anon id) registers one person            -> link anon to that customer
  two devices  - same person registers on web AND app (2 anon ids)     -> both anon ids -> ONE customer
  shared device- one family laptop (1 anon id) used by 2 different people -> do NOT merge; flag it
"""
import json
import random
from datetime import datetime, timedelta, timezone
import httpx

API = "http://127.0.0.1:8000/events"
random.seed(2026)
RUN = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
START = datetime(2026, 12, 10, tzinfo=timezone.utc)
FIRST = ["aoife", "sean", "niamh", "liam", "emma", "jack", "sophie", "lukas", "mia", "finn", "hannah", "oliver"]
n_event = 0


def send(name, anon, user, market, props, when):
    global n_event
    n_event += 1
    event = {"event_id": f"evt_reg{RUN}n{n_event:05d}", "event_name": name, "user_id": user,
             "event_timestamp": when.strftime("%Y-%m-%dT%H:%M:%SZ"), "market": market,
             "source": random.choice(["web", "app"]), "properties": props}
    if anon:
        event["anonymous_id"] = anon
    return httpx.post(API, json=event).json()["status"]


def register(anon, user, market, when):
    email = f"{random.choice(FIRST)}.{user.lower()}@example.com"
    props = {"email": email, "consent_email": random.random() < 0.7, "language": "de" if market == "DE" else "en"}
    return send("newsletter_registered", anon, user, market, props, when), props


anon_pool = [f"anon_{i}" for i in range(1, 2001)]
random.shuffle(anon_pool)
results, customers = {}, []
user_n = 0

def next_user():
    global user_n
    user_n += 1
    return f"USR{user_n:05d}"

# 1) normal sign-ups: 560 people, one browser each
for anon in anon_pool[:560]:
    user, market = next_user(), random.choice(["IE", "UK", "DE"])
    when = START + timedelta(minutes=random.randint(0, 10_000))
    status, props = register(anon, user, market, when)
    results[status] = results.get(status, 0) + 1
    customers.append((user, market, when, props["consent_email"]))

# 2) two devices: 30 people register on a 2nd browser/app with the SAME user_id
for (anon, (user, market, when, _)) in zip(anon_pool[560:590], customers[:30]):
    status, _ = register(anon, user, market, when + timedelta(days=1))
    results[status] = results.get(status, 0) + 1

# 3) shared device: 10 browsers that a SECOND, different person also registers on
for anon in anon_pool[:10]:
    user, market = next_user(), random.choice(["IE", "UK", "DE"])
    status, props = register(anon, user, market, START + timedelta(days=8))
    results[status] = results.get(status, 0) + 1
    customers.append((user, market, START + timedelta(days=8), props["consent_email"]))

# 4) consent changes after sign-up: 15% withdraw, some opted-out people opt in later
changes = 0
for user, market, when, consented in customers:
    if consented and random.random() < 0.15:
        props = {"purpose": "email", "status": "withdrawn", "channel_source": random.choice(["web", "app", "crm"])}
    elif not consented and random.random() < 0.20:
        props = {"purpose": "email", "status": "granted", "channel_source": "web"}
    else:
        continue
    status = send("consent_updated", None, user, market, props, when + timedelta(days=random.randint(1, 5)))
    results[status] = results.get(status, 0) + 1
    changes += 1

print(f"customers registered: {user_n} | consent changes sent: {changes} | API outcomes: {results}")
