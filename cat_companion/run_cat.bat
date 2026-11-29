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
echo Starting the cat...
rem The tries are counted from here, and the script runs on into the loop.
set "TRIES=0"

:starting
rem A cat that cannot start ends at once and without a word, so the lock is
rem asked whether a cat came. A loop and not one fixed wait: a quick PC
rem hears that the cat is there after a second, a slow one is given ten
rem tries. ping -n 2 is about one second. Still there after the delete
rem means the cat holds the lock. One left by a cat that broke is deleted
rem by the look and never counts.
ping -n 2 127.0.0.1 >nul
if exist "data\cat.lock" del "data\cat.lock" >nul 2>nul
if exist "data\cat.lock" goto :started
set /a TRIES+=1
if not "%TRIES%"=="10" goto :starting
rem No cat came. The reason is in the cat's log, so its last 15 lines are
rem shown, by python.exe and not pythonw.exe: this one must print into this
rem window. The code holds single quotes only and no percent sign, because
rem cmd.exe reads double quotes and percent signs. It shows no error of its
rem own: a log that is missing gives one plain line, and what cannot be
rem read or shown is replaced. The log is added to at each start, so its
rem lines that begin with --- started say which start the others are from.
echo.
".venv\Scripts\python.exe" -c "import pathlib, sys; sys.stdout.reconfigure(errors='replace'); p = pathlib.Path('data/cat.log'); print(*(p.read_text(encoding='utf-8', errors='replace').splitlines()[-15:] if p.is_file() else ['The cat wrote no log.']), sep='\n')"
echo The cat could not start. The lines above are the end of data\cat.log in this folder.
goto :stop

:started
rem Said only now that the lock was seen, so not for a cat that never came.
echo The cat is on the desktop.
echo This window closes by itself in a few seconds.
rem About five seconds. timeout would fail in a window with no keyboard.
ping -n 6 127.0.0.1 >nul
exit /b 0

:already
echo The cat is already on the desktop.
rem There is no tray icon yet, so this window is the way to put the cat away.
rem The answer is emptied first: set /p leaves it as it was when Enter alone
rem is pressed, and one left over from before would be taken for an answer.
set "ANSWER="
set /p "ANSWER=Type S and press Enter to put the cat away, or press Enter alone to leave it there: "
rem No answer, or one that is not S: the cat stays and this window goes at
rem once, the owner has just answered and nothing is left to read. Not set
rem is asked first: on a name that is not set the line after it would give
rem back its own text. That line takes the quote marks out, because one in
rem the answer would break the line that compares it.
if not defined ANSWER exit /b 0
set "ANSWER=%ANSWER:"=%"
if /i not "%ANSWER%"=="S" exit /b 0
rem The cat looks for this file, saves and ends within about a second.
rem Written the way the setup mark is, here and nowhere else.
type nul > "data\cat.stop"
echo The cat was asked to go away.
rem The tries are counted from here, and the script runs on into the loop.
set "TRIES=0"

:waiting
rem The cat looks for the stop file once a second, so the wait comes before
rem the first look. ping -n 2 is about one second. Then the same two lines
rem as before the start: a lock that can be deleted is held by no cat, so
rem one left by a cat that ended without deleting it counts as gone.
ping -n 2 127.0.0.1 >nul
if exist "data\cat.lock" del "data\cat.lock" >nul 2>nul
if not exist "data\cat.lock" goto :gone
rem Ten tries, about ten seconds in all: the cat needs up to a second to
rem see the file, then it saves, and a PC may be slow.
set /a TRIES+=1
if not "%TRIES%"=="10" goto :waiting
rem The stop file is left where it is. A cat that is only busy still goes
rem when it looks, and one left by a cat that died is cleared by the next
rem cat's own start.
echo The cat did not go away. Start this again and answer S once more.
goto :stop

:gone
rem As after a good start: nothing is left to do, so no key is asked for.
echo The cat was put away. Double-click this file again to bring it back.
echo This window closes by itself in a few seconds.
ping -n 6 127.0.0.1 >nul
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
