# Download free road photos (Wikimedia Commons) into backend\sample-photos for the sample data. No database needed.
$root = Split-Path -Parent $PSScriptRoot
$py = Join-Path $root "ml\.venv\Scripts\python.exe"
if (-not (Test-Path $py)) { Write-Host "ml\.venv is missing."; exit 1 }
Set-Location (Join-Path $root "ml")
& $py (Join-Path $root "ml\forecasting\sample_photos_download.py")
if ($LASTEXITCODE -ne 0) { Write-Host "No photos were saved. Send me backend\sample-photos-download.log" -ForegroundColor Red; exit 1 }
Write-Host ""
Write-Host "Next: run scripts\demo-history.bat (it uses these photos automatically)." -ForegroundColor Green
