# dbt runs in its own Linux container (Python 3.12), so it works whatever Python your laptop has.
FROM python:3.12-slim
RUN pip install --no-cache-dir "dbt-core==1.12.8" "dbt-postgres==1.11.0"
WORKDIR /usr/app
ENTRYPOINT ["dbt"]
