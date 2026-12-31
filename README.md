# Data Engineering

A working reference for data engineering. Each folder covers one part of the work.

The main project is a fantasy football data platform. It uses only free data sources.

## Contents

| Path | Purpose |
| --- | --- |
| [docs/server-setup.md](docs/server-setup.md) | Set up an old Mac as a home server |
| [infra/postgres](infra/postgres) | Postgres with a daily backup, in Docker |
| [handbook.md](handbook.md) | Reference guide: data flow, setup scripts, backups, CI/CD, and work tracking |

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
