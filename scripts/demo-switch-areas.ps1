# Switches the sample data from the old San Francisco projects to the new areas (Naperville, Little Rock, Fayetteville).
# 1. removes the old SF- sample projects (same delete as in the app: they disappear, nothing is erased from storage)
# 2. builds the 3 new sample projects with photos, reviews, inspections and reports (the sample users stay, same password)
# 3. fills the daily history from 1 Nov to today (scripts\demo-history.ps1)
# Usage: scripts\demo-switch-areas.bat   (about 10 to 15 minutes)
#        scripts\demo-switch-areas-start-over.bat   (if an earlier run stopped half way: removes the half-built new projects first)
param([string]$Since = "2026-11-01", [string]$AdminEmail = "adnan@codeautomation.dev", [switch]$StartOver)
$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
$log = Join-Path $root "backend\demo-switch-areas.log"
Set-Location $root
"Switch sample areas $(Get-Date), admin $AdminEmail, history from $Since" | Tee-Object -FilePath $log
docker compose up -d --wait db api 2>&1 | Tee-Object -FilePath $log -Append

if ($StartOver) {
    Write-Host "Start over: removing the half-built new sample projects" -ForegroundColor Yellow
    docker compose exec -T api python -m app.demo_data --admin-email $AdminEmail --remove-new-sample 2>&1 | Tee-Object -FilePath $log -Append
    if ($LASTEXITCODE -ne 0) { Write-Host "STOPPED while removing. Send me backend\demo-switch-areas.log" -ForegroundColor Red; exit 1 }
}

Write-Host "Step 1 of 3: remove the old sample projects (San Francisco and the first DEMO set)" -ForegroundColor Cyan
docker compose exec -T api python -m app.demo_data --admin-email $AdminEmail --remove-old-sample 2>&1 | Tee-Object -FilePath $log -Append
if ($LASTEXITCODE -ne 0) { Write-Host "STOPPED at step 1. Send me backend\demo-switch-areas.log" -ForegroundColor Red; exit 1 }

Write-Host "Step 2 of 3: build the new sample projects" -ForegroundColor Cyan
docker compose exec -T api python -m app.demo_data --admin-email $AdminEmail 2>&1 | Tee-Object -FilePath $log -Append
if ($LASTEXITCODE -ne 0) { Write-Host "STOPPED at step 2. If it says the sample projects already exist, step 2 was done before: run scripts\demo-history.bat to continue. Otherwise send me backend\demo-switch-areas.log" -ForegroundColor Red; exit 1 }

Write-Host "Step 3 of 3: fill the daily history from $Since" -ForegroundColor Cyan
& (Join-Path $PSScriptRoot "demo-history.ps1") -Since $Since
Write-Host ""
Write-Host "Done. Refresh the dashboard: the projects are now Naperville, Little Rock and Fayetteville." -ForegroundColor Green
