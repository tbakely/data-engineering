# Data flow

How data moves from a source to a finished model. The steps are the same on each platform.

```
source -> raw files -> bronze tables -> dbt -> silver -> gold
```

| Layer | Purpose |
| --- | --- |
| Raw | Files as received. Never edit them. |
| Bronze | Raw data loaded into tables, with no business logic |
| Silver | Clean data with correct types and no duplicates |
| Gold | Data ready for reports and analysis |

## The same flow on each platform

| Step | Local | Fabric | Snowflake |
| --- | --- | --- | --- |
| Raw files | Folder | Lakehouse `Files` | Stage |
| Load | DuckDB script | Pipeline, notebook, or `COPY INTO` | `COPY INTO` or Snowpipe |
| Bronze tables | Postgres | Delta | Snowflake tables, or Iceberg |
| Transform | dbt | dbt, notebooks, or T-SQL | dbt or SQL |

The load step, compute, cost, and permissions change the most. Ingestion and most dbt models stay the same.

"Stage" has two meanings. In Snowflake, it is where files wait to be loaded. In dbt, staging models are the first cleanup step.

## Why keep raw files

- **You can rebuild.** Fix a model and reload without calling the source again.
- **You keep history.** A source can change or disappear.
- **A new column does not break the save step.**

Save the format you receive. If an API returns JSON, save the JSON and convert it later.

## Delta and Iceberg

Both are table formats. They add safe updates, deletes, and older versions to Parquet files. They do the same job, so you normally choose one.

Use one when:

- the data is too large or too expensive to keep in a database
- several engines need the same tables

For small data in one database, you do not need either.
