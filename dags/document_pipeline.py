from datetime import datetime, timezone
from airflow.sdk import dag, task


@dag(
    dag_id="niyam_documents",
    start_date=datetime(2025, 1, 1, tzinfo=timezone.utc),
    schedule="@daily",
    catchup=False,
    max_active_runs=1,
)
def documents():
    @task
    def index_sources():
        from backend.store import connect
        from backend.provisions import bootstrap

        return bootstrap(connect())

    @task
    def quality_and_stage(added):
        from backend.store import connect
        from backend.warehouse import publish
        from backend.evaluation import evaluate

        db = connect()
        if not all(case["passed"] for case in evaluate(db)["cases"]):
            raise ValueError("Temporal regression")
        return dict(added=added, rows=publish(db))

    quality_and_stage(index_sources())


pipeline = documents()
