@echo off
setlocal
rem Instalacion de un solo clic: conecta el MCP, instala los agentes, agrega "clic derecho" y acceso directo.
set "PY=%~dp0.venv311\Scripts\python.exe"
if not exist "%PY%" set "PY=%~dp0.venv\Scripts\python.exe"
set "PYW=%PY:python.exe=pythonw.exe%"

echo [0/4] Instalando dependencias (Whisper para subtitulos exactos)...
"%PY%" -m pip install -q -r "%~dp0requirements.txt"

echo [1/4] Conectando el MCP a Claude Code...
claude mcp remove shortforge --scope user >nul 2>&1
claude mcp add shortforge --scope user -- "%PY%" "%~dp0server.py"

echo [2/4] Instalando agentes (guionista y control de calidad)...
if not exist "%USERPROFILE%\.claude\agents" mkdir "%USERPROFILE%\.claude\agents"
copy /Y "%~dp0agents\*.md" "%USERPROFILE%\.claude\agents\" >nul
if not exist "%USERPROFILE%\.claude\skills\ver-video" mkdir "%USERPROFILE%\.claude\skills\ver-video"
copy /Y "%~dp0.claude\skills\ver-video\SKILL.md" "%USERPROFILE%\.claude\skills\ver-video\" >nul

echo [3/4] Agregando "Crear short con Shortforge" al clic derecho...
reg add "HKCU\Software\Classes\Directory\shell\Shortforge" /ve /d "Crear short con Shortforge" /f >nul
reg add "HKCU\Software\Classes\Directory\shell\Shortforge\command" /ve /d "\"%PYW%\" \"%~dp0launcher.pyw\" \"%%1\"" /f >nul
reg add "HKCU\Software\Classes\Directory\Background\shell\Shortforge" /ve /d "Crear short con Shortforge" /f >nul
reg add "HKCU\Software\Classes\Directory\Background\shell\Shortforge\command" /ve /d "\"%PYW%\" \"%~dp0launcher.pyw\" \"%%V\"" /f >nul

echo [4/4] Creando acceso directo en el escritorio...
powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\Shortforge.lnk'); $s.TargetPath='%PYW%'; $s.Arguments='\"%~dp0launcher.pyw\"'; $s.WorkingDirectory='%~dp0'; $s.Save()"

echo.
echo Listo. Abriendo Shortforge...
start "" "%PYW%" "%~dp0launcher.pyw"
