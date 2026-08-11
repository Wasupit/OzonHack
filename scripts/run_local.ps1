Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot

Write-Host "Запуск цифрового двойника сортировочного центра Ozon: http://127.0.0.1:8000"
python -m uvicorn web_api.app:app --host 127.0.0.1 --port 8000
