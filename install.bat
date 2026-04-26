@echo off
setlocal enabledelayedexpansion

echo ============================================================
echo   Document Analyzer - First-Time Setup
echo ============================================================
echo.
echo   This script will:
echo     1. Check your Python installation
echo     2. Create a virtual environment
echo     3. Install all required packages
echo     4. Set up your .env file for API keys
echo.
echo   Run this ONCE before using the app.
echo   To launch the app afterwards, use: run.bat
echo.
pause

:: ── Step 1: Check Python ─────────────────────────────────────────────────────
echo.
echo [1/4] Checking Python...

python --version >nul 2>&1
if errorlevel 1 (
    echo.
    echo [ERROR] Python was not found on your system.
    echo.
    echo   Please install Python 3.11 or newer:
    echo     https://www.python.org/downloads/
    echo.
    echo   IMPORTANT: During installation, check the box:
    echo     "Add Python to PATH"
    echo.
    echo   After installing Python, run this script again.
    echo.
    pause
    exit /b 1
)

for /f "tokens=2" %%v in ('python --version 2^>^&1') do set PYVER=%%v
echo [OK] Python %PYVER% found.

:: Warn if Python version is older than 3.10
for /f "tokens=1,2 delims=." %%a in ("%PYVER%") do (
    set PY_MAJOR=%%a
    set PY_MINOR=%%b
)
if %PY_MAJOR% LSS 3 (
    echo [WARNING] Python 3.11+ is recommended. Older versions may have issues.
)
if %PY_MAJOR% EQU 3 if %PY_MINOR% LSS 10 (
    echo [WARNING] Python 3.11+ is recommended. You have %PYVER% - some packages may fail.
    echo.
)

:: ── Step 2: Create virtual environment ───────────────────────────────────────
echo.
echo [2/4] Creating virtual environment...

if exist "venv\Scripts\activate.bat" (
    echo [OK] Virtual environment already exists - skipping creation.
) else (
    python -m venv venv
    if errorlevel 1 (
        echo.
        echo [ERROR] Failed to create virtual environment.
        echo   Try running this script as Administrator (right-click -> Run as Administrator)
        echo.
        pause
        exit /b 1
    )
    echo [OK] Virtual environment created.
)

:: Activate it
call venv\Scripts\activate.bat
echo [OK] Virtual environment activated.

:: ── Step 3: Install dependencies ─────────────────────────────────────────────
echo.
echo [3/4] Installing Python packages...
echo   (This may take 3-10 minutes depending on your internet speed)
echo.

:: Upgrade pip silently first
python -m pip install --upgrade pip --quiet

pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo [ERROR] Some packages failed to install.
    echo   Common fixes:
    echo     - Run this script as Administrator
    echo     - Check your internet connection
    echo     - Try: pip install -r requirements.txt  (manually in this folder)
    echo.
    pause
    exit /b 1
)

echo.
echo [OK] Core packages installed.

:: fastembed is listed in requirements but install separately to handle any issues
echo.
echo   Installing local embedding model (fastembed)...
pip install fastembed --quiet
if errorlevel 1 (
    echo [WARNING] fastembed could not be installed.
    echo   The app will still work but will require an OpenAI API key for embeddings.
) else (
    echo [OK] fastembed installed (local embeddings ready - no API key needed).
)

:: ── Step 4: Set up .env file ──────────────────────────────────────────────────
echo.
echo [4/4] Setting up configuration...

if exist ".env" (
    echo [OK] .env file already exists - keeping your existing keys.
) else (
    if exist ".env.example" (
        copy ".env.example" ".env" >nul
        echo [OK] Created .env from .env.example
        echo.
        echo   ACTION REQUIRED: Open the file ".env" in Notepad and add your API key(s):
        echo     OPENAI_API_KEY=sk-your-key-here
        echo     GOOGLE_API_KEY=AIza-your-key-here
        echo.
        echo   You only need ONE key to use the app.
        echo   (Keys can also be entered inside the app's sidebar.)
    ) else (
        echo [WARNING] .env.example not found. Please create a .env file manually with:
        echo     OPENAI_API_KEY=sk-your-key-here
        echo     GOOGLE_API_KEY=AIza-your-key-here
    )
)

:: ── Summary ───────────────────────────────────────────────────────────────────
echo.
echo ============================================================
echo   Setup Complete!
echo ============================================================
echo.
echo   To start the app:   Double-click run.bat
echo   For a quick guide:  Read QUICKSTART.txt
echo.
echo   Optional - OCR for scanned PDFs:
echo     Tesseract: https://github.com/UB-Mannheim/tesseract/wiki
echo     Poppler:   https://github.com/oschwartz10612/poppler-windows/releases
echo.

:: Offer to open .env in Notepad
if exist ".env" (
    set /p OPEN_ENV="Open .env in Notepad to add your API keys now? (Y/N): "
    if /i "!OPEN_ENV!"=="Y" (
        start notepad .env
    )
)

echo.
pause
endlocal
