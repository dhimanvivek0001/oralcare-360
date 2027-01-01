import os
from datetime import datetime, timedelta
from airflow.sdk import dag, task
from airflow.providers.standard.operators.bash import BashOperator

PROJECT = "/opt/oralcare"
RUN_DATE = "2026-12-22"


@dag(
    dag_id="oralcare_daily",
    start_date=datetime(2026, 12, 1),
    schedule=None,
    catchup=False,
    default_args={"retries": 2, "retry_delay": timedelta(seconds=30)},
    tags=["oralcare"],
)
def oralcare_daily():

    @task
    def check_database():
        import psycopg
        with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
            rows = conn.execute("SELECT count(*) FROM raw_events").fetchone()[0]
        print(f"Postgres is up: raw_events has {rows} rows")

    load_events = BashOperator(
        task_id="load_events",
        bash_command=f"cd {PROJECT} && python load_events.py",
    )

    dbt_build = BashOperator(
        task_id="dbt_build",
        bash_command=f"cd {PROJECT}/dbt && /opt/airflow/dbt_venv/bin/dbt build --profiles-dir . --log-path /tmp/dbt_logs --target-path /tmp/dbt_target",
    )

    run_journeys = BashOperator(
        task_id="run_journeys",
        bash_command=(
            f"cd {PROJECT} && "
            "python -m uvicorn mock_esp:app --port 8001 > /tmp/mock_esp.log 2>&1 & ESP=$!; "
            f"sleep 4; python journey_engine.py {RUN_DATE}; RC=$?; kill $ESP; exit $RC"
        ),
    )

    @task
    def audit():
        import psycopg
        checks = {
            "consent violations": """
                SELECT count(*) FROM journey_enrolments j
                JOIN analytics.email_eligibility e USING (customer_id)
                WHERE j.status = 'enrolled' AND NOT e.email_eligible""",
            "double emails on one day": """
                SELECT count(*) FROM (
                    SELECT customer_id, run_date FROM journey_enrolments
                    WHERE status = 'enrolled' GROUP BY 1, 2 HAVING count(*) > 1) x""",
            "enrolled but never attempted": """
                SELECT count(*) FROM journey_enrolments j
                WHERE j.status = 'enrolled' AND NOT EXISTS (
                    SELECT 1 FROM activation_logs a
                    WHERE a.customer_id = j.customer_id AND a.journey_name = j.journey_name)""",
            "unreconciled loads": "SELECT count(*) FROM load_runs WHERE NOT reconciled",
        }
        problems = 0
        with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
            for name, sql in checks.items():
                n = conn.execute(sql).fetchone()[0]
                print(f"{name}: {n}")
                problems += n
        if problems:
            raise ValueError(f"AUDIT FAILED: {problems} problems found")
        print("AUDIT PASSED: all checks are 0")

    check_database() >> load_events >> dbt_build >> run_journeys >> audit()


oralcare_daily()
