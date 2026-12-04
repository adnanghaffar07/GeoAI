# Oracle move: make a complete copy of everything the server needs (read-only for the running app).
# Writes only into _backups\oracle-move-<date>\ (that folder is git-ignored). Nothing is stopped or changed.
#   forecast.dump, app.dump   database copies (pg_dump custom format)
#   storage\                  private uploaded photos and exports
#   ml-files.tar.gz           forecast data folders and model files that are not in git
$ErrorActionPreference = "Continue"   # native tools write progress to stderr; exit codes are checked instead
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$stamp = Get-Date -Format "yyyyMMdd-HHmm"
$dest = Join-Path $root "_backups\oracle-move-$stamp"
New-Item -ItemType Directory -Force -Path $dest | Out-Null
$log = Join-Path $dest "backup-run.log"
"Oracle move backup $(Get-Date)" | Tee-Object -FilePath $log

function Say($text) { $text | Tee-Object -FilePath $log -Append }
function Stop-Run($text) { Say ""; Say "STOPPED: $text Send me $log"; exit 1 }

if (-not (Test-Path ".env")) { Stop-Run "No .env file in $root." }
$envFile = @{}
Get-Content ".env" | ForEach-Object { if ($_ -match '^\s*([A-Z_]+)\s*=\s*(.*)\s*$') { $envFile[$Matches[1]] = $Matches[2].Trim('"') } }
$user = $envFile["POSTGRES_USER"]; $appdb = $envFile["POSTGRES_DB"]
if (-not $user -or -not $appdb) { Stop-Run "POSTGRES_USER or POSTGRES_DB is missing in .env." }

$db = "geoinfralensai-db-1"
$api = "geoinfralensai-api-1"
$running = docker ps --format "{{.Names}}" 2>&1 | Out-String
if ($running -notmatch $db) { Stop-Run "The database container ($db) is not running. Start Docker and the app first." }

# 1/4 databases: dump inside the container, then copy the file out (a PowerShell '>' would corrupt a binary file)
$n = 0
foreach ($pair in @(@("forecast", "forecast.dump"), @($appdb, "app.dump"))) {
    $n++
    Say "=== $n/4 database '$($pair[0])' -> $($pair[1]) ==="
    docker exec $db pg_dump -U $user -Fc -f "/tmp/$($pair[1])" $pair[0] 2>&1 | Tee-Object -FilePath $log -Append
    if ($LASTEXITCODE -ne 0) { Stop-Run "pg_dump of '$($pair[0])' failed." }
    docker cp "${db}:/tmp/$($pair[1])" (Join-Path $dest $pair[1]) 2>&1 | Tee-Object -FilePath $log -Append
    docker exec $db rm -f "/tmp/$($pair[1])" 2>&1 | Out-Null
    if (-not (Test-Path (Join-Path $dest $pair[1]))) { Stop-Run "The file $($pair[1]) was not copied." }
}

# 3/4 private uploaded files (from the API container's storage volume)
Say "=== 3/4 private uploads (photos, exports) ==="
docker cp "${api}:/data/storage" (Join-Path $dest "storage") 2>&1 | Tee-Object -FilePath $log -Append
if ($LASTEXITCODE -ne 0) { Say "  (no storage folder copied: the API container is not running or the folder is empty)" }

# 4/4 files that are not in git: forecast data folders and model weights (tar.exe comes with Windows 10/11)
Say "=== 4/4 forecast data and model files -> ml-files.tar.gz (a few minutes) ==="
$tar = Join-Path $dest "ml-files.tar.gz"
tar -czf $tar -C $root "ml/forecasting/data" "ml/models" 2>&1 | Tee-Object -FilePath $log -Append
if ($LASTEXITCODE -ne 0) { Stop-Run "tar failed." }

Say ""
Say "=== result ==="
$storageDir = Join-Path $dest "storage"
if (Test-Path $storageDir) {
    $files = Get-ChildItem $storageDir -Recurse -File
    Say ("  storage (uploads)            {0} files, {1:N1} MB" -f $files.Count, (($files | Measure-Object Length -Sum).Sum / 1MB))
}
foreach ($f in @("forecast.dump", "app.dump", "ml-files.tar.gz")) {
    $p = Join-Path $dest $f
    if (Test-Path $p) { Say ("  {0,-20} {1:N1} MB  SHA256 {2}" -f $f, ((Get-Item $p).Length / 1MB), (Get-FileHash $p -Algorithm SHA256).Hash.Substring(0, 16)) }
}
Say ""
Say "Backup folder: $dest"
Say "Keep it private: it contains your data. Copy it to the server as the guide says."
