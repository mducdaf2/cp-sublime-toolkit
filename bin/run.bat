@echo off
setlocal EnableExtensions
set "_CP_FILE="
if "%~1"=="" (
    if exist "%TEMP%\cp_target.txt" (
        set /p _CP_FILE=<"%TEMP%\cp_target.txt"
    )
) else (
    set "_CP_FILE=%~f1"
)

if not defined _CP_FILE (
    echo Usage: run ^<file.cpp^>
    echo Or press Ctrl+B in Sublime Text to run the current file.
    exit /b 1
)

for %%I in ("%_CP_FILE%") do set "_CP_FILE=%%~fI"
for %%I in ("%_CP_FILE%") do cd /d "%%~dpI"

set "PYTHONPATH=%~dp0..\src;%PYTHONPATH%"
python -u -m cp_toolkit.runner "%_CP_FILE%" --no-pause
set "_CP_EXIT=%ERRORLEVEL%"
endlocal & exit /b %_CP_EXIT%
