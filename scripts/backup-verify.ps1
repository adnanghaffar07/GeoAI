# Backup check (read-only): do the newest Oracle-move database dumps open correctly?
# Copies each dump into the db container's /tmp, lists its contents with pg_restore -l (no database connection,
# nothing restored or changed), then deletes the temporary copy. Log: backend\backup-verify.log
$ErrorActionPreference = "Continue"   # native tools write progress to stderr; exit codes are checked instead
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$log = Join-Path $root "backend\backup-verify.log"
"Backup check $(Get-Date)" | Tee-Object -FilePath $log

function Say($text) { $text | Tee-Object -FilePath $log -Append }
function Stop-Run($text) { Say ""; Say "STOPPED: $text Send me backend\backup-verify.log"; exit 1 }

$folder = Get-ChildItem (Join-Path $root "_backups") -Directory -Filter "oracle-move-*" -ErrorAction SilentlyContinue | Sort-Object Name -Descending | Select-Object -First 1
if (-not $folder) { Stop-Run "No _backups\oracle-move-* folder found. Run scripts\oracle-backup.bat first." }
Say "Checking folder: $($folder.FullName)"

$db = "geoinfralensai-db-1"
$running = docker ps --format "{{.Names}}" 2>&1 | Out-String
if ($running -notmatch $db) { Stop-Run "The database container ($db) is not running. Start Docker and the app first." }

$allOk = $true
foreach ($f in @("forecast.dump", "app.dump")) {
    Say ""
    Say "=== $f ==="
    $path = Join-Path $folder.FullName $f
    if (-not (Test-Path $path)) { Say "  FAIL: file not found"; $allOk = $false; continue }
    $size = (Get-Item $path).Length / 1MB
    Say ("  size {0:N1} MB, SHA256 {1}" -f $size, (Get-FileHash $path -Algorithm SHA256).Hash.Substring(0, 16))
    docker cp $path "${db}:/tmp/check.dump" 2>&1 | Out-Null
    $list = docker exec $db pg_restore -l /tmp/check.dump 2>&1 | Out-String -Stream
    $code = $LASTEXITCODE
    docker exec $db rm -f /tmp/check.dump 2>&1 | Out-Null
    if ($code -ne 0) { Say "  FAIL: pg_restore could not read the file (exit code $code)"; $list | Select-Object -First 5 | ForEach-Object { Say "    $_" }; $allOk = $false; continue }
    $list | Where-Object { $_ -match "^; (Archive created at|dbname:|Format:|Dumped from database version)" } | ForEach-Object { Say "  $_" }
    $entries = ($list | Where-Object { $_ -match "^\d+; " }).Count
    $tables = ($list | Where-Object { $_ -match "TABLE DATA" }).Count
    Say "  entries: $entries   table data parts: $tables"
    if ($entries -lt 10 -or $tables -lt 1) { Say "  FAIL: the dump looks empty"; $allOk = $false } else { Say "  PASS" }
}

Say ""
if ($allOk) { Say "ALL DUMPS OK. The backup folder can be copied to the server." } else { Say "PROBLEM FOUND. Send me backend\backup-verify.log" }
Say "Nothing was restored or changed. The temporary copies in the container were removed."
