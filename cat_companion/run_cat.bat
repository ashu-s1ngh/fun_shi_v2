@echo off
rem Double-click this file to start the desktop cat on Windows.
rem The first run sets up .venv inside this folder; later runs start at once.
rem A setup that did not finish is done again on the next run.

setlocal
cd /d "%~dp0"
if not "%errorlevel%"=="0" goto :nofolder

if not exist ".venv\tmp" mkdir ".venv\tmp"
set "TMP=%CD%\.venv\tmp"
set "TEMP=%CD%\.venv\tmp"
set "PIP_CONFIG_FILE=nul"
set "PIP_DISABLE_PIP_VERSION_CHECK=1"
set "PIP_NO_CACHE_DIR=1"

if exist ".venv\setup_done" goto :run

echo First run: setting up, needs internet once...
set "PY="
where py >nul 2>nul
if "%errorlevel%"=="0" set "PY=py -3"
if defined PY goto :setup
where python >nul 2>nul
if "%errorlevel%"=="0" set "PY=python"
if not defined PY goto :nopython

:setup
%PY% -c "import sys; sys.exit(sys.version_info < (3, 11))"
if not "%errorlevel%"=="0" goto :oldpython
%PY% -m venv .venv
if not "%errorlevel%"=="0" goto :novenv
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if not "%errorlevel%"=="0" goto :nopip
type nul > ".venv\setup_done"

:run
".venv\Scripts\python.exe" -m deskcat
if not "%errorlevel%"=="0" goto :failed
pause
exit /b 0

:nofolder
echo Could not open the folder this file is in.
goto :stop

:nopython
echo Python was not found. Install Python 3.11 or newer from python.org first.
goto :stop

:oldpython
echo Python 3.11 or newer is needed, but this PC has:
%PY% -V
echo Install a newer Python from python.org first.
goto :stop

:novenv
echo Could not create .venv in this folder. Check that the folder is not read-only, then start this again.
goto :stop

:nopip
echo Could not install what the cat needs. Check the internet, then start this again.
goto :stop

:failed
echo The cat stopped with an error, see above.
goto :stop

:stop
echo.
pause
exit /b 1
