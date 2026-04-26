@echo off
setlocal enabledelayedexpansion

echo ============================================
echo   Document Analyzer - Windows Launcher
echo ============================================
echo.

:: ── Check Python ─────────────────────────────────────────────────────────────
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found.
    echo Please install Python 3.11+ from https://www.python.org/downloads/
    echo Make sure to check "Add Python to PATH" during installation.
    echo.
    pause
    exit /b 1
)

for /f "tokens=2" %%v in ('python --version 2^>^&1') do set PYVER=%%v
echo [OK] Python %PYVER% found.

:: ── Create virtual environment if it doesn't exist ───────────────────────────
if not exist "venv\Scripts\activate.bat" (
    echo.
    echo [SETUP] Creating virtual environment...
    python -m venv venv
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment.
        pause
        exit /b 1
    )
    echo [OK] Virtual environment created.
    set FIRST_RUN=1
) else (
    echo [OK] Virtual environment found.
    set FIRST_RUN=0
)

:: ── Activate virtual environment ─────────────────────────────────────────────
call venv\Scripts\activate.bat
echo [OK] Virtual environment activated.

:: ── Install dependencies on first run ────────────────────────────────────────
if "!FIRST_RUN!"=="1" (
    echo.
    echo [SETUP] Installing dependencies (this may take 3-5 minutes)...
    pip install -r requirements.txt
    if errorlevel 1 (
        echo [ERROR] Failed to install dependencies.
        pause
        exit /b 1
    )
    pip install fastembed
    if errorlevel 1 (
        echo [WARNING] fastembed install had issues - embeddings may fall back to OpenAI.
    )
    echo [OK] Dependencies installed.
) else (
    :: Check if streamlit is present (quick sanity check)
    python -c "import streamlit" >nul 2>&1
    if errorlevel 1 (
        echo.
        echo [SETUP] Dependencies missing - installing now...
        pip install -r requirements.txt
        pip install fastembed
        echo [OK] Dependencies installed.
    )
)

:: ── Check for .env file ───────────────────────────────────────────────────────
if not exist ".env" (
    echo.
    echo [WARNING] No .env file found.
    if exist ".env.example" (
        echo   Copying .env.example to .env ...
        copy ".env.example" ".env" >nul
        echo   Please edit .env and add your API key(s^) before using the app.
        echo   Keys needed:  OPENAI_API_KEY  or  GOOGLE_API_KEY  (at least one^)
    ) else (
        echo   Please create a .env file with your API keys:
        echo     OPENAI_API_KEY=sk-...
        echo     GOOGLE_API_KEY=AIza...
    )
    echo.
)

:: ── Launch Streamlit ──────────────────────────────────────────────────────────
echo.
echo [START] Launching Document Analyzer...
echo   Open your browser at: http://localhost:8501
echo   Press Ctrl+C in this window to stop the app.
echo.
streamlit run app.py

:: ── Keep window open if Streamlit exits with an error ────────────────────────
if errorlevel 1 (
    echo.
    echo [ERROR] Streamlit exited with an error.
    pause
)

endlocal
