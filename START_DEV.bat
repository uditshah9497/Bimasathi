@echo off
REM Bima Saathi Groq + Improved UI - Development Startup

echo 🚀 Starting Bima Saathi Groq Voice Assistant...
echo ================================================
echo.

REM Check for GROQ_API_KEY
if "%GROQ_API_KEY%"=="" (
    echo ⚠️  GROQ_API_KEY not set in .env
    echo    Get a free key from: https://console.groq.com
    echo    Then add it to .env: GROQ_API_KEY=gsk_...
    echo.
)

REM Check if .venv exists
if not exist "backend\.venv" (
    echo 📦 Setting up Python environment...
    python -m venv backend\.venv
)

REM Start backend
echo 🔧 Starting backend (FastAPI)...
start cmd /k cd backend & backend\.venv\Scripts\activate.bat & pip install -q -r requirements.txt & python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

REM Wait for backend
timeout /t 2 /nobreak

REM Start frontend
echo 🎨 Starting frontend (Vite)...
start cmd /k cd frontend & npm install -q & npm run dev

echo.
echo ✅ Services started!
echo    Frontend:  http://localhost:5173
echo    Backend:   http://localhost:8000
echo    WebSocket: ws://localhost:8000/ws/call
echo.
echo 📝 Steps to test:
echo    1. Open http://localhost:5173 in your browser
echo    2. Click 'Voice Call (Groq – FREE)' tab
echo    3. Click 'Start Call'
echo    4. Say your name and policy number (e.g., "I'm Rahul, my policy is MOT-1001")
echo    5. Chat naturally!
echo.
echo Close the terminal windows to stop the services.
pause
