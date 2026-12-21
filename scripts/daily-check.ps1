# Shows whether daily-data is still moving. Safe: only reads. Does not stop or restart anything.
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
Write-Host "Time now: $(Get-Date -Format HH:mm:ss)"
$sql = "select count(*) as photos_today, to_char(max(created_at) at time zone 'America/Los_Angeles','HH24:MI:SS') as last_photo_time from images where original_filename like 'field-survey-2026-12-18-%'"
docker compose exec -T db sh -c "psql -U `$POSTGRES_USER -d `$POSTGRES_DB -c `"$sql`"" 2>&1
Write-Host ""
docker stats --no-stream --format "{{.Name}}  cpu {{.CPUPerc}}  memory {{.MemUsage}}" 2>&1 | Select-String "geoinfralensai"
Write-Host ""
docker compose logs --tail 5 worker 2>&1
