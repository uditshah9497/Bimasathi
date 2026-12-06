@echo off
echo ========================================
echo Bima Saathi - Setup Script
echo ========================================
echo.

echo [Step 1/5] Creating Python virtual environment...
python -m venv .venv
if errorlevel 1 (
    echo [ERROR] Failed to create virtual environment
    echo Please ensure Python 3.11+ is installed
    pause
    exit /b 1
)

echo [Step 2/5] Activating virtual environment...
call .venv\Scripts\activate.bat

echo [Step 3/5] Installing Python dependencies...
pip install -r backend\requirements.txt
if errorlevel 1 (
    echo [ERROR] Failed to install dependencies
    pause
    exit /b 1
)

echo [Step 4/5] Setting up database...
python -m backend.app.db.seed
if errorlevel 1 (
    echo [ERROR] Failed to seed database
    pause
    exit /b 1
)

echo [Step 5/5] Building knowledge base index...
python -m backend.app.kb.ingest
if errorlevel 1 (
    echo [ERROR] Failed to build KB index
    pause
    exit /b 1
)

echo.
echo ========================================
echo Setup Complete!
echo ========================================
echo.
echo Next steps:
echo 1. Configure your API keys in .env file
echo    - Get Groq key from: https://console.groq.com/keys
echo    - Get Gemini key from: https://aistudio.google.com/apikey
echo.
echo 2. Install frontend dependencies:
echo    cd frontend
echo    npm install
echo.
echo 3. Run the application:
echo    - Backend: run.cmd
echo    - Frontend: cd frontend ^&^& npm run dev
echo.
pause
