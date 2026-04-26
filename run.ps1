# Document Analyzer - Windows PowerShell Launcher
# Run with: .\run.ps1
# If blocked by execution policy, first run:
#   Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

$ErrorActionPreference = "Stop"

Write-Host "============================================" -ForegroundColor Cyan
Write-Host "  Document Analyzer - Windows Launcher     " -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

# ── Check Python ──────────────────────────────────────────────────────────────
try {
    $pyVersion = python --version 2>&1
    Write-Host "[OK] $pyVersion found." -ForegroundColor Green
} catch {
    Write-Host "[ERROR] Python not found." -ForegroundColor Red
    Write-Host "Please install Python 3.11+ from https://www.python.org/downloads/" -ForegroundColor Yellow
    Write-Host 'Make sure to check "Add Python to PATH" during installation.' -ForegroundColor Yellow
    Read-Host "Press Enter to exit"
    exit 1
}

# ── Create virtual environment if needed ──────────────────────────────────────
$firstRun = $false
if (-not (Test-Path "venv\Scripts\Activate.ps1")) {
    Write-Host ""
    Write-Host "[SETUP] Creating virtual environment..." -ForegroundColor Yellow
    python -m venv venv
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[ERROR] Failed to create virtual environment." -ForegroundColor Red
        Read-Host "Press Enter to exit"
        exit 1
    }
    Write-Host "[OK] Virtual environment created." -ForegroundColor Green
    $firstRun = $true
} else {
    Write-Host "[OK] Virtual environment found." -ForegroundColor Green
}

# ── Activate virtual environment ──────────────────────────────────────────────
& "venv\Scripts\Activate.ps1"
Write-Host "[OK] Virtual environment activated." -ForegroundColor Green

# ── Install dependencies on first run ─────────────────────────────────────────
if ($firstRun) {
    Write-Host ""
    Write-Host "[SETUP] Installing dependencies (this may take 3-5 minutes)..." -ForegroundColor Yellow
    pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[ERROR] Failed to install dependencies." -ForegroundColor Red
        Read-Host "Press Enter to exit"
        exit 1
    }
    pip install fastembed
    Write-Host "[OK] Dependencies installed." -ForegroundColor Green
} else {
    # Quick sanity check
    $check = python -c "import streamlit" 2>&1
    if ($LASTEXITCODE -ne 0) {
        Write-Host ""
        Write-Host "[SETUP] Dependencies missing - installing now..." -ForegroundColor Yellow
        pip install -r requirements.txt
        pip install fastembed
        Write-Host "[OK] Dependencies installed." -ForegroundColor Green
    }
}

# ── Check for .env file ───────────────────────────────────────────────────────
if (-not (Test-Path ".env")) {
    Write-Host ""
    Write-Host "[WARNING] No .env file found." -ForegroundColor Yellow
    if (Test-Path ".env.example") {
        Copy-Item ".env.example" ".env"
        Write-Host "  Copied .env.example -> .env" -ForegroundColor Yellow
        Write-Host "  Please edit .env and add your API key(s) before using the app." -ForegroundColor Yellow
        Write-Host "  Keys needed: OPENAI_API_KEY or GOOGLE_API_KEY (at least one)" -ForegroundColor Yellow
    } else {
        Write-Host "  Please create a .env file with:" -ForegroundColor Yellow
        Write-Host "    OPENAI_API_KEY=sk-..."
        Write-Host "    GOOGLE_API_KEY=AIza..."
    }
    Write-Host ""
}

# ── Launch Streamlit ───────────────────────────────────────────────────────────
Write-Host ""
Write-Host "[START] Launching Document Analyzer..." -ForegroundColor Green
Write-Host "  Open your browser at: http://localhost:8501" -ForegroundColor Cyan
Write-Host "  Press Ctrl+C in this window to stop the app." -ForegroundColor Cyan
Write-Host ""

streamlit run app.py
