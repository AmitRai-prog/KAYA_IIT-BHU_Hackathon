@echo off
echo ===================================================
echo Sherlock AI - Starting FastAPI Backend Server
echo ===================================================
cd /d "%~dp0"
echo Checking if port 8000 is already in use...
powershell -NoProfile -Command "$conn = Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue; if ($conn) { Write-Host 'Port 8000 is in use by PID' $conn.OwningProcess '. Stopping existing process...'; Stop-Process -Id $conn.OwningProcess -Force -ErrorAction SilentlyContinue }"

echo Starting backend on http://127.0.0.1:8000...
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
pause
