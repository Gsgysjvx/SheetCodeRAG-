@echo off
setlocal
pushd "%~dp0"
call "%APPDATA%\npm\opencode.cmd" %*
set "EXIT_CODE=%ERRORLEVEL%"
popd
exit /b %EXIT_CODE%
