from datetime import datetime
from airflow.sdk import dag, task


@dag(
    dag_id="hello_oralcare",
    start_date=datetime(2026, 12, 1),
    schedule=None,
    catchup=False,
    tags=["oralcare", "lesson"],
)
def hello_oralcare():

    @task
    def extract():
        events = 50
        print(f"Extracted {events} raw events")
        return events

    @task
    def transform(events):
        clean = events - 6 - 4
        print(f"{events} raw - 6 duplicates - 4 rejects = {clean} clean events")
        return clean

    @task
    def load(clean):
        print(f"Loaded {clean} events into the clean table")

    load(transform(extract()))


hello_oralcare()
