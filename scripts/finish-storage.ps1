# One go: (1) copy the old files from Backblaze to this computer, (2) delete the copied files from Backblaze,
# (3) analyse the photos that have no analysis yet (and do their reviews), (4) show what is left.
# Asks for the Backblaze key ID and application key once, hidden (never saved).
# If Backblaze's daily read cap stops the copy (HTTP 403), run this again after the reset (4 pm LA time): it continues.
param([int]$Limit = 0)
$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
Write-Host "STEP 1-2 of 3: copy from Backblaze, then empty what was copied" -ForegroundColor Cyan
& (Join-Path $PSScriptRoot "storage-move.ps1") -Finish -EmptyOld -Limit $Limit
if ($LASTEXITCODE -eq 1) { Write-Host "Stopped: no key was entered." -ForegroundColor Red; exit 1 }
Write-Host ""
Write-Host "STEP 3 of 3: analyse the photos without analysis" -ForegroundColor Cyan
& (Join-Path $PSScriptRoot "demo-repair.ps1")
Write-Host ""
Write-Host "WHERE THINGS STAND" -ForegroundColor Cyan
docker compose exec -T api python -m app.storage_move --org "Code Automation" 2>&1
docker ps -a --format "table {{.Names}}\t{{.Status}}" 2>&1
Write-Host ""
Write-Host "Send me everything printed above. If 'only in the old storage' is above 0, run this again after 4 pm LA time." -ForegroundColor Green
