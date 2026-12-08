# Little Rock Level 1 addition: bus routes (Rock Region Metro GTFS feed).
# Steps: database, tests, download both, load, Level 1 report. Stops at the first step that fails.
# Log: backend\little-rock-level1.log. Safe to run again.
$ErrorActionPreference = "Continue"   # native tools write progress to stderr; exit codes are checked instead
$root = Split-Path -Parent $PSScriptRoot
$ml = Join-Path $root "ml"
$py = Join-Path $ml ".venv\Scripts\python.exe"
$log = Join-Path $root "backend\little-rock-level1.log"
Set-Location $root
"Little Rock Level 1 run $(Get-Date)" | Tee-Object -FilePath $log

function Say($text) { $text | Tee-Object -FilePath $log -Append }
function Stop-Run($text) { Say ""; Say "STOPPED: $text Send me backend\little-rock-level1.log"; exit 1 }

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

function Step($title, $stepArgs) {
    Say ""
    Say "=== $title ==="
    & $py @stepArgs 2>&1 | Tee-Object -FilePath $log -Append
    if ($LASTEXITCODE -ne 0) { Stop-Run "'$title' failed (exit code $LASTEXITCODE)." }
}

Step "1 of 5: tests (no database needed)" @("-m", "pytest", "tests/test_forecast_gtfs.py", "tests/test_forecast_live.py", "tests/test_forecast_areas.py", "tests/test_forecast_download.py", "-q")
Step "2 of 5: download the bus routes" @("-m", "forecasting.run", "--area", "little_rock", "download", "--only", "bus_routes", "--force")
Step "3 of 5: load into the database" @("-m", "forecasting.run", "--area", "little_rock", "load")
Step "4 of 5: Level 1 risk factors" @("-m", "forecasting.run", "--area", "little_rock", "level1")
Say ""
Say "=== 6 of 5: done ==="
Say "All steps finished. Open ml\forecasting\reports\little_rock\level1-risk-factors.md: look for the bus routes line."
