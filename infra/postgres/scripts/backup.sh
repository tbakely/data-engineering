#!/bin/bash
# Backs up the database every 24 hours. Keeps the newest 7 files.
# The backup service in compose.yaml runs this script.
# compose.yaml also sets PGHOST, PGUSER, PGPASSWORD, and PGDATABASE.
# The Postgres tools read these variables to log in.

# Stop when a command fails, a variable is not set, or part of a pipeline fails.
# If the script stops, Docker starts it again.
set -euo pipefail

# Make new files private to the account that creates them.
umask 077

# Repeat until the container stops.
while true; do
  # Example: /backups/warehouse-2026-12-31.dump
  # A second backup on the same day replaces the first.
  file="/backups/$PGDATABASE-$(date +%F).dump"

  # Use a temporary name so a failed run does not replace a good backup.
  # -Fc: use the compressed Postgres format, which pg_restore reads.
  # -f: write to this file.
  pg_dump -Fc -f "$file.partial"

  # Check that pg_restore can read the file. This does not restore any data.
  pg_restore --list "$file.partial" > /dev/null

  # The backup is good. Give it the final name.
  mv "$file.partial" "$file"

  # Delete all but the newest 7 backups.
  # ls -1: list one file per line.
  # sort -r: put the newest date first.
  # tail -n +8: skip the first 7 lines and keep the rest.
  # xargs -r rm: delete the files that remain. -r: do nothing if there are none.
  ls -1 /backups/*.dump | sort -r | tail -n +8 | xargs -r rm --

  # To see this message, run: docker compose logs backup
  echo "Backup OK: $file"

  # Wait 24 hours. 86400 is the number of seconds in a day.
  sleep 86400
done
