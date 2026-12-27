@echo off
title FreshWomen S3 - Detector
cd /d "%~dp0"
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -NoExit -File "%~dp0FreshWomen-Detector-Persistente.ps1"
echo.
echo PowerShell termino. Pulsa una tecla para cerrar.
pause >nul