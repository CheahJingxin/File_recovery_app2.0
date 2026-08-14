@echo off
REM Launches the app in demo/mock mode — no phone or native build required.
cd /d "%~dp0..\python"
set FILE_RECOVERY_MOCK=1
"..\.venv\Scripts\python.exe" -m app
