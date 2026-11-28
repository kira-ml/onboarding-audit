param(
    [int]$Port = 8501,
    [string]$ApiUrl = "http://127.0.0.1:8000"
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$env:PYTHONPATH = Join-Path $root "src"
$env:API_URL = $ApiUrl

streamlit run --server.address 127.0.0.1 --server.headless true --server.port $Port streamlit_app.py
