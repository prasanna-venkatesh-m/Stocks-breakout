#!/usr/bin/env pwsh

$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot
$Backend = Join-Path $Root "backend"
$Frontend = Join-Path $Root "frontend"
$BackendEnv = Join-Path $Backend ".env"
$BackendPython = Join-Path $Backend ".venv\Scripts\python.exe"
$BackendActivate = Join-Path $Backend ".venv\Scripts\Activate.ps1"

Write-Host "NSE Breakout Scanner startup" -ForegroundColor Cyan

if (-not (Test-Path $BackendEnv)) {
    Write-Host "Missing $BackendEnv" -ForegroundColor Red
    Write-Host "Create it with: Copy-Item '$Backend\.env.example' '$BackendEnv'"
    exit 1
}

if (-not (Test-Path $BackendPython)) {
    Write-Host "Backend virtual environment not found." -ForegroundColor Yellow
    Write-Host "From a PowerShell terminal in '$Backend', run:"
    Write-Host "python -m venv .venv"
    Write-Host ".\.venv\Scripts\Activate.ps1"
    Write-Host "python -m pip install -r requirements.txt"
    exit 1
}

if (-not (Test-Path (Join-Path $Frontend "node_modules"))) {
    Write-Host "Frontend dependencies not found." -ForegroundColor Yellow
    Write-Host "From a PowerShell terminal in '$Frontend', run:"
    Write-Host "npm install"
    exit 1
}

$frontendEnv = Join-Path $Frontend ".env.local"
if (-not (Test-Path $frontendEnv)) {
    Write-Host "Creating frontend/.env.local from frontend/.env.local.example."
    Copy-Item (Join-Path $Frontend ".env.local.example") $frontendEnv
}

Write-Host "Starting backend on http://localhost:8000" -ForegroundColor Green
Start-Process -FilePath $BackendPython `
    -ArgumentList @("-m", "uvicorn", "main:app", "--reload", "--host", "0.0.0.0", "--port", "8000") `
    -WorkingDirectory $Backend `
    -WindowStyle Normal

Write-Host "Starting frontend on http://localhost:3000" -ForegroundColor Green
Start-Process -FilePath (Join-Path $env:SystemRoot "System32\cmd.exe") `
    -ArgumentList @("/c", "npm", "run", "dev") `
    -WorkingDirectory $Frontend `
    -WindowStyle Normal

Write-Host ""
Write-Host "Two new terminal windows should open."
Write-Host "Open http://localhost:3000"
Write-Host "Close each server window or press Ctrl+C in it to stop."
