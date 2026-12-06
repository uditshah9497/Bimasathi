#!/bin/bash
# Bima Saathi Groq + Improved UI - Development Startup

echo "🚀 Starting Bima Saathi Groq Voice Assistant..."
echo "================================================"
echo ""

# Check for GROQ_API_KEY
if [ -z "$GROQ_API_KEY" ]; then
    echo "⚠️  GROQ_API_KEY not set in .env"
    echo "    Get a free key from: https://console.groq.com"
    echo "    Then add it to .env: GROQ_API_KEY=gsk_..."
    echo ""
fi

# Install backend dependencies if needed
if [ ! -d "backend/.venv" ]; then
    echo "📦 Setting up Python environment..."
    python -m venv backend/.venv
fi

# Start backend
echo "🔧 Starting backend (FastAPI)..."
cd backend
source .venv/bin/activate 2>/dev/null || source .venv/Scripts/activate 2>/dev/null
pip install -q -r requirements.txt 2>/dev/null
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!
cd ..

# Wait for backend to start
sleep 2

# Start frontend
echo "🎨 Starting frontend (Vite)..."
cd frontend
npm install -q 2>/dev/null
npm run dev &
FRONTEND_PID=$!
cd ..

echo ""
echo "✅ Services started!"
echo "   Frontend:  http://localhost:5173"
echo "   Backend:   http://localhost:8000"
echo "   WebSocket: ws://localhost:8000/ws/call"
echo ""
echo "📝 Steps to test:"
echo "   1. Open http://localhost:5173"
echo "   2. Click 'Voice Call (Groq – FREE)' tab"
echo "   3. Click 'Start Call'"
echo "   4. Say your name and policy number"
echo "   5. Chat naturally!"
echo ""
echo "Press Ctrl+C to stop all services..."

# Wait for processes
wait $BACKEND_PID $FRONTEND_PID
