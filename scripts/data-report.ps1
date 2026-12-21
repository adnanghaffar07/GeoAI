# Shows how much data is filled: photos, findings, inspections, per project, per day. Only reads.
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$out = Join-Path $root "backend\data-report.txt"
Write-Host "Data report $(Get-Date -Format 'yyyy-MM-dd HH:mm')" -ForegroundColor Cyan
Get-Content (Join-Path $PSScriptRoot "data-report.sql") -Raw | docker compose exec -T db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"' 2>&1 | Tee-Object -FilePath $out
Write-Host ""
Write-Host "Saved in backend\data-report.txt" -ForegroundColor Green
