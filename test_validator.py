from validator import validate_event

BASE = {"event_id": "evt_1", "anonymous_id": "anon_1", "event_timestamp": "2026-12-20T10:00:00Z",
        "market": "IE", "source": "web"}

cases = {
    "good product view":   {**BASE, "event_name": "product_viewed",
                            "properties": {"product_id": "P0001", "product_category": "mouthwash"}},
    "unknown category":    {**BASE, "event_name": "product_viewed",
                            "properties": {"product_id": "P0001", "product_category": "shampoo"}},
    "good order":          {**BASE, "event_name": "order_completed",
                            "properties": {"order_id": "ORD123", "order_value": 12.5, "currency": "EUR",
                                           "items": [{"product_id": "P0001", "quantity": 1, "unit_price": 12.5}]}},
    "order in USD, qty 0": {**BASE, "event_name": "order_completed",
                            "properties": {"order_id": "ORD124", "order_value": 5, "currency": "USD",
                                           "items": [{"product_id": "P0002", "quantity": 0, "unit_price": 5}]}},
    "consent withdrawn":   {**BASE, "event_name": "consent_updated",
                            "properties": {"purpose": "email", "status": "withdrawn", "channel_source": "app"}},
    "good guide":          {**BASE, "event_name": "guide_downloaded",
                            "properties": {"guide_id": "G001", "guide_topic": "sensitivity"}},
    "wrong guide topic":   {**BASE, "event_name": "guide_downloaded",
                            "properties": {"guide_id": "G001", "guide_topic": "hair"}},
    "bad guide id":        {**BASE, "event_name": "guide_downloaded",
                            "properties": {"guide_id": "guide1", "guide_topic": "kids"}},
    "no identity":         {k: v for k, v in {**BASE, "event_name": "page_viewed",
                            "properties": {}}.items() if k != "anonymous_id"},
}
for name, event in cases.items():
    problems = validate_event(event)
    print(f"{name:<22}", "VALID" if not problems else problems)