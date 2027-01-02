"""Save NFL data as raw files and load it into Postgres each day."""
import tomllib
from datetime import datetime, timedelta
from pathlib import Path

from airflow.providers.standard.operators.bash import BashOperator
from airflow.providers.standard.operators.python import PythonOperator
from airflow.sdk import DAG

from alerts import send_failure, send_success

# These datasets share save_dataset.py and load_dataset.py.
SHARED_DATASETS = tomllib.loads(Path("/repo/ingestion/nflverse/datasets.toml").read_text())

# These datasets have their own scripts: save_<name>.py and load_<name>.py.
OTHER_DATASETS = ["schedules"]

# Settings for every task.
TASK_DEFAULTS = {
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
    "execution_timeout": timedelta(minutes=30),
    "on_failure_callback": send_failure,
}

with DAG(
    dag_id="nfl",
    schedule="0 11 * * *",  # 11:00 UTC each day, after nflverse updates.
    start_date=datetime(2027, 1, 1),
    catchup=False,  # Do not run for past days.
    max_active_runs=1,
    max_active_tasks=1,  # Run one task at a time.
    default_args=TASK_DEFAULTS,
):
    # Runs only if every load works.
    report = PythonOperator(task_id="report_success", python_callable=send_success)

    for name in [*OTHER_DATASETS, *SHARED_DATASETS]:
        script = f"dataset.py {name}" if name in SHARED_DATASETS else f"{name}.py"
        save = BashOperator(
            task_id=f"save_{name}",
            bash_command=f"python ingestion/nflverse/save_{script}",
            cwd="/repo",
        )
        load = BashOperator(
            task_id=f"load_{name}",
            bash_command=f"python ingestion/nflverse/load_{script}",
            cwd="/repo",
        )
        save >> load >> report
