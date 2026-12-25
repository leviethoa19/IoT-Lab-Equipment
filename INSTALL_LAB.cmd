@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" python -m venv .venv
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" tools/configure.py
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" tools/setup_models.py
if errorlevel 1 exit /b 1
echo Installation complete. Run START_LAB.cmd.
pause
