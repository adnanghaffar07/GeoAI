# Asks the organization's own storage to write, read and delete one tiny test file and prints the exact answer (no secrets).
$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$log = Join-Path $root "backend\storage-check.log"
"Storage check $(Get-Date)" | Tee-Object -FilePath $log
docker compose up -d --wait db api 2>&1 | Out-Null
docker compose exec -T api python -m app.storage_check 2>&1 | Tee-Object -FilePath $log -Append
Write-Host ""
Write-Host "Send me what is printed above." -ForegroundColor Green
