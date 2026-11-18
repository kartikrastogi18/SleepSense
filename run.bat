@echo off
REM One-click start for Windows: creates the virtual environment on first run,
REM trains the model if needed, then starts the server and opens the browser.
cd /d "%~dp0"

if not exist .venv (
    echo [1/3] Creating virtual environment...
    python -m venv .venv || goto :error
    echo [2/3] Installing packages - this takes a few minutes the first time...
    .venv\Scripts\python.exe -m pip install --upgrade pip >nul
    .venv\Scripts\python.exe -m pip install -r requirements.txt || goto :error
)

if not exist artifacts\model.joblib (
    echo Training the model...
    .venv\Scripts\python.exe -m ml.train || goto :error
)

echo [3/3] Starting SleepSense at http://localhost:8000
start "" http://localhost:8000
.venv\Scripts\python.exe -m uvicorn backend.app.main:app --port 8000
goto :eof

:error
echo.
echo Something went wrong. Make sure Python 3.10+ is installed and on PATH.
pause
