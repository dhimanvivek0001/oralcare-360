import hashlib, json, os, re
from datetime import datetime, timezone
import boto3

s3 = boto3.client("s3")
BUCKET = os.environ["BUCKET"]

REQUIRED = ["event_id", "event_name", "event_timestamp", "market", "source", "properties"]
EVENTS = {"page_viewed", "product_viewed", "guide_downloaded", "sample_requested",
          "newsletter_registered", "consent_updated", "order_completed", "app_opened"}
MARKETS = {"IE", "UK", "DE"}
SOURCES = {"web", "app", "dental_portal", "crm"}
EVENT_ID = re.compile(r"^evt_[A-Za-z0-9]+$")


def validate(e):
    errors = [f"{f}: missing" for f in REQUIRED if f not in e]
    if errors:
        return errors
    if not EVENT_ID.match(str(e["event_id"])):
        errors.append("event_id: must look like evt_123")
    if e["event_name"] not in EVENTS:
        errors.append(f"event_name: unknown '{e['event_name']}'")
    if e["market"] not in MARKETS:
        errors.append(f"market: '{e['market']}' is not IE, UK or DE")
    if e["source"] not in SOURCES:
        errors.append(f"source: unknown '{e['source']}'")
    if not (e.get("anonymous_id") or e.get("user_id")):
        errors.append("event: missing anonymous_id or user_id")
    try:
        datetime.fromisoformat(str(e["event_timestamp"]).replace("Z", "+00:00"))
    except ValueError:
        errors.append("event_timestamp: not an ISO 8601 date-time")
    if not isinstance(e["properties"], dict):
        errors.append("properties: must be an object")
    return errors


def respond(code, body):
    print(json.dumps({"status_code": code, **body}))
    return {"statusCode": code, "headers": {"Content-Type": "application/json"},
            "body": json.dumps(body)}


def quarantine(payload_text, errors):
    digest = hashlib.md5(payload_text.encode()).hexdigest()
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    key = f"quarantine/dt={today}/{digest}.json"
    record = {"payload": payload_text, "errors": errors,
              "received_at": datetime.now(timezone.utc).isoformat()}
    s3.put_object(Bucket=BUCKET, Key=key, Body=json.dumps(record).encode(),
                  ContentType="application/json")
    return respond(422, {"status": "quarantined", "errors": errors})


def lambda_handler(event, context):
    raw = event.get("body", event) if isinstance(event, dict) else event
    if isinstance(raw, str):
        try:
            e = json.loads(raw)
        except json.JSONDecodeError:
            return quarantine(raw, ["malformed JSON"])
    else:
        e = raw
    if not isinstance(e, dict):
        return quarantine(json.dumps(e), ["body must be a JSON object"])
    errors = validate(e)
    if errors:
        return quarantine(json.dumps(e, sort_keys=True), errors)
    day = str(e["event_timestamp"])[:10]
    key = f"raw/events/dt={day}/{e['event_id']}.json"
    s3.put_object(Bucket=BUCKET, Key=key, Body=json.dumps(e).encode(),
                  ContentType="application/json")
    return respond(202, {"status": "accepted", "event_id": e["event_id"], "key": key})
