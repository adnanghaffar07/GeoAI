# Spreads the downloaded photos over all 14 sample projects and every day since 1 Nov, with AI suggestions and reviews.
# Safe to run again (and to stop with Ctrl+C): it counts what is already there and continues. Slow: about 8 hours for 10,000.
# Needs the storage to work (scripts\storage-check.bat) and the photos (scripts\photos-download.bat).
param([int]$Total = 10000, [string]$Since = "2026-11-01")
$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$log = Join-Path $root "backend\photos-fill.log"
"Photo fill $(Get-Date), total $Total, since $Since" | Tee-Object -FilePath $log
docker compose up -d --wait db api 2>&1 | Out-Null
docker compose exec -T api python -m app.demo_history --bulk-photos /app/sample-photos-rdd --total $Total --since $Since 2>&1 | Tee-Object -FilePath $log -Append
Write-Host ""
Write-Host "Finished or stopped. Run it again to continue. Refresh the dashboard and choose 'All time'." -ForegroundColor Green
