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
    max_active_tasks=1,  # Run one task at a time.
):
    # Each dataset has two scripts: <name>.py and load_<name>.py.
    for name in ["schedules", "weekly_stats"]:
        save = BashOperator(
            task_id=f"save_{name}",
            bash_command=f"python ingestion/nflverse/{name}.py",
            cwd="/repo",
        )
        load = BashOperator(
            task_id=f"load_{name}",
            bash_command=f"python ingestion/nflverse/load_{name}.py",
            cwd="/repo",
        )
        save >> load
