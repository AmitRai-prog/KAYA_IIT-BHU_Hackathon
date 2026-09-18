@echo off
echo ===================================================
echo Sherlock AI - Running Clean-Slate Reproduction
echo ===================================================
cd /d "%~dp0"
.\.venv\Scripts\python.exe -m backend.reproduce_pipeline
pause
