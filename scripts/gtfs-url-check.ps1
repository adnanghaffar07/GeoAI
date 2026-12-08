# GTFS address check (read-only, no database): which Rock Region Metro address gives a real feed?
$root = Split-Path -Parent $PSScriptRoot
$py = Join-Path $root "ml\.venv\Scripts\python.exe"
if (-not (Test-Path $py)) { Write-Host "ml\.venv is missing."; exit 1 }
Set-Location (Join-Path $root "ml")
& $py (Join-Path $root "ml\forecasting\gtfs_url_check.py")
