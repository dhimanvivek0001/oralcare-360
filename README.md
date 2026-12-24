# OralCare 360 - Enterprise MarTech Data & Personalisation Platform

![CI](https://github.com/dhimanvivek0001/oralcare-360/actions/workflows/ci.yml/badge.svg)

> **Portfolio simulation** of a consumer oral-care brand's marketing-technology platform (Ireland, UK, Germany).
> Synthetic data. Not affiliated with, or a copy of, any real company's systems.

An end-to-end system that **collects first-party events, validates them, resolves customer identities,
enforces consent, builds audiences and activates personalised email journeys** - and proves every step
with automated tests, reconciliation and audit checks.

## Architecture

```mermaid
flowchart LR
    A[Website / App / Dental portal] -->|JSON events| B[FastAPI collector]
    B -->|valid| C[(raw_events)]
    B -->|invalid + reasons| Q[(quarantine)]
    C --> D[dbt: identity_map, customers]
    D --> E[dbt: consent_history, email_eligibility]
    E --> F[dbt: 3 audiences]
    F --> G[Journey engine: priority, cap, 10% holdout]
    G -->|idempotent sends + retries| H[Email provider]
    G --> L[(enrolments + activation logs)]
    L --> M[Streamlit QA console]
```

## Results (measured, not claimed)

| Area | Result |
|---|---|
| Data integrity | 10,000-event load test with injected faults: **100% reconciled** (sent = accepted + duplicate + quarantined), 0 lost |
| Performance | Found a blocking-I/O bottleneck: **56 -> 848 events/sec (15x)**, p95 latency **230 -> 14 ms** |
| Identity | 570 customers resolved across **1,720 identifiers**; 10 shared devices detected and **not merged** |
| Consent | Append-only consent history; independent compliance test caught **71 would-be violations** in an injected bug |
| Audiences | 3 SQL audiences (education, product interest, re-engagement) with an auditable reason for every suppression |
| Journeys | Priority rules, 7-day frequency cap, deterministic 10% holdout; retries recovered **50 of 51** failed first sends; **0 double-sends** on re-run |
| Quality | **18 pytest + 40 dbt tests**, 14 UAT scenarios, 9 real defects logged, CI on every push |

## Screenshots

| Operations KPIs | Journeys + live QA check | Customer lookup |
|---|---|---|
| ![](docs/img/console_kpis.png) | ![](docs/img/console_journeys.png) | ![](docs/img/console_lookup.png) |

## Tech stack -> enterprise equivalent

| This project | Enterprise equivalent it demonstrates |
|---|---|
| FastAPI collector + JSON Schema tracking plan | Segment / GA4 Measurement Protocol with tracking-plan enforcement |
| Postgres + dbt identity & consent models | Salesforce Data Cloud / SAP Customer Data Cloud (Gigya) identity + consent |
| dbt audiences | CDP segments |
| Journey engine + mock email provider | Salesforce Marketing Cloud Journey Builder / Adobe Campaign |
| Streamlit console | Operations / QA dashboard |
| pytest, dbt tests, GitHub Actions | Regression testing and CI |

## Run it locally

```powershell
docker compose up -d postgres                     # database (tables created from sql/ on first start)
python -m venv .venv; .venv\Scripts\activate; pip install -r requirements.txt
uvicorn api:app --port 8000                       # terminal 1: event collector
python load_events.py                             # terminal 2: load data...
python simulate_traffic.py
python simulate_registrations.py
docker compose run --rm dbt build --profiles-dir .   # identity, consent, audiences + tests
uvicorn mock_esp:app --port 8001                  # terminal 1: mock email provider
python journey_engine.py 2026-12-22               # decide + send
docker compose up -d console                      # http://localhost:8501
powershell -File scripts\release_check.ps1        # all release checks
```

## Repository guide

| Path | What it is |
|---|---|
| `docs/tracking_plan.md` | Event dictionary: what every event means and whether it needs consent |
| `schemas/` | JSON Schemas: envelope + one per event |
| `api.py`, `validator.py` | Collector API and two-stage validator |
| `sql/` | Numbered database migrations |
| `dbt/` | Identity, consent and audience models with data tests |
| `journey_engine.py`, `config/journeys.json` | Journey decisions and activation; business rules in config |
| `console/` | Streamlit operations & QA console |
| `tests/` | pytest suite |
| `reports/` | Load-test reports (before/after performance fix) |
| `docs/uat_plan.md`, `docs/defect_log.md`, `docs/release_checklist.md` | UAT pack |

## Roadmap
- **Phase 2 - cloud data platform:** AWS S3 + Lambda + Glue/Athena, Databricks medallion, Airflow orchestration, Fabric / Power BI.
- **Phase 3 - analytics:** funnels and cohorts, RFM/CLV, A/B test on the journey holdout, marketing ROI regression, forecasting.
