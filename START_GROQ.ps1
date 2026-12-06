#!/usr/bin/env pwsh
# Bima Saathi Groq Edition - Quick Start Script

Write-Host ""
Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host "   BIMA SAATHI - Groq Edition (100% FREE AI Insurance Assistant)" -ForegroundColor Cyan
Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Starting Bima Saathi system..." -ForegroundColor Yellow
Write-Host ""

# Check if .env exists
if (-not (Test-Path ".env")) {
    Write-Host "ERROR: .env file not found!" -ForegroundColor Red
    Write-Host "Please create .env with GROQ_API_KEY - See GROQ_SETUP.md" -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}

# Check if GROQ_API_KEY is set
$envContent = Get-Content ".env"
$groqKey = ($envContent | Select-String "^GROQ_API_KEY" | ForEach-Object { $_.Line -split "=" | Select-Object -Last 1 }).Trim()

if ([string]::IsNullOrEmpty($groqKey) -or $groqKey -eq "") {
    Write-Host "⚠️  WARNING: GROQ_API_KEY is empty!" -ForegroundColor Yellow
    Write-Host "Please add your Groq API key to .env - See GROQ_SETUP.md" -ForegroundColor Yellow
    Write-Host ""
    Read-Host "Press Enter to continue anyway or Ctrl+C to exit"
}

# Check if venv exists
if (-not (Test-Path ".venv")) {
    Write-Host "ERROR: Virtual environment not found!" -ForegroundColor Red
    Write-Host "Please run: python -m venv .venv" -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host "✓ Configuration validated" -ForegroundColor Green
Write-Host ""
Write-Host "Starting backend server on http://localhost:8000" -ForegroundColor Green
Write-Host "Starting frontend server on http://localhost:5173" -ForegroundColor Green
Write-Host ""
Write-Host "Note: Two new windows will open. Keep them running." -ForegroundColor Yellow
Write-Host ""

# Start backend in new window
Write-Host "Launching backend..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$PWD'; .\.venv\Scripts\uvicorn.exe backend.app.main:app --reload --port 8000" -WindowStyle Normal

# Wait for backend to start
Start-Sleep -Seconds 2

# Start frontend in new window
Write-Host "Launching frontend..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$PWD/frontend'; npm run dev" -WindowStyle Normal

# Wait and open browser
Start-Sleep -Seconds 3

Write-Host ""
Write-Host "================================================================================" -ForegroundColor Green
Write-Host "   ✓ Backend and Frontend servers are starting..." -ForegroundColor Green
Write-Host "   " -ForegroundColor Green
Write-Host "   Browser should open automatically at: http://localhost:5173" -ForegroundColor Green
Write-Host "   " -ForegroundColor Green
Write-Host "   Then click on 'Voice Call (Groq - FREE)' tab" -ForegroundColor Green
Write-Host "================================================================================" -ForegroundColor Green
Write-Host ""

# Open browser
Start-Process "http://localhost:5173"

Write-Host "Done! Both servers are running." -ForegroundColor Green
Write-Host ""
Write-Host "Press Ctrl+C in this window to stop the script." -ForegroundColor Yellow
Write-Host ""

# Keep script running
while ($true) {
    Start-Sleep -Seconds 1
}
