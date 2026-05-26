from __future__ import annotations

from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator

from property_market_pipeline.pipeline import run_pipeline

DEFAULT_ARGS = {
    "owner": "data-engineering",
    "depends_on_past": False,
    "email": ["alerts@example.com"],
    "email_on_failure": True,
    "email_on_retry": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=10),
}


with DAG(
    dag_id="egypt_property_market_pipeline",
    description="Scrape, transform, deduplicate, and warehouse Egyptian property listings.",
    default_args=DEFAULT_ARGS,
    start_date=datetime(2026, 1, 1),
    schedule="@daily",
    catchup=False,
    max_active_runs=1,
    tags=["property", "egypt", "etl", "postgres"],
) as dag:
    PythonOperator(
        task_id="scrape_transform_load",
        python_callable=run_pipeline,
    )
