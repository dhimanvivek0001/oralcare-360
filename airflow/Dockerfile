FROM apache/airflow:3.4.1
USER airflow
RUN pip install --no-cache-dir "apache-airflow==${AIRFLOW_VERSION}" "psycopg[binary]" psycopg_pool rfc3339-validator
RUN python -m venv /opt/airflow/dbt_venv && /opt/airflow/dbt_venv/bin/pip install --no-cache-dir dbt-core==1.12.8 dbt-postgres==1.11.0
