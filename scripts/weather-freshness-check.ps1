# Weather freshness check (read-only): database vs NOAA, per station, for the Arkansas areas.
$ErrorActionPreference = "Continue"   # native tools write progress to stderr; exit codes are checked instead
$root = Split-Path -Parent $PSScriptRoot
$ml = Join-Path $root "ml"
$py = Join-Path $ml ".venv\Scripts\python.exe"
$log = Join-Path $root "backend\weather-freshness-run.log"
Set-Location $root
"Weather freshness check $(Get-Date)" | Tee-Object -FilePath $log

function Say($text) { $text | Tee-Object -FilePath $log -Append }
function Stop-Run($text) { Say ""; Say "STOPPED: $text Send me backend\weather-freshness-run.log"; exit 1 }

Say "=== database: reading user and password from .env, starting the database in Docker ==="
if (-not (Test-Path ".env")) { Stop-Run "No .env file in $root." }
$envFile = @{}
Get-Content ".env" | ForEach-Object { if ($_ -match '^\s*([A-Z_]+)\s*=\s*(.*)\s*$') { $envFile[$Matches[1]] = $Matches[2].Trim('"') } }
$user = $envFile["POSTGRES_USER"]; $password = $envFile["POSTGRES_PASSWORD"]
if (-not $user -or -not $password) { Stop-Run "POSTGRES_USER or POSTGRES_PASSWORD is missing in .env." }
$env:FORECAST_DATABASE_URL = "postgresql://" + [uri]::EscapeDataString($user) + ":" + [uri]::EscapeDataString($password) + "@127.0.0.1:5432/forecast"
docker compose up -d --wait db 2>&1 | Tee-Object -FilePath $log -Append
if ($LASTEXITCODE -ne 0) { Stop-Run "Docker did not start the database. Open Docker Desktop, wait until it says 'running', then run this again." }
if (-not (Test-Path $py)) { Stop-Run "ml\.venv is missing." }
Set-Location $ml
& $py (Join-Path $ml "forecasting\weather_freshness_check.py") 2>&1 | Tee-Object -FilePath $log -Append
