# Dataset check, round 3 (read-only): follow-up to round 2
$root = Split-Path -Parent $PSScriptRoot
$py = Join-Path $root "ml\.venv\Scripts\python.exe"
$script = Join-Path $root "ml\forecasting\dataset_check_round3.py"
& $py $script
