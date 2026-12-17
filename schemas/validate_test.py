import json
from jsonschema import Draft202012Validator, FormatChecker

schema = json.load(open("schemas/event_envelope.json"))
v = Draft202012Validator(schema, format_checker=FormatChecker())

tests = {
    "valid":       {"event_id": "evt_10001", "event_name": "product_viewed", "anonymous_id": "anon_204",
                    "event_timestamp": "2026-11-26T10:30:00Z", "market": "IE", "source": "web",
                    "properties": {"product_category": "sensitivity_toothpaste"}},
    "no_id":       {"event_name": "product_viewed", "anonymous_id": "a", "event_timestamp": "2026-11-26T10:30:00Z",
                    "market": "IE", "source": "web", "properties": {}},
    "bad_ts":      {"event_id": "evt_2", "event_name": "product_viewed", "anonymous_id": "a",
                    "event_timestamp": "26/11/2026 10:30", "market": "FR", "source": "web", "properties": {}},
    "no_identity": {"event_id": "evt_3", "event_name": "page_viewed", "event_timestamp": "2026-11-26T10:30:00Z",
                    "market": "UK", "source": "app", "properties": {}},
}
for name, payload in tests.items():
    errors = [e.message for e in v.iter_errors(payload)]
    print(name, "VALID" if not errors else errors)