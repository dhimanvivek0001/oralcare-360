# OralCare 360 - Defect Log

Every defect below was found during the build. Each fix has a regression guard so it cannot silently return.

| ID | Severity | Found in | Defect | How it was found | Fix | Regression guard | Status |
|---|---|---|---|---|---|---|---|
| D-001 | High | M1 schemas | Invalid timestamps (e.g. `26/11/2026 10:00`) passed validation because JSON Schema does not enforce `format: date-time` by default | Experiment: removed FormatChecker, bad date was accepted | Enabled `FormatChecker` + `rfc3339-validator` | `test_bad_field_is_rejected_with_reason[...date-time]` | Closed |
| D-002 | Medium | M2 loader | Re-running the loader stored the same broken events again (quarantine grew 4 -> 8) | Re-ran pipeline, compared counts | `payload_hash` generated column + UNIQUE constraint, `ON CONFLICT DO NOTHING` | `test_malformed_json_is_kept_once_even_if_resent`; `load_runs.reconciled` | Closed |
| D-003 | High | M4 performance | API reached only 56 events/sec (p95 230 ms): blocking database calls inside an `async` endpoint, plus a new DB connection per request | 10,000-event load test baseline | Moved DB work to a thread pool; added a connection pool | Load test re-run: 848 events/sec, p95 14 ms; 17 tests unchanged | Closed |
| D-004 | Low (test defect) | M4 load test | Reconciliation reported FAIL on a re-run: broken payloads were identical across runs, so idempotent quarantine stored them once | Reconciliation check in the report | Made fault payloads unique per run (`RUN` id) | `reports/load_test_20261222193007.md` PASS | Closed |
| D-005 | High | M5 tests | 8 API tests failed (`pool` was None): test client did not run app startup after the connection-pool refactor | pytest after refactor | Test fixture uses `with TestClient(app)` so lifespan runs | 18 pytest tests | Closed |
| D-006 | Medium | M5 dbt | dbt could not run on Python 3.15 / Windows ARM (driver has no build for that platform) | Install check before setup | dbt runs in its own Docker container (Python 3.12) | `docker compose run --rm dbt build` | Closed |
| D-007 | High | M6 journeys | Journey decisions failed: foreign key pointed to the empty hand-made `public.customers`, not the dbt-built `analytics.customers` | First journey run raised ForeignKeyViolation | Migration 003 drops that FK; link verified by a check query instead | `queries/journey_checks.sql` check 3 | Closed |
| D-008 | Critical (injected) | M5 consent | Deliberately injected: current consent taken from the OLDEST decision -> 71 withdrawn customers marked emailable | Independent compliance test | Reverted ordering | `assert_withdrawn_customers_are_never_emailable` (FAIL 71 -> PASS) | Closed (test proven) |
| D-009 | Medium | M1 tracking plan | `page_viewed`, `app_opened`, `sample_requested` have no property schema, so those events are quarantined ("no property schema written yet") | Validator design review | Write the 3 property schemas | Validator returns explicit reason | **Open** |

## Known limitations (accepted for Phase 1)

| ID | Limitation | Impact | Plan |
|---|---|---|---|
| L-01 | Germany's `double_opt_in_required = TRUE` is stored in `markets` but not yet enforced in eligibility | DE customers become emailable after a single opt-in | Enforce in regional market configuration |
| L-02 | Sends that fail all 3 attempts are logged as `failed` but not automatically retried later | 1 email in the 22 Dec run needs manual follow-up | Add a dead-letter retry job (Airflow, Phase 2) |
| L-03 | Mock email provider keeps sent messages in memory | Restarting it resets its `/stats` count | Acceptable for simulation |
