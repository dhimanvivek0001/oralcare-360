"""Two-stage event validator: 1) envelope (the label on the parcel), 2) properties (what's inside)."""
import json
from pathlib import Path
from jsonschema import Draft202012Validator, FormatChecker

SCHEMAS = Path(__file__).parent / "schemas"
_envelope = Draft202012Validator(json.loads((SCHEMAS / "event_envelope.json").read_text()),
                                 format_checker=FormatChecker())
_property_validators = {
    p.stem: Draft202012Validator(json.loads(p.read_text()), format_checker=FormatChecker())
    for p in (SCHEMAS / "events").glob("*.json")
}


def _readable(error) -> str:
    """Turn jsonschema's technical message into one a business user can read."""
    where = ".".join(str(x) for x in error.absolute_path) or "event"
    if error.validator == "anyOf" and not error.absolute_path:
        return "event: missing anonymous_id or user_id (we can't tell who this is)"
    return f"{where}: {error.message}"


def validate_event(event: dict) -> list[str]:
    """Returns a list of problems. Empty list = event is valid."""
    errors = [_readable(e) for e in _envelope.iter_errors(event)]
    if errors:
        return errors                      # stop: no point checking the inside of a broken parcel
    name = event["event_name"]
    validator = _property_validators.get(name)
    if validator is None:
        return [f"event_name: no property schema written yet for '{name}'"]
    return [_readable(e) for e in validator.iter_errors(event["properties"])]