@echo off
echo ==========================================
echo Starting Football AI Analytics...
echo ==========================================

:: Check if venv exists
if not exist "venv" (
    echo [ERROR] Virtual environment (venv) not found.
    echo Please run setup.bat first.
    pause
    exit /b
)

:: Start API
echo Starting API Server...
start "API Server" cmd /k "call venv\Scripts\activate && python -m uvicorn app.main:app --host 0.0.0.0 --port 8000"

:: Start Celery Worker
:: -P solo is used for better stability on Windows AI tasks
echo Starting AI Worker...
start "AI Worker" cmd /k "call venv\Scripts\activate && celery -A worker.tasks worker --loglevel=info -P solo --concurrency=1"

:: Start Frontend
echo Starting Frontend...
cd frontend
if exist "package.json" (
    start "Frontend" cmd /k "npm run dev"
) else (
    echo [WARNING] Frontend directory or package.json not found.
)
cd ..

echo ==========================================
echo All services are starting in separate windows!
echo API: http://localhost:8000
echo Frontend: http://localhost:3000
echo ==========================================
echo Keep the windows open while using the app.
pause
