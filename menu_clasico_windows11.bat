@echo off
rem OPCIONAL: en Windows 11 hace que el clic derecho muestre SIEMPRE el menu completo (donde sale "Crear short con Shortforge").
rem Para deshacerlo: menu_clasico_deshacer.bat
reg add "HKCU\Software\Classes\CLSID\{86ca1aa0-34aa-4e8b-a509-50c905bae2a2}\InprocServer32" /ve /d "" /f
taskkill /f /im explorer.exe >nul & start explorer.exe
echo Listo: ahora el clic derecho en una carpeta muestra "Crear short con Shortforge" directamente.
pause
