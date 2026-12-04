#!/usr/bin/env bash
# Run ON THE SERVER, from the project folder, after the backup folder was copied there:
#   bash deploy/oracle/restore.sh ~/oracle-move-YYYYMMDD-HHMM
# It starts the database, restores both databases and the private uploads, then starts everything.
set -euo pipefail
BK="${1:?Give the backup folder, e.g. ~/oracle-move-20261202-1100}"
export COMPOSE_FILE=docker-compose.prod.yml
[ -f .env ] || { echo "No .env here. Copy it from the laptop and edit it first (see deploy/oracle/README.md)."; exit 1; }
[ -f "$BK/forecast.dump" ] && [ -f "$BK/app.dump" ] || { echo "forecast.dump or app.dump missing in $BK"; exit 1; }
set -a; . ./.env; set +a

echo "== 1/5 start the database"
docker compose up -d --wait db

echo "== 2/5 restore the forecast database"
docker compose exec -T db psql -U "$POSTGRES_USER" -d postgres -tc "SELECT 1 FROM pg_database WHERE datname='forecast'" | grep -q 1 \
  || docker compose exec -T db createdb -U "$POSTGRES_USER" forecast
docker compose exec -T db pg_restore -U "$POSTGRES_USER" -d forecast --no-owner --clean --if-exists < "$BK/forecast.dump" || echo "(pg_restore warnings above are normal when objects do not exist yet)"

echo "== 3/5 restore the app database ($POSTGRES_DB)"
docker compose exec -T db pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --no-owner --clean --if-exists < "$BK/app.dump" || echo "(pg_restore warnings above are normal)"

echo "== 4/5 start the app and copy back the private uploads"
docker compose up -d --build
if [ -d "$BK/storage" ]; then
  sleep 5
  docker compose cp "$BK/storage/." api:/data/storage/
  docker compose exec -T -u root api chown -R appuser:appuser /data/storage
fi

echo "== 5/5 checks"
sleep 10
docker compose exec -T db psql -U "$POSTGRES_USER" -d forecast -tc "SELECT count(*) AS forecast_tables FROM information_schema.tables WHERE table_schema NOT IN ('pg_catalog','information_schema')"
docker compose exec -T db psql -U "$POSTGRES_USER" -d forecast -tc "SELECT count(*) AS chicago_reports FROM chicago.pothole_reports"
curl -s http://127.0.0.1:8000/api/health && echo
echo "Public address (changes if the cloudflared container is recreated):"
docker compose logs cloudflared 2>&1 | grep -o 'https://[a-z0-9-]*\.trycloudflare\.com' | tail -1
