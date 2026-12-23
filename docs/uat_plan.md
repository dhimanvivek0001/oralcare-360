# OralCare 360 - User Acceptance Test (UAT) Plan

**Scope:** Phase 1 MarTech core - event collection, data quality, identity, consent, audiences, journeys.
**Environment:** local Docker stack (Postgres 16, FastAPI collector, dbt 1.12, mock email provider).
**Data:** synthetic events for a fictional oral-care brand (IE / UK / DE). Portfolio simulation.

Status key: PASS = verified with the evidence shown.

## A. Event collection and data quality

| ID | Scenario (Given / When / Then) | Evidence | Status |
|---|---|---|---|
| UAT-01 | **Given** a valid product view **when** the website sends it **then** it is stored once and the API answers 202 accepted | `tests/test_api.py::test_valid_event_is_accepted_and_stored` | PASS |
| UAT-02 | **Given** an event already stored **when** the app retries it **then** the API answers 200 duplicate and no second row is created | `test_retry_is_idempotent`; load test: 619 duplicates prevented | PASS |
| UAT-03 | **Given** an event for an unsupported market (FR) **when** it is sent **then** it is quarantined with a readable reason, never silently dropped | `test_invalid_event_is_quarantined_not_dropped` | PASS |
| UAT-04 | **Given** a request body that is not valid JSON **when** it is sent 3 times **then** it is kept in quarantine exactly once | `test_malformed_json_is_kept_once_even_if_resent` | PASS |
| UAT-05 | **Given** 10,000 events with injected faults **when** they are sent with 8 parallel senders **then** sent = accepted + duplicate + quarantined with 0 network errors | `reports/load_test_*.md` - Reconciliation PASS | PASS |

## B. Identity and consent

| ID | Scenario | Evidence | Status |
|---|---|---|---|
| UAT-06 | **Given** a person signs up on web and later on the app **when** identity is resolved **then** both devices belong to ONE customer | `analytics.customers.linked_devices = 2` for 20 customers | PASS |
| UAT-07 | **Given** one laptop used by two different people **when** identity is resolved **then** the device is NOT merged and appears in the review queue | `analytics.identity_conflicts` (10 devices); dbt test `assert_identifier_belongs_to_one_customer` | PASS |
| UAT-08 | **Given** a customer granted consent and later withdrew it **when** eligibility is calculated **then** they are not emailable | dbt test `assert_withdrawn_customers_are_never_emailable` (independent recomputation) | PASS |
| UAT-09 | **Given** a consent change with no known person (anonymous only) **when** consent is calculated **then** it changes nobody's consent and is listed for review | `analytics.consent_unattributed` | PASS |
| UAT-10 | **Given** a sign-up without both anonymous_id and user_id **when** it is sent **then** it is quarantined | `test_registration_must_link_both_ids` | PASS |

## C. Audiences and journeys

| ID | Scenario | Evidence | Status |
|---|---|---|---|
| UAT-11 | **Given** a customer matches an audience rule but has no consent **when** audiences are built **then** they are listed as "suppressed" with the reason | `analytics.audience_members.decision`; dbt test `assert_no_eligible_member_without_consent` | PASS |
| UAT-12 | **Given** a customer is in several audiences **when** the journey engine runs **then** they receive only the highest-priority journey | `queries/journey_checks.sql` check 4: 0 people with 2+ journeys a day | PASS |
| UAT-13 | **Given** a customer was contacted on 22 Dec **when** journeys run on 23 Dec **then** they are suppressed by the 7-day frequency cap | `journey_engine.py 2026-12-23`: 0 enrolled | PASS |
| UAT-14 | **Given** the email provider fails temporarily **when** a send is attempted **then** it is retried (max 3, with backoff), each attempt is logged, and a re-run never sends twice | activation_logs retry ladder; provider `/stats` = delivered count; re-run `Sending: {}` | PASS |

## Sign-off

| Role | Name | Decision | Date |
|---|---|---|---|
| Product owner (simulated) | | Approved / Rejected | |
| CRM manager (simulated) | | Approved / Rejected | |
