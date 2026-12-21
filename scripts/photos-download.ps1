# Downloads free road photos (RDD2022: United States, Czech, Japan; licence CC BY-SA 4.0) into backend\sample-photos-rdd.
# About 1.7 GB to download. Safe to run again. Usage: scripts\photos-download.bat   or   scripts\photos-download.bat -Total 10000
param([int]$Total = 10000)
$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$log = Join-Path $root "backend\photos-download.log"
"Photo download $(Get-Date), total $Total" | Tee-Object -FilePath $log
docker compose up -d --wait api 2>&1 | Out-Null
docker compose exec -T api python -m app.photo_download --total $Total 2>&1 | Tee-Object -FilePath $log -Append
$free = [math]::Round((Get-PSDrive C).Free / 1GB)
Write-Host ""
Write-Host "Free space on C: $free GB (the 10,000 photos need about 6 GB more in storage)." -ForegroundColor Green
Write-Host "Next: scripts\photos-fill.bat" -ForegroundColor Green
