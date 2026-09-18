@echo off
echo ===================================================
echo Sherlock AI - Starting Vite Frontend UI
echo ===================================================
cd /d "%~dp0frontend"
echo Starting frontend on http://127.0.0.1:5173...
call npm run dev
pause
