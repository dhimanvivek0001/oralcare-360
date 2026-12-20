# OralCare 360 – Data Model

```mermaid
erDiagram
    raw_events ||--o| quarantine_events : "fails validation"
    raw_events }o--|| identity_map : "anonymous_id / user_id resolves to"
    identity_map }o--|| customers : "belongs to"
    customers ||--o{ consent_history : "has"
    customers ||--o{ audience_memberships : "is in"
    audience_memberships }o--|| journey_enrolments : "triggers"
    journey_enrolments ||--o{ activation_logs : "send attempts"
    markets ||--o{ customers : "home market"
    products ||--o{ raw_events : "viewed / ordered"

    raw_events {
        text event_id PK "idempotency key - same id = same event"
        text event_name
        text anonymous_id
        text user_id
        timestamptz event_timestamp "when it happened"
        timestamptz received_at "when we got it"
        text market
        text source
        jsonb payload "original event, untouched"
        text status "received | validated | processed"
    }
    quarantine_events {
        bigint id PK
        text event_id
        jsonb payload
        text[] errors "readable reasons from validator.py"
        timestamptz received_at
    }
    customers {
        text customer_id PK
        text email
        text market FK
        text language
        timestamptz created_at
    }
    identity_map {
        text identifier PK "e.g. anon_204 or email"
        text identifier_type "anonymous_id | user_id | email"
        text customer_id FK
        text match_rule "why we linked it"
        timestamptz linked_at
    }
    consent_history {
        bigint id PK
        text customer_id FK
        text purpose "email | sms | app_push"
        text status "granted | withdrawn"
        text channel_source
        timestamptz changed_at
    }
    markets {
        text market PK "IE | UK | DE"
        text currency
        text default_language
        boolean double_opt_in_required
    }
    products {
        text product_id PK
        text product_name
        text product_category
    }
    audience_memberships {
        text customer_id FK
        text audience_name
        timestamptz entered_at
        timestamptz exited_at
    }
    journey_enrolments {
        bigint id PK
        text customer_id FK
        text journey_name
        text decision "enrolled | suppressed | holdout"
        text reason
        timestamptz decided_at
    }
    activation_logs {
        bigint id PK
        bigint enrolment_id FK
        text destination "email | webhook"
        int attempt
        text outcome "delivered | failed | retrying"
        timestamptz attempted_at
    }
```

## Design rules
1. **raw_events is append-only.** We never edit or delete an incoming event.
2. **event_id is the primary key**, so the same event arriving twice is rejected by the database itself.
3. **consent_history is never updated.** Every change is a new row; the latest row per purpose is the current consent.
4. **Every journey decision is logged with a reason**, including suppressions and holdouts.
5. **Failed events are quarantined, never dropped.**