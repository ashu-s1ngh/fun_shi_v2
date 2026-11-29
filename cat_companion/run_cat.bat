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
rem The cat is the folder deskcat in this one, and a Python that was told not
rem to look in the current folder would not find it. So this folder goes first
rem on the cat's path, and what the path held already stays behind it, without
rem its quote marks, which would end the set early. Here and not higher up, so
rem that the setup does not see it. The order matters: the other way round the
rem folder would be put on the path twice.
if defined PYTHONPATH set "PYTHONPATH=%CD%;%PYTHONPATH:"=%"
if not defined PYTHONPATH set "PYTHONPATH=%CD%"
rem pythonw.exe is Python with no console window, so the cat is started on its
rem own and this window can go. start gives no exit code for the cat, so none
rem is checked here. Looked for first: without it start shows a box of its own
rem that says little. The empty quotes are the title start wants before a
rem quoted path.
if not exist ".venv\Scripts\pythonw.exe" goto :nopythonw
rem A cat that is running holds data\cat.lock open, and Windows deletes no
rem file that is held open. So a lock that is still there after the delete
rem means a cat is already here, and no second one is started: two would
rem share one save file. A lock left by a cat that died is deleted, and the
rem start goes on. del gives no exit code when it fails, so the file is
rem looked for again.
if exist "data\cat.lock" del "data\cat.lock" >nul 2>nul
if exist "data\cat.lock" goto :already
start "" ".venv\Scripts\pythonw.exe" -m deskcat
echo The cat is on the desktop.
echo This window closes by itself in a few seconds.
rem About five seconds. timeout would fail in a window with no keyboard.
ping -n 6 127.0.0.1 >nul
exit /b 0

:already
echo The cat is already on the desktop.
echo.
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

:nopythonw
echo The file .venv\Scripts\pythonw.exe is missing, so delete the folder .venv and start this again.
goto :stop

:stop
echo.
pause
exit /b 1
