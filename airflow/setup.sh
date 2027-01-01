#!/bin/bash
# Creates .env, then starts Airflow.
# Safe to run again. Run infra/postgres/setup.sh first.
# Run: bash setup.sh
set -euo pipefail
cd "$(dirname "$0")"

fail() { echo "Stopped: $*" >&2; exit 1; }

postgres_env=../infra/postgres/.env
[ -e "$postgres_env" ] || fail "Run infra/postgres/setup.sh first."

# Create the passwords and keys once. Later runs keep them.
if [ ! -e .env ]; then
  # Save to a temporary name first, so a failed run does not leave half a file.
  ( umask 077
    {
      grep '^POSTGRES_PASSWORD=' "$postgres_env"
      echo "AIRFLOW_UID=$(id -u)"
      echo "AIRFLOW_DB_PASSWORD=$(openssl rand -hex 24)"
      echo "ADMIN_PASSWORD=$(openssl rand -hex 12)"
      echo "JWT_SECRET=$(openssl rand -hex 32)"
      # Fernet needs 32 random bytes in URL-safe base64.
      echo "FERNET_KEY=$(openssl rand -base64 32 | tr '+/' '-_')"
    } > .env.partial )
  mv .env.partial .env
fi

mkdir -p ../raw
docker compose up -d --build --wait

echo "Airflow is ready: http://localhost:8080"
echo "User: admin. The password is ADMIN_PASSWORD in airflow/.env."
