@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 goto missing
py -3.12 -c "import sys; assert sys.version_info[:2] == (3, 12)" >nul 2>nul
if errorlevel 1 goto missing
py -3.12 sistema-maestro\scripts\mm110_teacher_local.py
if errorlevel 1 pause
exit /b
:missing
echo Instale Python 3.12 desde https://www.python.org/downloads/ con el lanzador py.
pause
exit /b 1
