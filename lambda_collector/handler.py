import hashlib, json, os
from datetime import datetime, timezone
import boto3
from validator import validate_event

s3 = boto3.client("s3")
BUCKET = os.environ["BUCKET"]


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
    errors = validate_event(e)
    if errors:
        return quarantine(json.dumps(e, sort_keys=True), errors)
    day = str(e["event_timestamp"])[:10]
    key = f"raw/events/dt={day}/{e['event_id']}.json"
    s3.put_object(Bucket=BUCKET, Key=key, Body=json.dumps(e).encode(),
                  ContentType="application/json")
    return respond(202, {"status": "accepted", "event_id": e["event_id"], "key": key})
