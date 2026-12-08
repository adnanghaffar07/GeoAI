# Adds daily history from 1 Nov 2026 to today (photos, suggestions, reviews, inspections) so the dashboard charts are full.
# Needs the sample projects (python -m app.demo_data --admin-email <your email>, run once). Safe to run again: it only adds missing days.
# Usage: scripts\demo-history.bat   or   scripts\demo-history.bat 2026-10-15
param([string]$Since = "2026-11-01")
$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
$log = Join-Path $root "backend\demo-history.log"
Set-Location $root
"Sample history $(Get-Date), from $Since" | Tee-Object -FilePath $log
docker compose up -d --wait db api 2>&1 | Tee-Object -FilePath $log -Append
$photoArgs = @()
$photoDir = Join-Path $root "backend\sample-photos"
if ((Test-Path $photoDir) -and (Get-ChildItem (Join-Path $photoDir "*") -Include *.jpg,*.jpeg,*.png -File -ErrorAction SilentlyContinue | Select-Object -First 1)) {
    $photoArgs = @("--photos", "/app/sample-photos")
    Write-Host "Using the road photos in backend\sample-photos" -ForegroundColor Green
} else { Write-Host "No photos in backend\sample-photos: using drawn road pictures." -ForegroundColor Yellow }
docker compose exec -T api python -m app.demo_history --since $Since @photoArgs 2>&1 | Tee-Object -FilePath $log -Append
if ($LASTEXITCODE -ne 0) { Write-Host ""; Write-Host "STOPPED. If it says the sample projects do not exist, run once: docker compose exec api python -m app.demo_data --admin-email adnan@codeautomation.dev" -ForegroundColor Red; Write-Host "Then send me backend\demo-history.log" ; exit 1 }
Write-Host ""
Write-Host "Done. Refresh the Overview page and choose 'All time'." -ForegroundColor Green
