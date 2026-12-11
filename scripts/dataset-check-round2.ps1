# Dataset check, round 2 (read-only): more free data for the prediction model
$root = Split-Path -Parent $PSScriptRoot
$py = Join-Path $root "ml\.venv\Scripts\python.exe"
$script = Join-Path $root "ml\forecasting\dataset_check_round2.py"
& $py $script
