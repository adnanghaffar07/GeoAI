# Arkansas research check (read-only). Runs ml\forecasting\arkansas_research_check.py
$root = Split-Path -Parent $PSScriptRoot
$py = Join-Path $root "ml\.venv\Scripts\python.exe"
$script = Join-Path $root "ml\forecasting\arkansas_research_check.py"
& $py $script
