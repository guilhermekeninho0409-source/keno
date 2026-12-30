@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Ambiente nao instalado. Execute scripts\install.ps1 primeiro.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" app.py
