-- OralCare 360: core tables. Runs automatically the FIRST time the Postgres container starts.

CREATE TABLE markets (
    market                  TEXT PRIMARY KEY CHECK (market IN ('IE', 'UK', 'DE')),
    currency                TEXT NOT NULL,
    default_language        TEXT NOT NULL,
    double_opt_in_required  BOOLEAN NOT NULL
);

CREATE TABLE products (
    product_id        TEXT PRIMARY KEY,
    product_name      TEXT NOT NULL,
    product_category  TEXT NOT NULL
);

CREATE TABLE raw_events (
    event_id         TEXT PRIMARY KEY,
    event_name       TEXT NOT NULL,
    anonymous_id     TEXT,
    user_id          TEXT,
    event_timestamp  TIMESTAMPTZ NOT NULL,
    received_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    market           TEXT NOT NULL REFERENCES markets(market),
    source           TEXT NOT NULL,
    payload          JSONB NOT NULL,
    status           TEXT NOT NULL DEFAULT 'validated'
                     CHECK (status IN ('received', 'validated', 'processed'))
);

CREATE TABLE quarantine_events (
    id           BIGSERIAL PRIMARY KEY,
    event_id     TEXT,
    payload      JSONB NOT NULL,
    errors       TEXT[] NOT NULL,
    received_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE customers (
    customer_id  TEXT PRIMARY KEY,
    email        TEXT UNIQUE,
    market       TEXT NOT NULL REFERENCES markets(market),
    language     TEXT,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE identity_map (
    identifier       TEXT NOT NULL,
    identifier_type  TEXT NOT NULL CHECK (identifier_type IN ('anonymous_id', 'user_id', 'email')),
    customer_id      TEXT NOT NULL REFERENCES customers(customer_id),
    match_rule       TEXT NOT NULL,
    linked_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (identifier, identifier_type)
);

CREATE TABLE consent_history (
    id              BIGSERIAL PRIMARY KEY,
    customer_id     TEXT NOT NULL REFERENCES customers(customer_id),
    purpose         TEXT NOT NULL CHECK (purpose IN ('email', 'sms', 'app_push')),
    status          TEXT NOT NULL CHECK (status IN ('granted', 'withdrawn')),
    channel_source  TEXT NOT NULL,
    changed_at      TIMESTAMPTZ NOT NULL
);

CREATE TABLE audience_memberships (
    customer_id    TEXT NOT NULL REFERENCES customers(customer_id),
    audience_name  TEXT NOT NULL,
    entered_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    exited_at      TIMESTAMPTZ,
    PRIMARY KEY (customer_id, audience_name, entered_at)
);

CREATE TABLE journey_enrolments (
    id            BIGSERIAL PRIMARY KEY,
    customer_id   TEXT NOT NULL REFERENCES customers(customer_id),
    journey_name  TEXT NOT NULL,
    decision      TEXT NOT NULL CHECK (decision IN ('enrolled', 'suppressed', 'holdout')),
    reason        TEXT NOT NULL,
    decided_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE activation_logs (
    id            BIGSERIAL PRIMARY KEY,
    enrolment_id  BIGINT NOT NULL REFERENCES journey_enrolments(id),
    destination   TEXT NOT NULL CHECK (destination IN ('email', 'webhook')),
    attempt       INT NOT NULL CHECK (attempt >= 1),
    outcome       TEXT NOT NULL CHECK (outcome IN ('delivered', 'failed', 'retrying')),
    attempted_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

INSERT INTO markets VALUES
    ('IE', 'EUR', 'en', FALSE),
    ('UK', 'GBP', 'en', FALSE),
    ('DE', 'EUR', 'de', TRUE);

INSERT INTO products VALUES
    ('P0001', 'SensiGuard Toothpaste',   'sensitivity_toothpaste'),
    ('P0002', 'BrightSmile Whitening',   'whitening_toothpaste'),
    ('P0003', 'Little Teeth Kids Paste', 'kids_oral_care'),
    ('P0004', 'SonicPro Electric Brush', 'electric_toothbrush'),
    ('P0005', 'FreshRinse Mouthwash',    'mouthwash'),
    ('P0006', 'GumCare Advanced',        'gum_care');
