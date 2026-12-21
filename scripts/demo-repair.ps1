# Analyses the sample photos whose analysis failed (storage refused reads), then does those days' reviews and inspections.
# Needs the storage to answer reads again (run scripts\storage-check.bat first; old files may need scripts\storage-move.bat).
$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$log = Join-Path $root "backend\demo-repair.log"
"Repair analysis $(Get-Date)" | Tee-Object -FilePath $log
docker compose up -d --wait db api 2>&1 | Out-Null
docker compose exec -T api python -m app.demo_history --repair-analysis 2>&1 | Tee-Object -FilePath $log -Append
Write-Host ""
Write-Host "Send me the last lines. If it stopped on a storage problem, run it again after the fix: it continues where it stopped." -ForegroundColor Green
