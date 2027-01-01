"""Save NFL data as raw files and load it into Postgres each day."""
from datetime import datetime

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

with DAG(
    dag_id="nfl",
    schedule="0 11 * * *",  # 11:00 UTC each day, after nflverse updates.
    start_date=datetime(2027, 1, 1),
    catchup=False,  # Do not run for past days.
    max_active_runs=1,
):
    save_schedules = BashOperator(
        task_id="save_schedules",
        bash_command="python ingestion/nflverse/schedules.py",
        cwd="/repo",
    )
    load_schedules = BashOperator(
        task_id="load_schedules",
        bash_command="python ingestion/nflverse/load_schedules.py",
        cwd="/repo",
    )

    save_schedules >> load_schedules
