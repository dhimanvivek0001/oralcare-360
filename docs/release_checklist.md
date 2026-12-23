# OralCare 360 - Release Checklist

A release is allowed only when every box is ticked. Run `scripts\release_check.ps1` for the automated part.

## Automated (scripts\release_check.ps1)
- [ ] `pytest` - all API and validator tests pass (18)
- [ ] `dbt build` - all models build and all data tests pass (40)
- [ ] Journey audit checks: 0 consent violations, 0 people emailed twice, 0 unsent enrolments

## Manual
- [ ] New or changed events are in `docs/tracking_plan.md` and have a schema in `schemas/events/`
- [ ] Database changes are in a new numbered migration in `sql/` (never edit an old one)
- [ ] `config/journeys.json` reviewed by the CRM owner (priorities, frequency cap, subjects EN/DE)
- [ ] Defect log updated; no open Critical or High defects
- [ ] UAT scenarios affected by the change re-run and marked PASS
- [ ] Operations console opens and the Journeys QA check is green

## Roll-back
- [ ] Previous Git commit identified (`git log --oneline -5`)
- [ ] Journey runs are idempotent per day, so a failed release can be re-run safely after the fix
