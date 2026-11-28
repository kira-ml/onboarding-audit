param(
    [int]$Port = 8000
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$env:PYTHONPATH = Join-Path $root "src"

alembic upgrade head
uvicorn onboarding_audit.app.api:app --host 127.0.0.1 --port $Port --reload
