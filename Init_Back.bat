@echo off
title Document Processing System - Backend
rem ============================================================
rem Init_Back.bat
rem Sets up the virtual environment, installs dependencies, and
rem starts the FastAPI development server with Swagger UI.
rem
rem The window stays open so you can read any output or errors.
rem ============================================================

rem Move to the directory where this .bat file lives.
cd /d "%~dp0"

echo ============================================================
echo  Document Processing System - Backend Initialization
echo ============================================================
echo.

rem --- Step 1: Create virtual environment if missing ----------
if not exist "venv\Scripts\activate.bat" (
    echo [1/3] Creating virtual environment...
    python -m venv venv
    if errorlevel 1 (
        echo.
        echo ERROR: Failed to create virtual environment.
        echo Make sure Python 3.11+ is installed and available in PATH.
        echo.
        pause
        exit /b 1
    )
    echo       Virtual environment created.
) else (
    echo [1/3] Virtual environment already exists.
)
echo.

rem --- Step 2: Activate venv and install dependencies ---------
echo [2/3] Activating virtual environment and installing dependencies...
call "venv\Scripts\activate.bat"
if errorlevel 1 (
    echo.
    echo ERROR: Could not activate virtual environment.
    echo.
    pause
    exit /b 1
)

pip install -r requirements.txt --quiet
if errorlevel 1 (
    echo.
    echo ERROR: Failed to install dependencies.
    echo.
    pause
    exit /b 1
)
echo       Dependencies installed.
echo.

rem --- Step 3: Start the server -------------------------------
echo [3/3] Starting FastAPI server...
echo.
echo ============================================================
echo  Swagger UI:  http://127.0.0.1:8000/docs
echo  ReDoc:       http://127.0.0.1:8000/redoc
echo  API base:    http://127.0.0.1:8000
echo ============================================================
echo.
echo  Press Ctrl+C to stop the server.
echo.

python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

rem If the server exits (error or Ctrl+C), keep the window open.
echo.
echo Server stopped.
pause
