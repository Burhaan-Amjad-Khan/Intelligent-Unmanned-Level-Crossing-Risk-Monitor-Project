@echo off
title Level-Crossing Risk Monitor
REM One-command launcher for the Intelligent Unmanned Level-Crossing Risk Monitor.
REM Double-clicking this file is enough: it updates the code, creates/activates the
REM venv, installs anything missing, then runs the app.
cd /d "%~dp0"

REM Best-effort self-update: silently skipped when offline or not a git clone.
where git >nul 2>nul && git pull --ff-only >nul 2>nul

where python >nul 2>nul
if errorlevel 1 (
    echo python not found - install Python 3.11+ from https://www.python.org/downloads/
    echo and tick "Add python.exe to PATH" during installation.
    pause
    exit /b 1
)

if not exist .venv (
    echo [setup] creating virtual environment ^(.venv^)...
    python -m venv .venv
)

call .venv\Scripts\activate.bat

python -c "import streamlit" >nul 2>nul
if errorlevel 1 (
    echo [setup] installing dependencies - first run only, ~5 min...
    python -m pip install --upgrade pip
    pip install -r requirements.txt
)

python -c "import torch" >nul 2>nul
if errorlevel 1 (
    echo.
    echo [warn] PyTorch failed to import. The app will still open, but YOLO detection
    echo        will be unavailable. If the error mentions WinError 4551 or "Application
    echo        Control policy", Windows Smart App Control is blocking PyTorch's DLLs:
    echo        Windows Security ^> App ^& browser control ^> Smart App Control settings
    echo        ^> Off, then close this window and run run.bat again. The demo scene
    echo        works either way.
    echo.
)

echo [run] opening http://localhost:8501  ^(stop with Ctrl+C^)
python -m streamlit run app.py
pause
