#!/bin/bash
# Prepare the database, then run the API and nginx. If either stops, the container stops
# (the host restarts it). Never prints the configuration: it contains passwords.
set -euo pipefail

# Hosts hand out postgres:// addresses; SQLAlchemy needs the driver name.
DATABASE_URL="$(printf '%s' "${DATABASE_URL:?DATABASE_URL is not set}" | tr -d '[:space:]')"
case "$DATABASE_URL" in
  postgres://* | postgresql://*) DATABASE_URL="postgresql+psycopg://${DATABASE_URL#*://}" ;;
esac
export DATABASE_URL

python prepare.py
unset DEMO_PASSWORD STAFF_PASSWORD  # only needed for seeding

sed "s/__PORT__/${PORT:-10000}/" /app/nginx.conf > /tmp/nginx.conf
# One worker: exactly one automatic TAT monitor.
uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1 --proxy-headers &
nginx -c /tmp/nginx.conf -g 'daemon off;' &
trap 'kill $(jobs -p) 2>/dev/null' TERM INT
wait -n
kill $(jobs -p) 2>/dev/null || true
exit 1
