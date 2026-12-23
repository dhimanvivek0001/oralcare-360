-- Migration 003: make journey runs idempotent and auditable.
-- Customers now live in analytics.customers (rebuilt by dbt), so the original foreign key to the
-- empty hand-made public.customers table is removed; a check query verifies the link instead.
ALTER TABLE journey_enrolments DROP CONSTRAINT IF EXISTS journey_enrolments_customer_id_fkey;

ALTER TABLE journey_enrolments
    ADD COLUMN IF NOT EXISTS run_date        DATE NOT NULL DEFAULT current_date,
    ADD COLUMN IF NOT EXISTS personalisation TEXT;

ALTER TABLE journey_enrolments DROP CONSTRAINT IF EXISTS one_decision_per_customer_journey_day;
ALTER TABLE journey_enrolments
    ADD CONSTRAINT one_decision_per_customer_journey_day UNIQUE (customer_id, journey_name, run_date);

ALTER TABLE activation_logs
    ADD COLUMN IF NOT EXISTS message_id TEXT,      -- id returned by the email provider when delivered
    ADD COLUMN IF NOT EXISTS detail     TEXT;      -- error text for failed attempts
