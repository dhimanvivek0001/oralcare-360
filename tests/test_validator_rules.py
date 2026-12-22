"""Unit tests: does the validator accept good events and reject each kind of bad one?"""
import pytest
from conftest import good_event
from validator import validate_event


def test_good_event_has_no_problems():
    assert validate_event(good_event()) == []


@pytest.mark.parametrize("changes, expected_text", [
    ({"market": "FR"},                          "'FR' is not one of"),
    ({"event_timestamp": "22/12/2026 10:00"},   "is not a 'date-time'"),
    ({"event_id": "123"},                        "does not match"),
    ({"source": "fax"},                          "'fax' is not one of"),
    ({"properties": {"guide_id": "G001", "guide_topic": "hair"}}, "'hair' is not one of"),
    ({"properties": {"guide_id": "G1", "guide_topic": "kids"}},   "does not match"),
])
def test_bad_field_is_rejected_with_reason(changes, expected_text):
    problems = validate_event(good_event(**changes))
    assert any(expected_text in p for p in problems), problems


def test_missing_identity_gets_plain_english_reason():
    event = good_event()
    del event["anonymous_id"]
    assert validate_event(event) == ["event: missing anonymous_id or user_id (we can't tell who this is)"]


def test_order_reports_every_problem_at_once():
    order = good_event(event_name="order_completed", properties={
        "order_id": "ORD1", "order_value": 5, "currency": "USD",
        "items": [{"product_id": "P0001", "quantity": 0, "unit_price": 5}]})
    problems = validate_event(order)
    assert len(problems) == 2


def test_registration_must_link_both_ids():
    signup = good_event(event_name="newsletter_registered",
                        properties={"email": "a@example.com", "consent_email": True, "language": "en"})
    assert validate_event(signup) == ["event: 'user_id' is a required property"]
    assert validate_event({**signup, "user_id": "USR00001"}) == []
