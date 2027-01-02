# Data engineering handbook

Short answers on data engineering topics. Select a link to go to a section.

## Contents

- [Data flow](#data-flow)
  - [The same flow on each platform](#the-same-flow-on-each-platform)
  - [Why keep raw files](#why-keep-raw-files)
  - [Rules for raw files](#rules-for-raw-files)
  - [Data types and staging](#data-types-and-staging)
  - [Delta and Iceberg](#delta-and-iceberg)
- [New data sources](#new-data-sources)
  - [Questions to ask first](#questions-to-ask-first)
  - [Inspect the data](#inspect-the-data)
  - [Choose how to load it](#choose-how-to-load-it)
  - [Process only what changed](#process-only-what-changed)
  - [Use a config file for similar datasets](#use-a-config-file-for-similar-datasets)
  - [Incremental and inception to date](#incremental-and-inception-to-date)
  - [Example: NFL weekly stats](#example-nfl-weekly-stats)
- [Keys](#keys)
  - [Choose a key](#choose-a-key)
  - [Keys in each layer](#keys-in-each-layer)
- [Slowly changing dimensions](#slowly-changing-dimensions)
  - [Why it matters](#why-it-matters)
  - [The types](#the-types)
  - [What Type 2 looks like](#what-type-2-looks-like)
  - [What happens on each load](#what-happens-on-each-load)
  - [Build Type 2 when the source has history](#build-type-2-when-the-source-has-history)
  - [Build Type 2 when the source has only current values](#build-type-2-when-the-source-has-only-current-values)
  - [Join facts to Type 2](#join-facts-to-type-2)
  - [Common mistakes](#common-mistakes)
  - [On other platforms](#on-other-platforms)
- [Data quality](#data-quality)
  - [Check before you replace](#check-before-you-replace)
  - [Rules to start with](#rules-to-start-with)
- [Setup scripts and backups](#setup-scripts-and-backups)
  - [Why use a setup script](#why-use-a-setup-script)
  - [What makes a setup script reliable](#what-makes-a-setup-script-reliable)
  - [Why back up](#why-back-up)
  - [Back up or rebuild](#back-up-or-rebuild)
  - [What makes a backup reliable](#what-makes-a-backup-reliable)
  - [Two questions to ask about any backup](#two-questions-to-ask-about-any-backup)
- [Schedulers](#schedulers)
  - [How we run Airflow](#how-we-run-airflow)
  - [Alerts](#alerts)
  - [Ways to start a pipeline](#ways-to-start-a-pipeline)
  - [Choosing a scheduler for a client](#choosing-a-scheduler-for-a-client)
- [CI/CD](#cicd)
  - [CI/CD terms](#cicd-terms)
  - [Why use CI](#why-use-ci)
  - [How it works here](#how-it-works-here)
  - [What it does not test](#what-it-does-not-test)
- [Private or public access](#private-or-public-access)
  - [Which one to use](#which-one-to-use)
- [Settings and shared code](#settings-and-shared-code)
  - [Where a setting goes](#where-a-setting-goes)
  - [When to share code](#when-to-share-code)
- [Track work](#track-work)
  - [Azure DevOps and GitHub terms](#azure-devops-and-github-terms)
  - [Board or sprint](#board-or-sprint)
  - [How we track work here](#how-we-track-work-here)

## Data flow

How data moves from a source to a finished model. The steps are the same on each platform.

```
source -> raw files -> bronze tables -> dbt -> silver -> gold
```

| Layer | Purpose |
| --- | --- |
| Raw | Files as received. Never edit them. |
| Bronze | Raw data loaded into tables as text, with no business logic |
| Silver | Clean data with correct types and no duplicates |
| Gold | Data ready for reports and analysis |

### The same flow on each platform

| Step | Local | Fabric | Snowflake |
| --- | --- | --- | --- |
| Raw files | Folder | Lakehouse `Files` | Stage |
| Load | DuckDB script | Pipeline, notebook, or `COPY INTO` | `COPY INTO` or Snowpipe |
| Bronze tables | Postgres | Delta | Snowflake tables, or Iceberg |
| Transform | dbt | dbt, notebooks, or T-SQL | dbt or SQL |

The load step, compute, cost, and permissions change the most. Ingestion and most dbt models stay the same.

"Stage" has two meanings. In Snowflake, it is where files wait to be loaded. In dbt, staging models are the first cleanup step.

### Why keep raw files

- **You can rebuild.** Fix a model and reload without calling the source again.
- **You keep history.** A source can change or disappear.
- **A new column does not break the save step.**

Save the format you receive. If an API returns JSON, save the JSON and convert it later.

### Rules for raw files

Example: [save_schedules.py](ingestion/nflverse/save_schedules.py).

| Rule | Why |
| --- | --- |
| Do not change the data | You can always compare a table with what you received |
| Put each load in a dated folder, such as `load_date=2026-12-31` | You know when each row arrived. DuckDB and Spark read the date from the folder name. |
| Replace the file if you run again on the same day | A second run does not create duplicates |
| Download to a temporary name, then rename | A failed download does not replace a good file |
| Keep raw files out of git | Git is for code. Data files make it large and slow. |

Fix problems in silver, not in raw. For example, nflverse stores the game date as text, so the silver model changes it to a date.

### Data types and staging

Load every bronze column as text. Set the types in the next step.

| Layer | Types |
| --- | --- |
| Raw | As received |
| Bronze | Text. A load does not stop because a type changed, and no value is rounded or lost. |
| Silver (staging) | You choose the type of each column that you use |

CSV and Excel files have no types, so a tool must guess. A guess can change the policy number `00123` to `123`. A date such as `01/02/2026` can be January 2 or February 1. Load them as text and decide yourself.

A **staging model** is the first part of silver. Make one for each source table. It selects columns, renames them, sets types, cleans values, and removes duplicates:

```sql
select
    player_id,
    game_id,
    season::int as season,
    rushing_yards::int as rushing_yards
from bronze.weekly_stats
```

If some values do not fit the type, choose what to do. This example makes them empty:

```sql
case
    when pg_input_is_valid(jersey_number, 'integer') then jersey_number::int
end as jersey_number
```

Snowflake has `try_to_number`, and Fabric has `try_cast`. Count the values that became empty. A few can be normal. Many mean that the source changed.

In a text column, `9` sorts after `10`, and `55` is not equal to `55.0`. Convert the column before you sort, add, join, or compare. In Postgres, text such as `55.0` needs two steps: `play_id::numeric::int`.

### Delta and Iceberg

Both are table formats. They add safe updates, deletes, and older versions to Parquet files. They do the same job, so you normally choose one.

Use one when:

- the data is too large or too expensive to keep in a database
- several engines need the same tables

For small data in one database, you do not need either.

[Back to contents](#contents)

## New data sources

How to inspect a new source and decide how to load it.

### Questions to ask first

1. Is each file everything, or only what is new?
2. Are the amounts for one period, or running totals?
3. What makes a row unique?
4. Can old rows change? How will we know?
5. Are deleted rows marked, or do they disappear?
6. What happens if a file is late, missing, or sent twice?

Ask the owner of the data. Then check the answers with the steps below.

### Inspect the data

These examples use NFL weekly player stats and DuckDB. Replace the file and column names with yours.

**1. See what is in it.**

```sql
summarize select * from 'stats.parquet';
```

This shows the type, lowest and highest value, and percentage of empty values for each column.

**2. Find what one row means.** This is the **grain**. Guess the key, then count it:

```sql
select
    count(*) as total_rows,
    count(distinct (player_id, game_id)) as unique_keys
from 'stats.parquet';
```

If the numbers are equal, the key is correct. If not, look at the duplicates before you continue.

**3. Look for empty keys.** A row with an empty key cannot join to anything.

```sql
select count(*) from 'stats.parquet'
where player_id is null or game_id is null;
```

**4. Find what each file covers.** Compare files from different days. If a new file still has the old periods, it is a full file.

```sql
select season, min(week), max(week), count(*)
from 'stats.parquet'
group by season;
```

**5. Check for running totals.** Look at one player, or one claim, over time. An amount that almost never goes down is probably a running total.

```sql
select week, rushing_yards from 'stats.parquet'
where player_id = '<one player>'
order by week;
```

**6. Find rows that changed.** Keep two copies from different days:

```sql
select * from 'new.parquet'
except
select * from 'old.parquet';
```

**7. Compare the columns** in old and new files. A renamed column or a new type can cause wrong results later.

```sql
select name, string_agg(distinct type, ', ') as types
from parquet_schema('season=*/data.parquet')
group by name
having count(distinct type) > 1;
```

In the NFL rosters, jersey numbers were text until 2015 because of values such as `69B`. Now they are whole numbers. See [Data types and staging](#data-types-and-staging).

**8. Explain the duplicates.** Find which columns differ between the repeated rows, then follow one example over time. Continue until you can explain every one.

```sql
select player_id, week, count(*), count(distinct team), count(distinct status)
from 'rosters.parquet'
group by player_id, week
having count(*) > 1;
```

If the meaning of a code is not clear, do not use it in your logic.

### Choose how to load it

| What you found | Load |
| --- | --- |
| Full file, small | Replace the whole table |
| Full file for each period, such as a season | Replace only that period |
| Only new rows | Add the rows. Record which files you loaded, so that you do not load one twice. |
| New and changed rows | Match on the key. Update the rows that exist and add the others (`MERGE`). |
| Running totals at a date | Save each file as a snapshot with its date |
| Old values disappear, and you need them | Keep history. See [Slowly changing dimensions](#slowly-changing-dimensions). |

Each of these must give the same result if you run it twice.

### Process only what changed

Example files: [save_dataset.py](ingestion/nflverse/save_dataset.py) and [load_dataset.py](ingestion/nflverse/load_dataset.py).

Compare the time the source changed with the time of your last copy. Use the same rule for the download and the load:

| Case | Action |
| --- | --- |
| You do not have it | Process it |
| The source is newer than your copy | Process it again |
| Your copy is newer | Skip it |

With this rule, a pipeline repairs itself. If a file or a season is missing, the next run replaces it.

| Where to record the time | Use it when |
| --- | --- |
| The saved time of the file | You have one computer. A copied file can have the wrong time. |
| A column in the table, such as `loaded_at` | You replace data in parts, such as seasons |
| A separate table that lists each load | You have many sources, or need a record of every load |

### Use a config file for similar datasets

Example file: [datasets.toml](ingestion/nflverse/datasets.toml).

If several datasets load in the same way, write one script and keep the differences in a config file. To add a dataset, you add a few lines and no new code. This is called **config-driven** or **metadata-driven** ingestion.

Write the first dataset without a config file. Add the config file when a second or third dataset shows you which settings differ.

### Incremental and inception to date

Insurance and finance data often arrives in one of two forms. **Incremental** has the amount for one period. **Inception to date (ITD)** has the running total since the start.

Payments on one claim:

| Month | Incremental | ITD |
| --- | --- | --- |
| January | 100 | 100 |
| February | 50 | 150 |
| March | no row | 150 |
| April | -20 | 130 |

| | Incremental | ITD |
| --- | --- | --- |
| A missing file | Totals are wrong until you load it | The next file has the correct total |
| The same file twice | Amounts count twice, unless you prevent it | Replace the snapshot for that date |
| Common mistake | Loading a file twice | Adding the months together |

To get a running total from incremental amounts:

```sql
sum(amount) over (partition by claim_id order by month) as itd_amount
```

To get the amount for each period from ITD:

```sql
itd_amount - lag(itd_amount, 1, 0) over (partition by claim_id order by month) as amount
```

If a month is missing, the next amount covers both months.

### Example: NFL weekly stats

| Question | Result |
| --- | --- |
| What does one row mean? | One player in one game. 492,303 rows and 492,303 unique keys, 1999 to 2026. |
| Empty keys? | None in 2026 |
| What does a file cover? | One full season |
| Running totals? | No. Each row is for one game. |
| Same columns in each file? | Yes, 150 columns in all 28 files |
| Do old files change? | Yes. 18 past seasons had a new file on January 1, 2027. |
| **Decision** | **Replace a season when its file changes** |

[Back to contents](#contents)

## Keys

A key identifies one row. To find it, complete this sentence: "one row for each ___".

| Type | What it is | Example |
| --- | --- | --- |
| Natural | An ID from the source | `game_id` |
| Composite | Two or more columns together | `player_id` and `game_id` |
| Surrogate | An ID that you create | `player_key` |

### Choose a key

| Table | One row for each | Key |
| --- | --- | --- |
| Games | Game | `game_id` |
| Weekly stats | Player and game | Composite: `player_id` and `game_id` |
| Monthly ITD claims | Claim and month | Composite: `claim_id` and the snapshot date |
| Players with team history | Player and period on a team | Surrogate, because a player has several rows |

- Do not join on names. In the NFL data, 203 names belong to more than one player.
- A week number is not unique, because each season has a week 1.

You can turn a composite key into one column. It is easier to test and join:

```sql
md5(player_id || '|' || game_id) as player_game_key
```

If one of the columns is empty, the result is empty. Check for empty keys first.

### Keys in each layer

| Layer | What to do |
| --- | --- |
| Bronze | Keep the data as received, with any duplicates |
| Silver | Remove duplicates. Test that the key is unique and not empty. |
| Gold | Create surrogate keys for dimensions, and connect facts to them |

Snowflake and Fabric let you declare a primary key on a standard table, but they do not stop duplicates. Test the key yourself.

[Back to contents](#contents)

## Slowly changing dimensions

How to handle a value that changes over time, such as a player's team or a customer's address.

A **dimension** describes a thing: a player, a team, a customer. A **fact** records an event: a game, a sale. When a dimension changes, decide whether old facts keep the old value.

### Why it matters

Marvin Harrison Jr. moved from Arizona to Houston before week 6 of 2026. Points by team for that season, through week 16:

| Method | Arizona | Houston |
| --- | --- | --- |
| Overwrite the team | 0 | 105.8 |
| Keep history | 19.5 | 86.3 |

Overwriting gives Houston points that he scored for Arizona. For all players that season, it puts 400 of 16,610 player-weeks on the wrong team.

### The types

| Type | What it does | Use it when |
| --- | --- | --- |
| 0 | Never changes the value | The first value is the correct one, such as a draft year |
| 1 | Overwrites the value | History does not matter, such as a corrected spelling |
| 2 | Adds a new row for each change | Reports need the value at that time |
| 3 | Adds a column for the previous value | You need only the last change |

Types 1 and 2 are the most common. One table can use both: Type 2 for team, and Type 1 for a name correction.

### What Type 2 looks like

| player_name | team | valid_from | valid_to |
| --- | --- | --- | --- |
| Marvin Harrison Jr. | ARI | 1 | 6 |
| Marvin Harrison Jr. | HOU | 6 | null |

- `valid_from` is included. `valid_to` is not. This way, ranges do not overlap.
- A null `valid_to` marks the current row.

This example uses week numbers in one season. Most tables use dates.

### What happens on each load

`load_date` shows when we received the data. `valid_from` and `valid_to` show when the value was true.

| Layer | On each load | Keeps history |
| --- | --- | --- |
| Raw | Adds a dated folder | Yes, every file received |
| Bronze | Overwrites with the newest file | Only what is in that file |
| Type 2 dimension | Closes the old row and adds a new one when a value changes | Yes, one row for each period |

The way to build Type 2 depends on the source:

| The source has | Build Type 2 by |
| --- | --- |
| Full history, such as weekly rosters | Rebuilding from all rows |
| Only current values, such as a customer table | Comparing each load with the last one |

### Build Type 2 when the source has history

Weekly rosters list each player's team every week. Keep the rows where the team changed:

```sql
with changes as (
    select
        player_id, player_name, team, week,
        lag(team) over (partition by player_id order by week) as previous_team
    from weekly_rosters
)
select
    player_id, player_name, team,
    week as valid_from,
    lead(week) over (partition by player_id order by week) as valid_to
from changes
where previous_team is distinct from team
```

### Build Type 2 when the source has only current values

A dbt snapshot compares the table with its last run and adds a row for each change:

```yaml
snapshots:
  - name: players_history
    relation: source('bronze', 'players')
    config:
      unique_key: player_id
      strategy: check
      check_cols: [team]
```

Run it on a schedule with `dbt snapshot`. Know these limits:

- It misses changes that happen and change back between runs.
- It records when dbt saw the change, not when the change happened.
- You cannot rebuild it from the source. Back up the table, or keep dated raw files.

### Join facts to Type 2

Match the key and the date:

```sql
select f.week, p.team, f.points
from fct_player_week as f
join dim_player as p
    on f.player_id = p.player_id
    and f.week >= p.valid_from
    and (f.week < p.valid_to or p.valid_to is null)
```

Many warehouses give each row its own ID, called a **surrogate key**, and store it in the fact table. Then the join uses one column.

### Common mistakes

| Mistake | Result | Test for it |
| --- | --- | --- |
| Joining only on the player ID | Duplicate facts | The row count is the same before and after the join |
| Overlapping ranges | Duplicate facts | Only one row matches each player and week |
| Two current rows | Wrong current value | One null `valid_to` for each player |
| Type 2 on a value that changes daily | A very large table | Put that value in a fact table |

### On other platforms

The idea is the same everywhere. dbt snapshots also work on Snowflake and Fabric. Without dbt, teams usually write a `MERGE` statement that closes the old row and adds the new one.

[Back to contents](#contents)

## Data quality

How to keep bad data out of the warehouse. We plan to build this. See [#34](https://github.com/tbakely/data-engineering/issues/34) and [#35](https://github.com/tbakely/data-engineering/issues/35).

| | Question | Result |
| --- | --- | --- |
| Check | Is this load normal? | Stop or warn |
| Quarantine | Can we use this row? | Set the row aside and load the others |
| Monitor | Does the pipeline still run as usual? | Alert |

### Check before you replace

Check new data before it replaces the old data. If you check later, a report can already use the bad data.

```
download -> check -> replace the old rows
              |
              fails -> keep the old rows and send an alert
```

### Rules to start with

| Rule | Level |
| --- | --- |
| Far fewer rows than the last load | Stop |
| Empty or duplicate keys | Stop, or quarantine if there are only a few |
| Many more empty values than last time | Warn |
| A value outside its normal range | Warn |
| The totals do not match the totals from the sender | Stop |

- Base the limits on real past data. If a limit is too strict, people ignore the alerts.
- Set a limit for quarantine too. If many rows are bad, stop the load.
- For each quarantined row, record the reason, the source file, and the time.

[Back to contents](#contents)

## Setup scripts and backups

Why to script a setup, why to back up a database, and what makes each one reliable.

Example files: [infra/postgres](infra/postgres).

### Why use a setup script

A setup script is a record of how a system was built.

- **You can rebuild.** If the server fails, run the script on a new one.
- **You get the same result each time.** Manual steps are easy to skip or change.
- **Others can review it.** A script in git shows what changed, when, and who changed it.

Tools such as Terraform apply the same idea to cloud platforms.

### What makes a setup script reliable

| Practice | Why it helps | In `setup.sh` |
| --- | --- | --- |
| Stop on the first error | Later steps do not run on a broken setup | `set -euo pipefail` |
| Check requirements first | You find problems before anything changes | Checks Docker and looks for an existing database |
| Make it safe to run again | You can fix a problem and run it again | Keeps `.env` if it exists |
| Keep secrets out of code | Passwords do not get into git | Writes the password to `.env` |
| Test the result | "It ran" does not mean "it works" | Waits until Postgres is healthy, and tests a restore if backups are on |
| Test on a clean computer | You find problems that your own computer hides | Tested in a new Ubuntu VM |

A script that is safe to run again is called **idempotent**. The same rule applies to pipelines: a second run must not create duplicate data.

### Why back up

A Docker volume keeps data when a container is deleted. It does not protect you from:

- a failed disk
- a wrong `DROP` or `DELETE`
- a deleted volume

A backup lets you go back to an earlier copy.

### Back up or rebuild

If you can build a table again, you do not need a backup of it. Protect the source data instead.

| Data | Protect it by |
| --- | --- |
| Raw files | Keeping a copy on another computer or in cloud storage |
| Bronze, silver, and gold | Building them again from the raw files |
| History that the source does not keep, such as a dbt snapshot | **A backup**, because you cannot build it again |
| Data that people enter by hand | **A backup** |

Test the rebuild, as you would test a restore. Time it, because that is how long a recovery takes.

In this project, database backups are off. To turn them on, see the [README](README.md#back-up-the-database).

### What makes a backup reliable

| Practice | Why it helps | In our files |
| --- | --- | --- |
| Schedule it | It does not depend on memory | The `backup` container runs it every 24 hours |
| Write to a temporary file, then rename it | A failed run does not replace a good backup | `backup.sh` writes `.partial` first |
| Check the file | You find an unreadable file early | `pg_restore --list` |
| Test a restore | It proves you can get the data back | `setup.sh` does this each time it runs, if backups are on |
| Keep more than one | You may find a problem days later | Keeps the newest 7 |
| Keep a copy on another computer | One failed disk does not delete everything | **Not done** |
| Send an alert on failure | You know when backups stop | **Not done** |

### Two questions to ask about any backup

- **How much data can we lose?** This is the recovery point objective (RPO). With daily backups, it is about 24 hours.
- **How long can a restore take?** This is the recovery time objective (RTO). Time a real restore to see if you can meet it.

The answers set the backup schedule and the cost.

### Where this helps at work

- **Design reviews:** ask for the RPO, the RTO, and the date of the last restore test.
- **Pipelines:** use the same practices. Stop on errors, make runs idempotent, and check the output.
- **Managed platforms:** find out what the platform recovers, for how long, and what you must do yourself.

[Back to contents](#contents)

## Schedulers

A scheduler runs jobs in the right order, at the right time, and shows what failed.

### How we run Airflow

Example files: [airflow](airflow).

```
airflow-db       stores Airflow's own records
api-server       the website and API
scheduler        decides what to run, and runs it
dag-processor    reads the DAG files
```

| Choice | Why |
| --- | --- |
| Airflow has its own database | A problem in one database does not stop the other |
| The DAG only runs scripts from `ingestion/` | You can run and test the scripts without Airflow |
| Only the scheduler has the data warehouse password | The website cannot reach the data |
| A task runs only if the task before it works | A failed download does not change the tables |

### Alerts

Example file: [alerts.py](airflow/dags/alerts.py).

| Message | Sent when | How many |
| --- | --- | --- |
| Failed | A task fails its last try | One for each failed task |
| Succeeded | Every load in a main pipeline works | One for each run |

Rules we follow:

- **Try again first.** Most download errors are temporary. Send a message only after the last try.
- **Show the reason.** Include the error, the start time, the number of tries, and a link to the log.
- **Keep success messages short.** Send one for each main pipeline, not for each task. If the message does not arrive, something is wrong.
- **Set a time limit.** A task that hangs does not fail, so it does not send an alert.
- **Cause a failure on purpose** to test the alert.

An alert cannot tell you that the server is off. For that, another system must expect a signal and warn you when it does not arrive.

### Ways to start a pipeline

| | Starts when | Use it when |
| --- | --- | --- |
| Schedule | The clock says so | Data is daily, or you do not control the source |
| Sensor | A regular check finds something new | A file arrives at a different time each day |
| Event | The source sends a signal, such as "new file" | Data is needed in minutes |

We use a schedule. The script then asks the source what changed. Keep this check with events too, because an event can be missed or sent twice.

### Choosing a scheduler for a client

| Situation | Use |
| --- | --- |
| All the work is in Fabric or Snowflake | The scheduler in that platform |
| The work covers several systems | Managed Airflow, such as Astronomer, AWS MWAA, or Google Cloud Composer |
| Data cannot leave the client's servers | Self-hosted Airflow with its own database |

Managed Airflow has a monthly cost. In return, the client does not have to handle upgrades, security fixes, and failures. Ask who will look after the system when your work ends.

[Back to contents](#contents)

## CI/CD

How to test each change automatically before it reaches the main branch.

Example file: [test-setup.yml](.github/workflows/test-setup.yml).

### CI/CD terms

| Term | Meaning |
| --- | --- |
| Continuous integration (CI) | Test each change automatically |
| Continuous delivery or deployment (CD) | Release each tested change automatically. With delivery, a person approves the release. |
| Pull request (PR) | A request to merge a branch into `main` |
| Workflow | A file that tells GitHub what to run and when |
| Runner | The computer that runs the workflow |

This repository uses CI only. We update the server by hand, because one server does not need automatic releases.

### Why use CI

- **It tests on a clean computer.** It finds steps that work only because of something already installed on yours.
- **It runs every time.** It does not depend on memory.
- **It finds problems before the merge.** A problem is easier to fix while the change is small.
- **It proves the guide works.** The test uses the same script that a new user runs.

### How it works here

1. You open a PR or push to its branch.
2. GitHub starts a new Linux VM.
3. The VM clones the repository and runs `setup.sh`.
4. The VM turns on backups and runs `setup.sh` again. This tests a restore and checks that the password did not change.
5. The VM starts Airflow and checks that each DAG file loads.
6. The PR shows pass or fail. GitHub deletes the VM.

If a command returns an exit code other than 0, the step fails. This is why scripts must stop on errors.

### What it does not test

- macOS steps, such as sleep settings and Tailscale
- a full run of the pipeline. It checks only that each DAG file loads.
- Windows
- your real data

A pass means "the tested steps work". It does not mean "nothing is wrong".

### Where this helps at work

- **dbt:** build and test the changed models on each PR.
- **Pipelines:** run the code on a small sample before it uses real data.
- **Fabric and Snowflake:** test changes in a development workspace or database, then release the same code to production.

[Back to contents](#contents)

## Private or public access

How to reach a service that runs on your own server.

- **Private network (Tailscale):** connects your own devices, wherever they are. Nothing is public.
- **Public tunnel (Cloudflare Tunnel):** gives a service a web address that anyone can open, unless you add a login.

Neither one needs an open port on your router.

### Which one to use

| Service | Use | Why |
| --- | --- | --- |
| Database or SSH | Private | Strangers must not reach the login |
| Dashboard you are building | Private | Only you need it |
| Dashboard for specific people | Public, with a login | They need only a browser |
| Portfolio dashboard | Public | Anyone can open it |

Start private. Make a service public only when someone else needs it.

At work, the same choice appears as private endpoints or a VPN compared with a public endpoint.

[Back to contents](#contents)

## Settings and shared code

### Where a setting goes

| Setting | Put it in |
| --- | --- |
| A list or value that one file uses | A named constant at the top of the file |
| A list that several files use, or items with their own settings | A config file |
| A password, or a value that changes between computers | `.env` or environment variables |
| A value that people change without a code change | A database table |

Environment variables let the same code run in different places. For example, only the host changes here:

| Where the script runs | `PGHOST` |
| --- | --- |
| In a container on the same Docker network | The name of the service, such as `postgres` |
| On the server | `localhost` |
| On another computer, through Tailscale | The name of the server |

### When to share code

Ask: "If this rule changes, must I change each copy?" If yes, put it in one place. If two pieces of code only look the same, keep them separate.

Example: [common.py](ingestion/nflverse/common.py) holds the steps that protect good data, because they must work the same way for each dataset.

[Back to contents](#contents)

## Track work

How to connect each code change to the reason for it.

A linked ticket answers "why did we change this?" months later. The code shows only what changed.

### Azure DevOps and GitHub terms

| Azure DevOps | GitHub |
| --- | --- |
| Work item | Issue |
| Epic or feature | Issue with sub-issues |
| User story, bug, or task | Issue with a label |
| Board | Project, board view |
| Sprint | Iteration field in a Project |
| Link a work item to a PR | `Closes #12` in the PR description |

### Board or sprint

- **Board:** shows the status of work. It has no end date.
- **Sprint:** a fixed period, often two weeks, with a set of work to finish.

A team can use a board without sprints. Sprints help when several people plan together or must agree on dates.

### How we track work here

1. Create an issue with a label: `epic`, `story`, or `bug`.
2. Write "Done when" in the issue, so it is clear when the work is complete.
3. Create a branch and open a PR with `Closes #<issue number>`.
4. Merge the PR. GitHub closes the issue and moves it to Done.

[Back to contents](#contents)
