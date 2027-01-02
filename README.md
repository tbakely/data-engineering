# Data Engineering

A working reference for data engineering. Each folder covers one part of the work.

The main project is a fantasy football data platform. It uses only free data sources.

## Quick start

Run Postgres on your computer.

### Install first

| Program | Purpose | Get it |
| --- | --- | --- |
| Docker | Runs Postgres and Airflow | Mac: [OrbStack](https://orbstack.dev/download) or [Docker Desktop](https://www.docker.com/products/docker-desktop/). Windows: Docker Desktop. Linux: [Docker Engine](https://docs.docker.com/engine/install/) with the Compose plugin. |
| Git | Downloads this repository | Mac: run `xcode-select --install`. Others: [git-scm.com](https://git-scm.com/downloads) |
| Python 3.11 or later | Downloads and loads the football data | [python.org](https://www.python.org/downloads/) |
| WSL (Windows only) | Runs the setup script | [Install WSL](https://learn.microsoft.com/windows/wsl/install) |

You do not need to install Postgres. Docker downloads it.

### Run it

1. Start Docker.
2. In a terminal, run:

   ```
   git clone https://github.com/tbakely/data-engineering.git
   cd data-engineering/infra/postgres
   bash setup.sh
   ```

Result: the script prints `Setup complete.`

### Use it

Run these commands in `infra/postgres`.

| Task | Command |
| --- | --- |
| Open the database | `docker compose exec postgres psql -U postgres -d warehouse` |
| See the status | `docker compose ps` |
| Stop | `docker compose stop` |
| Start again | `docker compose start` |

To connect with another program on the same computer, use host `localhost`, port `5432`, user `postgres`, and database `warehouse`. The password is in `.env`.

To run it on a separate computer, see [docs/server-setup.md](docs/server-setup.md).

### Back up the database

This step is optional. You can build the tables again from the raw files, so backups are off.

To turn them on, add this line to `infra/postgres/.env`, then run `bash setup.sh` again:

```
COMPOSE_PROFILES=backup
```

The script then saves a backup each day, keeps the newest 7, and tests a restore.

To turn them off, run `docker compose stop backup` and remove the line.

## Get the football data

Run these commands in the top folder of the repository. On Windows, use WSL.

1. Install the Python packages in a separate environment:

   ```
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r ingestion/requirements.txt
   ```

2. Save the raw files:

   ```
   python3 ingestion/nflverse/save_schedules.py
   python3 ingestion/nflverse/save_seasons.py weekly_stats
   python3 ingestion/nflverse/save_seasons.py weekly_rosters
   ```

3. Set the database login. If Postgres is on another computer, change `localhost` and copy the password from that computer:

   ```
   export PGHOST=localhost PGUSER=postgres PGDATABASE=warehouse
   export PGPASSWORD="$(cut -d= -f2 infra/postgres/.env)"
   ```

4. Load the files into Postgres:

   ```
   python3 ingestion/nflverse/load_schedules.py
   python3 ingestion/nflverse/load_seasons.py weekly_stats
   python3 ingestion/nflverse/load_seasons.py weekly_rosters
   ```

Result: Postgres has three tables. All columns are text, except `loaded_at`. All the scripts are safe to run again.

| Table | One row for each |
| --- | --- |
| `bronze.schedules` | Game |
| `bronze.weekly_stats` | Player and game |
| `bronze.weekly_rosters` | Player and week. Seasons before 2016 have some repeated rows. |

### Add a dataset

If nflverse has one file for each season, add the dataset to [datasets.toml](ingestion/nflverse/datasets.toml). Airflow then saves and loads it each day. [Inspect the data](handbook.md#inspect-the-data) first.

## Run it every day

Airflow runs these scripts each day at 11:00 UTC. It uses about 1 GB of memory.

1. Complete the [Quick start](#quick-start).
2. In the top folder of the repository, run:

   ```
   bash airflow/setup.sh
   ```

3. Open http://localhost:8080. The user is `admin`. The password is `ADMIN_PASSWORD` in `airflow/.env`.
4. Open the `nfl` DAG and select **Trigger** to run it now.

Result: all tasks are green.

### Get messages in Discord

This step is optional. Airflow can send a message when a task fails and when the full run succeeds.

1. In Discord, open the channel settings. Select **Integrations** > **Webhooks** > **New Webhook**, and copy the URL.
2. Add these lines to `airflow/.env`. Keep the webhook private, because anyone who has it can post in the channel.

   ```
   DISCORD_WEBHOOK=<webhook URL>
   AIRFLOW_URL=<address of your Airflow website>
   ```

   `AIRFLOW_URL` sets the links in the messages. Without it, they use `http://localhost:8080`.

3. Run `bash airflow/setup.sh` again.

## Contents

| Path | Purpose |
| --- | --- |
| [docs/server-setup.md](docs/server-setup.md) | Set up an old Mac as a home server |
| [infra/postgres](infra/postgres) | Postgres in Docker, with an optional daily backup |
| [ingestion/nflverse](ingestion/nflverse) | Save NFL data as raw files and load it into Postgres |
| [airflow](airflow) | Run the scripts each day |
| [handbook.md](handbook.md) | Reference guide: data flow, new data sources, keys, changing dimensions, data quality, setup scripts, backups, schedulers, CI/CD, access, and work tracking |

## Roadmap

Build the same pipeline on three platforms and compare them.

1. **Local:** raw files, Postgres, and dbt.
2. **Snowflake:** load the same files and run the same dbt project.
3. **Fabric:** do the same with Delta tables.
4. **Handbook:** add a "Snowflake vs Fabric" section from the results.

## Rules

- Link each pull request to an issue.
- Add a folder only when it has working code or a finished document.
- Test each setup step before you mark it as tested.
- Do not commit passwords, keys, or employer information.

## Data credit

NFL data comes from [nflverse](https://github.com/nflverse/nflverse-data), under the [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) license.
