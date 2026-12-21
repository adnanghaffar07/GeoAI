# Adds 11 projects (Kane County + 10 more Illinois counties) next to the first three, renames the first three and all references professionally (RPS-2026-001 ...), switches road risk on for all sample projects,
# then fills the daily history from 1 Nov to today for the new projects (days already filled are skipped).
# Usage: scripts\demo-add-counties.bat   (about 20 to 40 minutes; safe to run again)
# Road risk set-up runs afterwards in the background worker; small areas outside the tested areas are downloaded from OpenStreetMap, which may be busy (a project then shows a failed set-up: switch road risk off and on again later).
param([string]$Since = "2026-11-01", [string]$AdminEmail = "adnan@codeautomation.dev", [switch]$NoRoadRisk)
$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
$log = Join-Path $root "backend\demo-add-counties.log"
Set-Location $root
"Add county sample projects $(Get-Date), admin $AdminEmail, history from $Since" | Tee-Object -FilePath $log
docker compose up -d --wait db api worker 2>&1 | Tee-Object -FilePath $log -Append

Write-Host "Step 1 of 2: add the county sample projects" -ForegroundColor Cyan
$extra = @()
if ($NoRoadRisk) { $extra += "--no-road-risk" }
$photoDir = Join-Path $root "backend\sample-photos"
if ((Test-Path $photoDir) -and (Get-ChildItem (Join-Path $photoDir "*") -Include *.jpg,*.jpeg,*.png -File -ErrorAction SilentlyContinue | Select-Object -First 1)) {
    $extra += @("--photos", "/app/sample-photos")
    Write-Host "Using the real road photos in backend\sample-photos" -ForegroundColor Green
} else { Write-Host "No photos in backend\sample-photos: using drawn road pictures." -ForegroundColor Yellow }
docker compose exec -T api python -m app.demo_data --admin-email $AdminEmail --add-county-projects @extra 2>&1 | Tee-Object -FilePath $log -Append
if ($LASTEXITCODE -ne 0) { Write-Host "STOPPED at step 1. Send me backend\demo-add-counties.log" -ForegroundColor Red; exit 1 }

Write-Host "Step 2 of 2: fill the daily history from $Since" -ForegroundColor Cyan
& (Join-Path $PSScriptRoot "demo-history.ps1") -Since $Since
Write-Host ""
Write-Host "Done. Refresh the dashboard: 14 projects now with professional names. Road-risk set-up finishes in the background." -ForegroundColor Green
