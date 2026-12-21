-- Migration 002: make quarantine idempotent + keep an audit log of every load run.

-- 1) Same broken payload sent twice = stored once.
ALTER TABLE quarantine_events
    ADD COLUMN payload_hash TEXT GENERATED ALWAYS AS (md5(payload::text)) STORED;

DELETE FROM quarantine_events q            -- remove copies already created by earlier re-runs
USING quarantine_events older
WHERE q.payload_hash = older.payload_hash AND q.id > older.id;

ALTER TABLE quarantine_events ADD CONSTRAINT quarantine_payload_unique UNIQUE (payload_hash);

-- 2) One row per pipeline run: the evidence an auditor asks for.
CREATE TABLE load_runs (
    run_id       BIGSERIAL PRIMARY KEY,
    source_file  TEXT NOT NULL,
    sent         INT NOT NULL,
    accepted     INT NOT NULL,
    duplicate    INT NOT NULL,
    quarantined  INT NOT NULL,
    reconciled   BOOLEAN GENERATED ALWAYS AS (sent = accepted + duplicate + quarantined) STORED,
    started_at   TIMESTAMPTZ NOT NULL,
    finished_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
