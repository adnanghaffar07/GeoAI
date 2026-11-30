# Arkansas research check, round 2 (read-only)
$root = Split-Path -Parent $PSScriptRoot
$py = Join-Path $root "ml\.venv\Scripts\python.exe"
$script = Join-Path $root "ml\forecasting\arkansas_research_check10.py"
& $py $script
