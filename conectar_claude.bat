@echo off
rem Conecta este editor a Claude Code (se hace una sola vez).
set "PY=%~dp0.venv311\Scripts\python.exe"
if not exist "%PY%" set "PY=%~dp0.venv\Scripts\python.exe"
claude mcp add shortforge --scope user -- "%PY%" "%~dp0server.py"
echo.
echo Listo. Abre Claude Code en la carpeta de tus videos y pidele lo que quieras.
