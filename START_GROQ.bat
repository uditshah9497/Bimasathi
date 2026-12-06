@echo off
REM Bima Saathi Groq Edition - Quick Start Script

echo.
echo ================================================================================
echo   BIMA SAATHI - Groq Edition (100%% FREE AI Insurance Assistant)
echo ================================================================================
echo.
echo Starting Bima Saathi system...
echo.

REM Check if .env exists
if not exist ".env" (
    echo ERROR: .env file not found!
    echo Please create .env with GROQ_API_KEY - See GROQ_SETUP.md
    pause
    exit /b 1
)

REM Check if GROQ_API_KEY is set
for /f "tokens=2 delims==" %%A in ('findstr /R "^GROQ_API_KEY" .env') do (
    if "%%A"=="" (
        echo WARNING: GROQ_API_KEY is empty!
        echo Please add your Groq API key to .env - See GROQ_SETUP.md
        echo.
        pause
    )
)

REM Check if venv exists
if not exist ".venv" (
    echo ERROR: Virtual environment not found!
    echo Please run: python -m venv .venv
    pause
    exit /b 1
)

echo.
echo ✓ Configuration validated
echo.
echo Starting backend server on http://localhost:8000
echo Starting frontend server on http://localhost:5173
echo.
echo Note: Two new windows will open. Keep them running.
echo.
pause

REM Start backend in new window
start "Bima Saathi Backend" cmd /k ".venv\Scripts\uvicorn.exe backend.app.main:app --reload --port 8000"

REM Wait a moment for backend to start
timeout /t 2 /nobreak

REM Change to frontend directory and start frontend
cd frontend
start "Bima Saathi Frontend" cmd /k "npm run dev"

cd ..

echo.
echo ================================================================================
echo   Browser window should open automatically in a few seconds...
echo   If not, go to: http://localhost:5173
echo   
echo   Then click on "Voice Call (Groq - FREE)" tab
echo ================================================================================
echo.

timeout /t 3 /nobreak

REM Open browser
start "" http://localhost:5173

echo Done! Both servers are running.
echo.
