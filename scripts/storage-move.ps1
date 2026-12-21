# Moves the organization's files from Backblaze to the GeoInfraLens AI storage (this computer), then switches it over.
# Usage: scripts\storage-move.bat            (status + copy what is missing)
#        scripts\storage-move.bat -Finish    (also switch to the app storage; empties the old bucket only with -EmptyOld)
param([string]$Org = "Code Automation", [string]$AdminEmail = "adnan@codeautomation.dev", [switch]$Finish, [switch]$EmptyOld, [int]$Limit = 0)
$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$log = Join-Path $root "backend\storage-move.log"
"Storage move $(Get-Date)" | Tee-Object -FilePath $log
docker compose up -d --wait db api 2>&1 | Out-Null
$run = @("compose", "exec", "-T")
$status = docker compose exec -T api python -m app.storage_move --org $Org 2>&1
$status | Tee-Object -FilePath $log -Append
if (($status -join "`n") -match "only in the old storage\s*:\s*0\b") { Write-Host "Nothing left to copy." -ForegroundColor Green }
else {
    $args2 = @("--org", $Org, "--copy")
    if ($Limit -gt 0) { $args2 += @("--limit", "$Limit") }
    # If the saved settings are gone, ask for the old storage here (typed in this window, never saved).
    if (($status -join "`n") -match "storage setting now = app") {
        Write-Host ""; Write-Host "The old storage settings were removed, so type them (the key is hidden, nothing is saved):" -ForegroundColor Yellow
        $ep = Read-Host "Address [https://s3.us-east-005.backblazeb2.com]"; if (-not $ep) { $ep = "https://s3.us-east-005.backblazeb2.com" }
        $bk = Read-Host "Bucket name [naperville.bucket]"; if (-not $bk) { $bk = "naperville.bucket" }
        $kid = Read-Host "Application key ID"
        $sec = Read-Host "Application key" -AsSecureString
        $plain = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec))
        if (-not $kid -or -not $plain) { Write-Host "No key ID or no application key was typed. Run the bat again (the application key is hidden while you type or paste it)." -ForegroundColor Red; exit 1 }
        Write-Host ("Received a key ID of {0} characters and an application key of {1} characters (Backblaze keys: about 25 and about 31)." -f $kid.Length, $plain.Length) -ForegroundColor Green
        $oldArgs = @("--old-endpoint", $ep, "--old-bucket", $bk, "--old-key-id", $kid, "--old-secret-stdin")
        $plain | docker compose exec -T api python -m app.storage_move @args2 @oldArgs 2>&1 | Tee-Object -FilePath $log -Append
        if ($EmptyOld -and $Finish) { $plain | docker compose exec -T api python -m app.storage_move --org $Org --delete-from-source @oldArgs 2>&1 | Tee-Object -FilePath $log -Append }
        $plain = $null
    } else {
        docker compose exec -T api python -m app.storage_move @args2 2>&1 | Tee-Object -FilePath $log -Append
        if ($EmptyOld -and $Finish) { docker compose exec -T api python -m app.storage_move --org $Org --delete-from-source 2>&1 | Tee-Object -FilePath $log -Append }
    }
}
if ($Finish) { docker compose exec -T api python -m app.storage_move --org $Org --switch --admin-email $AdminEmail 2>&1 | Tee-Object -FilePath $log -Append }
Write-Host ""; Write-Host "Send me what is printed above." -ForegroundColor Green
