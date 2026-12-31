#!/bin/bash
# Creates .env, starts Postgres and the daily backup, then tests a restore.
# Safe to run again. Needs bash. On Windows, run it in WSL.
# Run: bash setup.sh

# -e: stop when a command fails.
# -u: stop when a variable is not set.
# -o pipefail: a pipeline fails when any command in it fails.
set -euo pipefail

# Go to the folder that holds this script, so it works from any folder.
# $0 is the path of this script.
cd "$(dirname "$0")"

# Print a message and stop. $* is the text passed to the function.
# >&2 sends the message to the error output. Exit code 1 means failure.
fail() { echo "Stopped: $*" >&2; exit 1; }

# Check that Docker is installed and running.
# > /dev/null 2>&1 hides all output. Only success or failure matters.
# || runs the next command only if the first one fails.
docker info > /dev/null 2>&1 || fail "Docker is not installed or not running. See the README."

# Create .env only if it does not exist. -e means "exists". ! means "not".
if [ ! -e .env ]; then
  # An existing database keeps its old password, so a new one would not work.
  if docker volume inspect pgdata > /dev/null 2>&1; then fail "The database exists but .env is missing."; fi

  # Make a random password: 24 bytes, written as 48 characters.
  # $( ) stores the output of a command.
  password="$(openssl rand -hex 24)"

  # umask 077 makes new files private to your account.
  # The parentheses limit umask to this line.
  ( umask 077; echo "POSTGRES_PASSWORD=$password" > .env )
fi

# Start the containers.
# -d: run in the background.
# --wait: continue when Postgres is healthy and the backup service is running.
docker compose up -d --wait

# Wait up to 30 seconds for the first backup.
# The loop checks for a .dump file once each second and stops when it finds one.
for _ in $(seq 1 30); do
  if ls backups/*.dump > /dev/null 2>&1; then break; fi
  sleep 1
done

# Run the restore test inside the backup container.
# -T: do not open an interactive terminal.
docker compose exec -T backup bash /scripts/restore-test.sh

# The script gets here only if every step worked.
echo "Setup complete."
