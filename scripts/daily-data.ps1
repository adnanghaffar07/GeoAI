# Adds ONE full day of data to the application: 1,000+ photos spread over all 14 projects, each with AI analysis (findings),
# reviewer decisions (verified / rejected / needs a field check), planned inspections, and the older inspections moving on.
# Everything goes through the same code the application uses, so the dashboard, charts, lists and reports all show it.
# Run it once a day. Running it twice for the same day only adds what is missing. About 50 minutes for 1,000 photos.
# Usage: scripts\daily-data.bat                       (today, 1,000 photos)
#        scripts\daily-data.bat -Day 2026-12-17       (a day that was missed)
#        scripts\daily-data.bat -Total 1500           (more photos)
# It does not restart anything: the running tunnel and the live site stay up.
param([string]$Day = "", [int]$Total = 1000)
$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
if ($Day -eq "") { $Day = (Get-Date).ToString("yyyy-MM-dd") }
$log = Join-Path $root "backend\daily-data.log"
"Daily data $(Get-Date), day $Day, photos $Total" | Tee-Object -FilePath $log -Append
$photos = Join-Path $root "backend\sample-photos-rdd"
if (-not ((Test-Path $photos) -and (Get-ChildItem (Join-Path $photos "*") -Include *.jpg,*.jpeg,*.png -File -ErrorAction SilentlyContinue | Select-Object -First 1))) {
    Write-Host "The photo folder backend\sample-photos-rdd is empty or missing. Run scripts\photos-download.bat first." -ForegroundColor Red; exit 1
}
docker compose up -d --wait db api 2>&1 | Out-Null
docker compose exec -T api python -m app.demo_history --daily --day $Day --bulk-photos /app/sample-photos-rdd --total $Total 2>&1 | Tee-Object -FilePath $log -Append
Write-Host ""
Write-Host "Done for $Day. Refresh the dashboard." -ForegroundColor Green
