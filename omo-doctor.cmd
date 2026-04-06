@echo off
setlocal
call "%APPDATA%\npm\oh-my-opencode.cmd" doctor
exit /b %ERRORLEVEL%
