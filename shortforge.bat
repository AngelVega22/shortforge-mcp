@echo off
rem Atajo: shortforge voz "texto"   |   shortforge render examples\ejemplo.json
set "PY=%~dp0.venv311\Scripts\python.exe"
if not exist "%PY%" set "PY=%~dp0.venv\Scripts\python.exe"
"%PY%" "%~dp0cli.py" %*
