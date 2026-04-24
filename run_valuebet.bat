@echo off
echo Starting ValueBet AI Backend and Frontend...
echo Please wait about 10 seconds for the servers to initialize.
echo The application will open in your default browser automatically.

cd /d C:\Users\dumay\ValueBet_Project

REM Start the fastAPI backend in the background using pythonw (no console window)
cd backend
start /b pythonw -m uvicorn main:app --port 8000

REM Start the Elite Odds monitor (Zero-Latency)
cd ..\elite_odds_api
start /b pythonw monitor.py
start /b pythonw -m uvicorn api:app --port 8001

REM Start the Next.js frontend in the background
cd ../frontend
start /b npm run dev

REM Wait briefly for servers to spin up
timeout /t 10 /nobreak >nul

REM Open the default browser to the frontend URL
start http://localhost:3000

exit
