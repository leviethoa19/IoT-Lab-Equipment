@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Run INSTALL_LAB.cmd first.
 pause
 exit /b 1
)
echo Open http://127.0.0.1:8000 in Chrome or Edge.
".venv\Scripts\python.exe" run.py
pause
