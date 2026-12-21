# Shows where the disk space goes: photos (originals, previews), the 10,000-photo folder, AI model files, databases, Docker, free space.
# Read-only. The result is also saved in backend\storage-report.txt.
$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$out = Join-Path $root "backend\storage-report.txt"
"Storage report $(Get-Date)" | Tee-Object -FilePath $out
docker compose up -d --wait db api 2>&1 | Out-Null
docker compose exec -T api python -m app.storage_report 2>&1 | Tee-Object -FilePath $out -Append
"" | Tee-Object -FilePath $out -Append
"==============================================================================" | Tee-Object -FilePath $out -Append
"6. DOCKER ON THIS COMPUTER (volumes: db-data = databases, storage-data = photo storage, ollama-models = language model)" | Tee-Object -FilePath $out -Append
"==============================================================================" | Tee-Object -FilePath $out -Append
docker system df 2>&1 | Tee-Object -FilePath $out -Append
docker system df -v 2>&1 | Select-String -Pattern "VOLUME NAME|db-data|storage-data|ollama-models" | ForEach-Object { $_.Line } | Tee-Object -FilePath $out -Append
"" | Tee-Object -FilePath $out -Append
$c = Get-PSDrive C
("Free space on C: {0:N1} GB of {1:N1} GB" -f ($c.Free / 1GB), (($c.Free + $c.Used) / 1GB)) | Tee-Object -FilePath $out -Append
$vhd = Get-ChildItem "$env:LOCALAPPDATA\Docker\wsl" -Recurse -Filter "*.vhdx" -ErrorAction SilentlyContinue
foreach ($v in $vhd) { ("Docker disk file {0}: {1:N1} GB" -f $v.Name, ($v.Length / 1GB)) | Tee-Object -FilePath $out -Append }
Write-Host ""
Write-Host "Saved in backend\storage-report.txt. Send me what is printed above." -ForegroundColor Green
