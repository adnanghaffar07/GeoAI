# Dataset check, round 4 (read-only): follow-up to round 3
$root = Split-Path -Parent $PSScriptRoot
$py = Join-Path $root "ml\.venv\Scripts\python.exe"
$script = Join-Path $root "ml\forecasting\dataset_check_round4.py"
& $py $script
