@echo off
echo ==========================================
echo Football AI Analytics - Setup
echo ==========================================

:: Check for Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo Python is not installed or not in PATH. Please install Python 3.10 or higher.
    pause
    exit /b
)

:: Create virtual environment
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
)

:: Activate venv and install dependencies
echo Installing Python dependencies...
call venv\Scripts\activate
pip install --upgrade pip
pip install -r requirements.txt
pip install -e ./sports-repo

:: Check for Node.js
node --version >nul 2>&1
if %errorlevel% neq 0 (
    echo Node.js is not installed or not in PATH. Please install Node.js.
    pause
    exit /b
)

:: Install frontend dependencies
echo Installing Frontend dependencies...
cd frontend
if exist "package.json" (
    call npm install
)
cd ..

echo ==========================================
echo Setup complete! Now you can run the app using run.bat
echo ==========================================
pause
