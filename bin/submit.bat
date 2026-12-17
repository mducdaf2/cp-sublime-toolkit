@echo off
setlocal EnableExtensions
set "PYTHONPATH=%~dp0..\src;%PYTHONPATH%"
python -u -m cp_toolkit.submitter %*
set "_CP_EXIT=%ERRORLEVEL%"
endlocal & exit /b %_CP_EXIT%
