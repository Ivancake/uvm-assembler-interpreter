@echo off
python "%~dp0src\interpreter.py" %*
exit /b %errorlevel%
