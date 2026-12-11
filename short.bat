@echo off
rem ARRASTRA una carpeta de videos sobre este archivo (o doble clic para usar la carpeta actual).
if not "%~1"=="" cd /d "%~1"
echo Carpeta: %CD%
claude "Usa el MCP shortforge: ejecuta el prompt /short. Revisa esta carpeta y preguntame SOLO el tema; luego haz el short completo."
