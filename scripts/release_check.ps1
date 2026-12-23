# Runs every automated release check. Stops at the first failure.
$ErrorActionPreference = "Stop"
Write-Host "1/3 pytest" -ForegroundColor Cyan
pytest -q
if ($LASTEXITCODE -ne 0) { Write-Host "RELEASE BLOCKED: pytest failed" -ForegroundColor Red; exit 1 }

Write-Host "2/3 dbt build" -ForegroundColor Cyan
docker compose run --rm dbt build --profiles-dir . --quiet
if ($LASTEXITCODE -ne 0) { Write-Host "RELEASE BLOCKED: dbt tests failed" -ForegroundColor Red; exit 1 }

Write-Host "3/3 journey audit checks" -ForegroundColor Cyan
$sql = @"
SELECT (SELECT count(*) FROM journey_enrolments j JOIN analytics.email_eligibility e USING (customer_id)
        WHERE j.decision IN ('enrolled','holdout') AND NOT e.is_emailable)
     + (SELECT count(*) FROM (SELECT customer_id, run_date FROM journey_enrolments WHERE decision='enrolled'
        GROUP BY 1,2 HAVING count(*) > 1) x)
     + (SELECT count(*) FROM journey_enrolments e WHERE e.decision='enrolled' AND NOT EXISTS
        (SELECT 1 FROM activation_logs a WHERE a.enrolment_id=e.id AND a.outcome IN ('delivered','failed')));
"@
$problems = docker exec oralcare_pg psql -U oralcare -d oralcare -tAc $sql
if ([int]$problems -ne 0) { Write-Host "RELEASE BLOCKED: $problems journey audit problems" -ForegroundColor Red; exit 1 }

Write-Host "ALL RELEASE CHECKS PASSED" -ForegroundColor Green
