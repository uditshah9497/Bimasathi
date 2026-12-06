@echo off
echo ========================================
echo Bima Saathi - Insurance Voice Agent
echo ========================================
echo.

REM Check if virtual environment exists
if not exist ".venv" (
    echo [ERROR] Virtual environment not found!
    echo Please run setup first:
    echo   python -m venv .venv
    echo   .venv\Scripts\activate
    echo   pip install -r backend\requirements.txt
    pause
    exit /b 1
)

REM Check if .env file exists
if not exist ".env" (
    echo [ERROR] .env file not found!
    echo Please copy .env.example to .env and add your API keys
    pause
    exit /b 1
)

echo [1/3] Activating virtual environment...
call .venv\Scripts\activate.bat

echo [2/3] Starting Backend Server (Port 8000)...
echo.
echo Backend will run at: http://localhost:8000
echo Frontend should be started separately: cd frontend ^&^& npm run dev
echo.
echo Press Ctrl+C to stop the server
echo.

python -m uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
