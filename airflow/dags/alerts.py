"""Send Discord messages about pipeline runs."""
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

LOGS = Path("/opt/airflow/logs")
RED = 0xD92D20
GREEN = 0x12B76A


def script_output(dag_id, run_id, task_id):
    """Return the last lines that a script printed, without the code lines of an error."""
    folder = LOGS / f"dag_id={dag_id}/run_id={run_id}/task_id={task_id}"
    try:
        newest = max(folder.glob("attempt=*.log"), key=lambda file: file.stat().st_mtime)
        entries = [json.loads(line) for line in newest.read_text().splitlines()]
    except (OSError, ValueError):
        return []  # Send the message without this detail.

    lines = [entry["event"] for entry in entries if "SubprocessHook" in entry.get("logger", "")]
    lines = lines[lines.index("Output:") + 1:] if "Output:" in lines else []
    hidden = (" ", "Traceback", "Command exited")
    return [line for line in lines if line and not line.startswith(hidden)][-3:]


def send_card(title, color, text, links, started, fields=()):
    """Send one message. Does nothing if DISCORD_WEBHOOK is not set."""
    webhook = os.environ.get("DISCORD_WEBHOOK")
    if not webhook:
        print("DISCORD_WEBHOOK is not set, so no message was sent.")
        return

    seconds = (datetime.now(timezone.utc) - started).total_seconds()
    fields = {
        "Started": f"<t:{int(started.timestamp())}:f>",  # Discord uses the reader's time zone.
        "Ran for": f"{seconds:.0f} seconds",
        **dict(fields),
    }
    card = {
        "title": title,
        "color": color,
        "description": f"```\n{text[-3500:]}\n```\n" + "  |  ".join(f"[{name}]({url})" for name, url in links.items()),
        "fields": [{"name": name, "value": value, "inline": True} for name, value in fields.items()],
    }
    # Discord rejects Python's default User-Agent.
    headers = {"Content-Type": "application/json", "User-Agent": "airflow"}
    urlopen(Request(webhook, json.dumps({"embeds": [card]}).encode(), headers), timeout=30)


def run_url(ti):
    return ti.log_url.split("/tasks/")[0]


def send_failure(context):
    """Airflow calls this after the last try of a task fails."""
    ti = context["ti"]
    send_card(
        title=f"Failed: {ti.dag_id} / {ti.task_id}",
        color=RED,
        text="\n".join([*script_output(ti.dag_id, ti.run_id, ti.task_id), str(context.get("exception"))]),
        links={"Task log": ti.log_url, "Whole run": run_url(ti)},
        started=ti.start_date,
        fields={"Try": f"{ti.try_number} of {context['task'].retries + 1}", "Run": ti.run_id},
    )


def send_success(ti, dag_run, task, **_):
    """Use as the last task of a main pipeline. Lists what each task before it printed."""
    output = {task_id: script_output(ti.dag_id, ti.run_id, task_id) for task_id in sorted(task.upstream_task_ids)}
    text = "".join("\n  ".join([task_id, *lines]) + "\n" for task_id, lines in output.items() if lines)
    text += f"{sum(not lines for lines in output.values())} with nothing new"
    send_card(
        title=f"Succeeded: {ti.dag_id}",
        color=GREEN,
        text=text,
        links={"Whole run": run_url(ti)},
        started=dag_run.start_date,
        fields={"Run": ti.run_id},
    )
