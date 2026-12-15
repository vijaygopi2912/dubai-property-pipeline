"""detect -> load -> test -> publish. A failed step turns red and everything after it does not run."""
from datetime import datetime

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG, Param

STEP = "cd /opt/project && /home/airflow/pipeline-venv/bin/python pipeline.py {step} --source $SOURCE"

with DAG(
    dag_id="property_pipeline",
    schedule="@daily",
    start_date=datetime(2026, 12, 1),
    catchup=False,
    max_active_runs=1,  # DuckDB allows one writer at a time
    params={
        "source": Param(
            "data/sample",
            enum=["data/sample", "data/bad", "data/real"],
            description="Folder to load. data/bad is the broken file: test must fail, publish must not run.",
        )
    },
) as dag:
    detect, load, test, publish = (
        # A detect step that finds nothing new exits with 99, which Airflow shows as "skipped".
        BashOperator(
            task_id=name,
            bash_command=STEP.format(step=name),
            env={"SOURCE": "{{ params.source }}"},
            append_env=True,
        )
        for name in ["detect", "load", "test", "publish"]
    )
    detect >> load >> test >> publish
