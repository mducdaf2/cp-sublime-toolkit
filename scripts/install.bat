@echo off
setlocal
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1" %*
set "_CP_EXIT=%ERRORLEVEL%"
endlocal & exit /b %_CP_EXIT%
