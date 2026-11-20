@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0iniciar_club_girassol.ps1"
if errorlevel 1 pause
endlocal
