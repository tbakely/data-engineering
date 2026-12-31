#!/bin/bash
# Restores the newest backup into a temporary database, then deletes that database.
# Does not change the main database.
# Run: docker compose exec backup bash /scripts/restore-test.sh

# Stop when a command fails, a variable is not set, or part of a pipeline fails.
set -euo pipefail

# Find the newest backup. The names contain the date, so the last one is newest.
file="$(ls -1 /backups/*.dump | sort | tail -n 1)"

# Delete the temporary database when the script ends, even if a step fails.
trap 'dropdb --if-exists restore_test' EXIT

# Start with an empty database. Delete any copy left by an earlier run.
dropdb --if-exists restore_test
createdb restore_test

# Restore the backup.
# --exit-on-error: stop at the first problem. By default, pg_restore continues.
# -d: the database to restore into.
pg_restore --exit-on-error -d restore_test "$file"

# Count the restored tables.
# -A and -t: print only the value, without borders or headings.
# -c: run this SQL.
tables="$(psql -d restore_test -Atc "select count(*) from pg_stat_user_tables")"

echo "Restore OK: $file ($tables tables)"
