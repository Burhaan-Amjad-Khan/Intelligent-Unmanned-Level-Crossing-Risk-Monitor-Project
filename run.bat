@echo off
REM One-command launcher for the Intelligent Unmanned Level-Crossing Risk Monitor.
REM Creates/activates the venv, installs anything missing, then runs the app.
cd /d "%~dp0"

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

echo [run] opening http://localhost:8501  ^(stop with Ctrl+C^)
python -m streamlit run app.py
pause
