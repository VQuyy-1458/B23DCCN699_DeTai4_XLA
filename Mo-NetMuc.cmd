@echo off
cd /d "%~dp0"
set "PYTHONPATH=%~dp0dependencies"
set "PYTHONDONTWRITEBYTECODE=1"
set "PY=C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1123-915-0_26.1123.915.0_x64__3k8sg7r9htsxt/dependencies/python/python.exe"
if not exist "%PY%" set "PY=python"
"%PY%" app.py
pause