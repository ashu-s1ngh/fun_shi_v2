@echo off
rem Double-click this file to start the desktop cat on Windows.
rem The first run sets up .venv inside this folder; later runs start at once.

setlocal
cd /d "%~dp0"
if errorlevel 1 goto :nofolder

if not exist ".venv\tmp" mkdir ".venv\tmp"
set "TMP=%CD%\.venv\tmp"
set "TEMP=%CD%\.venv\tmp"
set "PIP_CONFIG_FILE=nul"
set "PIP_DISABLE_PIP_VERSION_CHECK=1"
set "PIP_NO_CACHE_DIR=1"

if exist ".venv\Scripts\python.exe" goto :run

echo First run: setting up, needs internet once...
set "PY="
where py >nul 2>nul
if not errorlevel 1 set "PY=py -3"
if defined PY goto :makevenv
where python >nul 2>nul
if not errorlevel 1 set "PY=python"
if not defined PY goto :nopython

:makevenv
%PY% -m venv .venv
if errorlevel 1 goto :novenv
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto :nopip

:run
".venv\Scripts\python.exe" -m deskcat
if errorlevel 1 goto :failed
pause
exit /b 0

:nofolder
echo Could not open the folder this file is in.
goto :stop

:nopython
echo Python was not found. Install Python 3.11 or newer from python.org first.
goto :stop

:novenv
echo Could not create .venv. Install Python 3.11 or newer from python.org first.
goto :stop

:nopip
echo Could not install what the cat needs.
goto :stop

:failed
echo The cat stopped with an error, see above.
goto :stop

:stop
echo.
pause
exit /b 1
