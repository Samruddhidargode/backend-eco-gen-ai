@echo off
echo Starting ECO GEN AI Carbon Platform API...
echo.

REM Kill any existing process on port 8000
echo Checking if port 8000 is in use...
for /f "tokens=5" %%a in ('netstat -aon ^| findstr :8000 ^| findstr LISTENING') do (
    echo Killing existing process on port 8000 (PID: %%a)
    taskkill /PID %%a /F >nul 2>&1
)
timeout /t 2 /nobreak >nul

cd /d "%~dp0"
set DATABASE_URL=postgresql://postgres:root@127.0.0.1:5432/carbon_platform
set PYTHONPATH=%~dp0
python start_server.py
pause
