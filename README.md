# Data Engineering

A working reference for data engineering. Each folder covers one part of the work.

The main project is a fantasy football data platform. It uses only free data sources.

## Contents

| Path | Purpose |
| --- | --- |
| [docs/server-setup.md](docs/server-setup.md) | Set up an old Mac as a home server |
| [infra/postgres](infra/postgres) | Postgres with a daily backup, in Docker |
| [handbook/setup-and-backups.md](handbook/setup-and-backups.md) | Why to script a setup and back up a database |
| [handbook/data-flow.md](handbook/data-flow.md) | How data moves from source to model on each platform |
| [handbook/ci-cd.md](handbook/ci-cd.md) | How to test each change automatically |

## Roadmap

Build the same pipeline on three platforms and compare them.

1. **Local:** raw files, Postgres, and dbt.
2. **Snowflake:** load the same files and run the same dbt project.
3. **Fabric:** do the same with Delta tables.
4. **Handbook:** write "Snowflake vs Fabric" from the results.

## Rules

- Add a folder only when it has working code or a finished document.
- Test each setup step before you mark it as tested.
- Do not commit passwords, keys, or employer information.
