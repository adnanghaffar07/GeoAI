# Database size check (read-only): how big the databases, tables, Docker volumes and AI model files are.
$ErrorActionPreference = "Continue"   # native tools write progress to stderr; exit codes are checked instead
$root = Split-Path -Parent $PSScriptRoot
$ml = Join-Path $root "ml"
$py = Join-Path $ml ".venv\Scripts\python.exe"
$log = Join-Path $root "backend\db-size-run.log"
Set-Location $root
"Database size check $(Get-Date)" | Tee-Object -FilePath $log

function Say($text) { $text | Tee-Object -FilePath $log -Append }
function Stop-Run($text) { Say ""; Say "STOPPED: $text Send me backend\db-size-run.log"; exit 1 }

Say "=== reading user and password from .env, starting the database in Docker ==="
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
& $py (Join-Path $ml "forecasting\db_size_check.py") 2>&1 | Tee-Object -FilePath $log -Append
Set-Location $root

Say ""
Say "=== Docker volumes and images (sizes) ==="
$df = (docker system df -v 2>&1 | Out-String) -split "`r?`n"
$df | Where-Object { $_ -match "geoinfralensai|^VOLUME NAME|^REPOSITORY|ollama|postgis|valkey" } | ForEach-Object { Say $_ }
if (-not ($df | Where-Object { $_ -match "geoinfralensai" })) { Say "  (no matching lines; first lines of docker output:)"; $df | Select-Object -First 6 | ForEach-Object { Say "  $_" } }

Say ""
Say "=== project folders on disk ==="
foreach ($p in @("ml\models", "ml\forecasting\models", "ml\forecasting\data")) {
    $full = Join-Path $root $p
    if (Test-Path $full) {
        $bytes = (Get-ChildItem $full -Recurse -File -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum
        Say ("  {0,-26} {1:N0} MB" -f $p, ($bytes / 1MB))
    }
}
Say ""
Say "Done. Paste this back, or send backend\db-size-run.log"
