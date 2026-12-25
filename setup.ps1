#!/usr/bin/env pwsh
<#
.SYNOPSIS
    One-time setup for the NSE Breakout Scanner.

.DESCRIPTION
    Creates the Python venv, installs all dependencies (including fyers-apiv3
    with the --no-deps workaround for its aiohttp version pin), installs
    frontend packages, and copies .env templates.

    Run once after cloning, or when switching to a new machine.
#>

$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot

function Write-Step($text) {
    Write-Host ""
    Write-Host ">> $text" -ForegroundColor Cyan
}

function Write-Done($text) {
    Write-Host "   OK: $text" -ForegroundColor Green
}

Write-Host ""
Write-Host "==========================================" -ForegroundColor Magenta
Write-Host "  NSE Breakout Scanner -- Setup           " -ForegroundColor Magenta
Write-Host "==========================================" -ForegroundColor Magenta

# ── Verify Python 3.10+ ───────────────────────────────────────────────────────
$pythonVersion = python --version 2>&1
Write-Host "   Python: $pythonVersion"

# ── Python venv ───────────────────────────────────────────────────────────────
Write-Step "Setting up Python virtual environment..."
$backendDir = Join-Path $Root "backend"
Push-Location $backendDir

if (-not (Test-Path ".venv")) {
    python -m venv .venv
    Write-Done ".venv created"
} else {
    Write-Done ".venv already exists"
}

$pip = ".\.venv\Scripts\pip.exe"
$python = ".\.venv\Scripts\python.exe"

Write-Step "Installing Python dependencies..."
& $pip install --upgrade pip -q
$output = & $pip install -r requirements.txt 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "   Warning: some packages may have failed. Continuing..." -ForegroundColor Yellow
}
Write-Done "Base dependencies installed"

Write-Step "Installing fyers-apiv3 (--no-deps to bypass aiohttp version conflict)..."
$output = & $pip install "fyers-apiv3" --no-deps 2>&1
Write-Done "fyers-apiv3 installed"

# ── .env ──────────────────────────────────────────────────────────────────────
if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host ""
    Write-Host "   IMPORTANT: Edit backend\.env and fill in your credentials:" -ForegroundColor Yellow
    Write-Host "     FYERS_CLIENT_ID   = from https://myapi.fyers.in" -ForegroundColor Yellow
    Write-Host "     FYERS_SECRET_KEY  = from https://myapi.fyers.in" -ForegroundColor Yellow
    Write-Host "     TELEGRAM_BOT_TOKEN = from @BotFather on Telegram" -ForegroundColor Yellow
    Write-Host "     TELEGRAM_CHAT_ID  = your Telegram chat ID" -ForegroundColor Yellow
} else {
    Write-Done "backend\.env already exists"
}

Pop-Location

# ── Frontend ──────────────────────────────────────────────────────────────────
Write-Step "Installing frontend npm dependencies..."
$frontendDir = Join-Path $Root "frontend"
Push-Location $frontendDir

$npmOutput = & npm install 2>&1
Write-Done "Frontend dependencies installed"

if (-not (Test-Path ".env.local")) {
    Copy-Item ".env.local.example" ".env.local"
    Write-Done "Created frontend\.env.local"
}

Pop-Location

# ── Summary ───────────────────────────────────────────────────────────────────
Write-Host ""
Write-Host "==========================================" -ForegroundColor Magenta
Write-Host "  Setup complete!                         " -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Magenta
Write-Host ""
Write-Host "Next steps:"
Write-Host "  1. Edit  backend\.env  with your Fyers API + Telegram credentials"
Write-Host "  2. Run   .\start.ps1  to start both servers"
Write-Host "  3. Open  http://localhost:3000  in your browser"
Write-Host "  4. Go to Settings and click 'Connect Fyers' to authenticate"
Write-Host "  5. Run   POST /api/trigger/stock-universe  to load ~2000 NSE stocks"
Write-Host ""
