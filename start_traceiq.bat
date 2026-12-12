@echo off
setlocal EnableExtensions

title TRACEIQ Launcher
cd /d "%~dp0"

set "NO_BROWSER=0"
if /I "%~1"=="--no-browser" set "NO_BROWSER=1"

echo ============================================================
echo   TRACEIQ - AI-Powered Root Cause Investigation Launcher
echo ============================================================
echo.

REM --- Check Python ---
where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not on PATH.
    echo Please install Python 3.11+ from https://www.python.org/downloads/
    pause
    exit /b 1
)

REM --- Check Node.js / npm (also check local portable Node path if present) ---
where npm.cmd >nul 2>&1
if errorlevel 1 (
    if exist "%USERPROFILE%\.local\nodejs\node-v22.14.0-win-x64\npm.cmd" (
        set "PATH=%USERPROFILE%\.local\nodejs\node-v22.14.0-win-x64;%PATH%"
    )
)
where npm.cmd >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js / npm is not installed or not on PATH.
    echo Please install Node.js 20 LTS+ from https://nodejs.org/
    pause
    exit /b 1
)

REM --- Ensure .env exists (copied from .env.example without real secrets) ---
if not exist ".env" (
    if exist ".env.example" (
        copy /Y ".env.example" ".env" >nul
        echo [INFO] Created .env from .env.example ^(edit .env to add GEMINI_API_KEY if desired^).
    )
)

REM --- Choose Python interpreter (prefer local .venv if present) ---
set "PY_BIN=python"
if exist ".venv\Scripts\python.exe" (
    set "PY_BIN=.venv\Scripts\python.exe"
)

REM --- Install backend dependencies only if missing ---
"%PY_BIN%" -c "import fastapi, uvicorn, pydantic, dotenv" >nul 2>&1
if errorlevel 1 (
    echo [INFO] Installing Python backend dependencies from requirements.txt...
    "%PY_BIN%" -m pip install -r requirements.txt
    if errorlevel 1 (
        echo [ERROR] Failed to install Python dependencies.
        pause
        exit /b 1
    )
)

REM --- Install frontend dependencies only if node_modules is missing ---
if not exist "frontend\node_modules" (
    echo [INFO] Installing frontend npm dependencies ^(first run only^)...
    pushd frontend
    call npm.cmd install
    if errorlevel 1 (
        popd
        echo [ERROR] Failed to install frontend dependencies.
        pause
        exit /b 1
    )
    popd
)

echo [INFO] Starting TRACEIQ Backend on http://127.0.0.1:8000 ...
start "TRACEIQ Backend (Port 8000)" cmd /k "cd /d "%~dp0" && "%PY_BIN%" -m uvicorn backend.main:app --host 127.0.0.1 --port 8000"

echo [INFO] Starting TRACEIQ Frontend on http://127.0.0.1:5173 ...
start "TRACEIQ Frontend (Port 5173)" cmd /k "set "PATH=%PATH%" && cd /d "%~dp0frontend" && npm.cmd run dev"

echo [INFO] Waiting for backend health check...
set "READY=0"
for /L %%I in (1,1,15) do (
    "%PY_BIN%" -c "import urllib.request, sys; r=urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=2); sys.exit(0 if r.status==200 else 1)" >nul 2>&1
    if not errorlevel 1 (
        set "READY=1"
        goto :launched
    )
    "%PY_BIN%" -c "import time; time.sleep(1)" >nul 2>&1
)

:launched
echo.
if "%READY%"=="1" (
    echo [OK] TRACEIQ Backend is healthy at http://127.0.0.1:8000
) else (
    echo [WARN] Backend is still starting; check the "TRACEIQ Backend" console window.
)
echo [OK] TRACEIQ Dashboard URL: http://127.0.0.1:5173
echo [OK] Swagger API Docs:      http://127.0.0.1:8000/docs
echo.

if "%NO_BROWSER%"=="0" (
    start "" "http://127.0.0.1:5173"
)

echo Close the two spawned console windows to stop TRACEIQ.
endlocal
exit /b 0
