param(
    [int]$Duration = 60
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)

Push-Location $ProjectRoot
try {
    docker compose up -d
    python scripts\run_experiment_metrics.py `
        --append `
        --skip-existing `
        --sensors 10000,50000,100000 `
        --intervals 5,10,15 `
        --processes 1,2,4,8 `
        --threads 1,2,4,8,16,32 `
        --duration $Duration
    python scripts\generate_report.py
}
finally {
    Pop-Location
}

