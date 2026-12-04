@echo off
REM Deco Store AI Video Studio - abre la interfaz en el navegador
cd /d "%~dp0"
if exist .venv\Scripts\python.exe (
  .venv\Scripts\python.exe -m studio.app
) else (
  python -m studio.app
)
pause
