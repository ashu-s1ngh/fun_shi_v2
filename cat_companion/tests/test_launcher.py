import contextlib
import os
import re
import shutil
import signal
import subprocess
import sys

import pytest

from deskcat.__main__ import NO_WINDOW_HERE, main

from .conftest import PROJECT_ROOT

LAUNCHER = PROJECT_ROOT / "run_cat.command"
WINDOWS_LAUNCHER = PROJECT_ROOT / "run_cat.bat"

VERSION_CHECK = "import sys; sys.exit(sys.version_info < (3, 11))"
NO_VENV = (
    "Could not create .venv in this folder. "
    "Check that the folder is not read-only, then start this again."
)

# On Windows "bash" may only be the WSL starter, which cannot read these paths.
needs_bash = pytest.mark.skipif(
    sys.platform == "win32" or shutil.which("bash") is None,
    reason="needs a Unix bash",
)

# Stands in for python3 and for .venv/bin/python. The first install fails.
# The launcher's own small program that starts the cat is run by a real
# Python, with a wait of the test's choosing in place of the launcher's; the
# cat it starts is this file again, which turns into FAKE_CAT. No real cat.
FAKE_PYTHON = """#!/bin/bash
case "$*" in
    -c*start_new_session*)
        echo "start $3 ${*:4}" >> calls.log
        exec "$REAL_PYTHON" -c "$2" "${FAKE_WAIT:-0.05}" "${@:4}" ;;
    "-m deskcat")
        echo $$ >> cats.pids
        echo "${PYTHONPATH-not set}" > cat.pythonpath
        [ -z "$FAKE_CAT_DIES" ] || { echo "no screen is attached"; echo "said on stderr" >&2; exit 1; }
        [ -z "$FAKE_CAT_STAYS" ] || { trap '' TERM; exec "$REAL_PYTHON" -c "$CAT_THAT_STAYS" -m deskcat; }
        exec "$REAL_PYTHON" -c "$FAKE_CAT" -m deskcat ;;
esac
echo "$*" >> calls.log
case "$*" in
    -c*) exit "${FAKE_PYTHON_TOO_OLD:-0}" ;;
    -V) echo "Python 3.9.6" ;;
    "-m venv .venv")
        mkdir -p .venv/bin && cp "$0" .venv/bin/python
        exit "${FAKE_VENV_FAILS:-0}" ;;
    "-m pip install"*) [ -e failed_once ] || { touch failed_once; exit 1; } ;;
esac
"""

# A cat that only waits. A plain kill makes it "save" and end, as the real one
# does; left alone it ends by itself after a minute.
FAKE_CAT = (
    "import signal, sys; signal.alarm(60); "
    "signal.signal(signal.SIGTERM, lambda *_: (open('saved', 'w').close(), sys.exit(0))); signal.pause()"
)
# A cat that a plain kill does not end (FAKE_CAT_STAYS). The fake python3
# stops listening for that kill before it turns into this cat, so no kill can
# come too early. It too ends by itself after a minute.
CAT_THAT_STAYS = "import signal; signal.alarm(60); signal.pause()"
START = "start 2 .venv/bin/python -m deskcat"


def is_a_cat(pid):
    found = subprocess.run(["ps", "-ww", "-p", str(pid), "-o", "command="], capture_output=True, text=True)
    return "-m deskcat" in found.stdout


def test_main_says_plainly_that_there_is_no_window_for_this_system_yet(capsys, monkeypatch):
    monkeypatch.setattr(sys, "platform", "linux")
    assert main() == 0
    assert capsys.readouterr().out.strip() == NO_WINDOW_HERE
    assert "no window for this system yet" in NO_WINDOW_HERE
    assert NO_WINDOW_HERE.endswith("It runs on macOS and on Windows.")


def test_launcher_can_be_double_clicked():
    assert os.access(LAUNCHER, os.X_OK)
    assert LAUNCHER.read_text().startswith("#!/bin/bash\n")


@needs_bash
def test_launcher_is_valid_bash():
    assert subprocess.run(["bash", "-n", str(LAUNCHER)]).returncode == 0


def test_launcher_works_from_its_own_folder_and_stays_inside_it():
    text = LAUNCHER.read_text()
    assert 'cd "$(dirname "$0")"' in text
    assert 'TMPDIR="$PWD/.venv/tmp"' in text
    assert ".venv/bin/python -m deskcat" in text


def test_launcher_marks_setup_done_only_after_the_install_worked():
    text = LAUNCHER.read_text()
    assert "if [ ! -f .venv/setup_done ]; then" in text
    assert text.count("setup_done") == 2
    install = text.index("-m pip install -r requirements.txt ||")
    assert install < text.index("touch .venv/setup_done") < text.index("\nfi\n")


def test_launcher_checks_the_python_version_before_making_the_venv():
    text = LAUNCHER.read_text()
    check = text.index(f"python3 -c '{VERSION_CHECK}' ||")
    assert check < text.index("python3 -m venv .venv")
    assert "Python 3.11 or newer is needed" in text


def test_launcher_says_what_to_do_when_the_venv_cannot_be_made():
    lines = LAUNCHER.read_text().splitlines()
    told = lines[lines.index("    python3 -m venv .venv ||") + 1]
    assert told.strip().startswith("stop ") and NO_VENV in told
    assert "3.11" not in told and "python.org" not in told


@pytest.fixture
def launch(tmp_path):
    """Run a copy of the launcher in tmp_path with the fake python3 on PATH.
    Every fake cat it started is ended afterwards, also when the test failed."""
    shutil.copy(LAUNCHER, tmp_path)
    (tmp_path / "requirements.txt").write_text("")
    (tmp_path / "home").mkdir()
    fake = tmp_path / "bin" / "python3"
    fake.parent.mkdir()
    fake.write_text(FAKE_PYTHON)
    fake.chmod(0o755)
    # Nothing in the launcher may open or close a window: this would show it.
    (fake.parent / "osascript").write_text('#!/bin/bash\necho "osascript $*" >> calls.log\n')
    (fake.parent / "osascript").chmod(0o755)
    path = f"{fake.parent}{os.pathsep}{os.environ['PATH']}"
    fakes = {"PATH": path, "HOME": str(tmp_path / "home"), "REAL_PYTHON": sys.executable, "FAKE_CAT": FAKE_CAT}
    fakes["CAT_THAT_STAYS"] = CAT_THAT_STAYS

    def run(stdin=subprocess.DEVNULL, **extra):
        return subprocess.run(
            ["bash", str(tmp_path / LAUNCHER.name)],
            cwd=tmp_path,
            env={**os.environ, **fakes, **extra},
            stdin=stdin,
            capture_output=True,
            text=True,
            timeout=20,
        )

    try:
        yield run
    finally:
        for pid in cats(tmp_path):
            if is_a_cat(pid):
                os.kill(pid, signal.SIGKILL)


@pytest.fixture
def start(launch, tmp_path):
    """The same, in a folder where the first run's setup is already done."""
    (tmp_path / ".venv" / "bin").mkdir(parents=True)
    shutil.copy(tmp_path / "bin" / "python3", tmp_path / ".venv" / "bin" / "python")
    (tmp_path / ".venv" / "setup_done").touch()
    return launch


def cats(folder):
    """The process number of every fake cat started in this folder, oldest first."""
    started = folder / "cats.pids"
    return [int(line) for line in started.read_text().split()] if started.exists() else []


def end(pid):
    """End a fake cat at once, and come back only when it is gone."""
    os.kill(pid, signal.SIGKILL)
    for _ in range(2000):
        if not is_a_cat(pid):
            return
    raise AssertionError(f"the fake cat {pid} did not end")


@contextlib.contextmanager
def keyboard(keys=None):
    """For the launcher's stdin: these keys and then nothing more. With None
    it is a keyboard that nobody touches, where waiting for a key never ends."""
    reader, writer = os.pipe()
    try:
        if keys is not None:
            os.write(writer, keys.encode())
            os.close(writer)
            writer = None
        yield reader
    finally:
        os.close(reader)
        if writer is not None:
            os.close(writer)


@needs_bash
def test_launcher_tries_a_failed_install_again(launch, tmp_path):
    marker = tmp_path / ".venv" / "setup_done"
    install = "-m pip install -r requirements.txt"

    def calls():
        return (tmp_path / "calls.log").read_text().splitlines()

    first = launch()
    assert first.returncode == 1 and "Could not install" in first.stdout
    assert not marker.exists() and START not in calls() and cats(tmp_path) == []

    second = launch()
    assert second.returncode == 0 and marker.exists()
    assert calls().count(install) == 2
    assert calls()[-2:] == [install, START]

    end(cats(tmp_path)[0])  # or the next start would only find this cat
    assert launch().returncode == 0
    assert calls().count(install) == 2
    assert calls()[-2:] == [START, START] and len(cats(tmp_path)) == 2


@needs_bash
def test_launcher_refuses_a_python_that_is_too_old(launch, tmp_path):
    result = launch(FAKE_PYTHON_TOO_OLD="1")
    assert result.returncode == 1
    assert "Python 3.11 or newer is needed" in result.stdout
    assert "Python 3.9.6" in result.stdout
    assert not (tmp_path / ".venv" / "bin").exists()


@needs_bash
def test_launcher_stops_when_the_venv_cannot_be_made(launch, tmp_path):
    result = launch(FAKE_VENV_FAILS="1")
    assert result.returncode == 1 and NO_VENV in result.stdout
    calls = (tmp_path / "calls.log").read_text().splitlines()
    assert calls[-1] == "-m venv .venv"
    assert not any("pip" in call or "deskcat" in call for call in calls)
    assert not (tmp_path / ".venv" / "setup_done").exists()


ON_THE_DESKTOP = (
    "The cat is on the desktop. You can close this window.\n"
    "To put the cat away, right-click it (or click the cat face in the menu bar) and choose Quit.\n"
    "Double-clicking this file again and pressing S does the same.\n"
)
NOT_STARTED = "The cat could not start. The lines above are the end of data/cat.log in this folder."


def test_launcher_never_waits_for_a_key_after_a_good_start_and_touches_no_window():
    lines = LAUNCHER.read_text().splitlines()
    # Only stop() waits for a key, and stop() is only for what went wrong.
    assert [line.strip() for line in lines if "pause" in line] == ["pause() {", "pause"]
    assert lines[lines.index("    pause") - 3] == "stop() {"
    assert lines[-1].startswith("stop ")
    text = "\n".join(lines).lower()
    assert not any(word in text for word in ("osascript", "open -", "nohup", "kill -9", "kill -kill"))


def test_launcher_starts_the_cat_in_a_session_of_its_own_and_reads_whole_command_lines():
    text = LAUNCHER.read_text()
    # Closing the window signals everything in its session, and the cat
    # listens for that signal, so ignoring it (nohup) would not be enough.
    assert "start_new_session=True" in text and "stdin=subprocess.DEVNULL" in text
    assert 'ps -ww -p "$pid" -o command=' in text  # without -ww a long line is cut off in a narrow window
    assert '-c "$START_DETACHED" 2 .venv/bin/python -m deskcat > data/cat.pid' in text


@needs_bash
def test_a_good_start_leaves_the_cat_running_on_its_own_and_waits_for_no_key(start, tmp_path):
    with keyboard() as untouched:
        result = start(stdin=untouched)
    assert result.returncode == 0 and result.stdout.endswith(ON_THE_DESKTOP)
    (cat,) = cats(tmp_path)
    assert is_a_cat(cat) and (tmp_path / "data" / "cat.pid").read_text() == f"{cat}\n"
    # In a session of its own: nothing that happens to the launcher's reaches it.
    assert os.getsid(cat) == cat != os.getsid(0)
    assert (tmp_path / "data" / "cat.log").read_text().startswith("--- started 20")
    assert (tmp_path / "calls.log").read_text().splitlines()[-1] == START


@needs_bash
@pytest.mark.parametrize(
    "held, given",
    [
        (None, "{folder}"),
        ("", "{folder}"),  # no stray empty entry: Python reads one as "the current folder"
        ("/some/where:/else", "{folder}:/some/where:/else"),
    ],
)
def test_the_cat_is_given_the_launchers_folder_first_on_its_path_and_keeps_what_was_there(
    start, tmp_path, monkeypatch, held, given
):
    monkeypatch.delenv("PYTHONPATH", raising=False)
    extra = {} if held is None else {"PYTHONPATH": held}
    # With PYTHONSAFEPATH a Python does not look in the current folder by
    # itself, and `-m deskcat` finds the cat only through this path.
    assert start(PYTHONSAFEPATH="1", **extra).returncode == 0
    assert (tmp_path / "cat.pythonpath").read_text() == given.format(folder=tmp_path) + "\n"


@needs_bash
def test_a_cat_that_ends_at_once_shows_the_end_of_its_log_and_says_so(start, tmp_path):
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "cat.log").write_text("".join(f"old line {n}\n" for n in range(30)))
    result = start(FAKE_CAT_DIES="1", FAKE_WAIT="15")
    assert result.returncode == 1
    shown = result.stdout.splitlines()
    assert shown[-5:-2] == ["no screen is attached", "said on stderr", ""] and shown[-2] == NOT_STARTED
    assert "old line 29" in shown and "old line 9" not in shown and "on the desktop" not in result.stdout
    assert not (tmp_path / "data" / "cat.pid").exists()
    assert len(cats(tmp_path)) == 1 and not is_a_cat(cats(tmp_path)[0])


@needs_bash
def test_a_second_start_finds_the_cat_and_leaves_it_alone_unless_s_is_pressed(start, tmp_path):
    assert start().returncode == 0
    (cat,) = cats(tmp_path)
    for keys in ("", "x"):
        with keyboard(keys) as pressed:
            again = start(stdin=pressed)
        assert again.returncode == 0 and again.stdout == "The cat is already on the desktop.\n\n"
    assert cats(tmp_path) == [cat] and is_a_cat(cat) and not (tmp_path / "saved").exists()

    with keyboard("s") as pressed:
        away = start(stdin=pressed)
    assert away.returncode == 0 and away.stdout.splitlines()[-1].startswith("The cat was put away.")
    # Ended by a plain kill, which lets the cat save, and forgotten.
    assert not is_a_cat(cat) and (tmp_path / "saved").exists()
    assert not (tmp_path / "data" / "cat.pid").exists()

    assert start().stdout.endswith(ON_THE_DESKTOP)
    assert len(cats(tmp_path)) == 2 and is_a_cat(cats(tmp_path)[1])


DID_NOT_GO = "The cat did not go away. Start this again and press S once more."


@needs_bash
def test_a_cat_that_a_plain_kill_does_not_end_is_said_so_and_is_not_forgotten(start, tmp_path):
    # The launcher waits for the cat with `sleep`. This one comes back at
    # once and writes down how long it was asked for, so the test need not wait.
    sleep = tmp_path / "bin" / "sleep"
    sleep.write_text('#!/bin/bash\necho "$*" >> sleeps.log\n')
    sleep.chmod(0o755)

    assert start(FAKE_CAT_STAYS="1").returncode == 0
    (cat,) = cats(tmp_path)
    try:
        with keyboard("s") as pressed:
            stuck = start(stdin=pressed)
        assert stuck.returncode == 1
        assert stuck.stdout == f"The cat is already on the desktop.\n\n\n{DID_NOT_GO}\n\n"
        # It was given 50 times a tenth of a second to save and go.
        assert (tmp_path / "sleeps.log").read_text().split() == ["0.1"] * 50
        # Still there and still known: the next start finds this cat and starts no second one.
        assert is_a_cat(cat) and (tmp_path / "data" / "cat.pid").read_text() == f"{cat}\n"
        assert start().stdout == "The cat is already on the desktop.\n\n"
        assert cats(tmp_path) == [cat] and not (tmp_path / "saved").exists()
    finally:
        end(cat)  # a kill that cannot be ignored, and not back before the cat is gone


@needs_bash
@pytest.mark.parametrize("left_over", ["a dead process", "another program", "not a number"])
def test_a_number_left_over_in_the_pid_file_is_not_taken_for_a_cat(start, tmp_path, left_over):
    other = subprocess.Popen([sys.executable, "-c", "import signal; signal.alarm(60); signal.pause()"])
    try:
        if left_over == "a dead process":
            other.kill()
            other.wait()
        (tmp_path / "data").mkdir()
        (tmp_path / "data" / "cat.pid").write_text("12 34\n" if left_over == "not a number" else f"{other.pid}\n")
        with keyboard("s") as pressed:
            result = start(stdin=pressed)
        assert result.returncode == 0 and result.stdout == ON_THE_DESKTOP
        (cat,) = cats(tmp_path)
        assert (tmp_path / "data" / "cat.pid").read_text() == f"{cat}\n"
        assert (other.poll() is None) == (left_over != "a dead process")  # the other program was not touched
    finally:
        other.kill()
        other.wait()


@needs_bash
def test_launcher_writes_nothing_outside_its_own_folder(start, tmp_path):
    def outside():
        folders = (PROJECT_ROOT, PROJECT_ROOT / "data")
        return [(path.name, path.stat().st_mtime_ns) for folder in folders if folder.exists() for path in folder.iterdir()]

    before = outside()
    assert start().returncode == 0
    end(cats(tmp_path)[0])
    assert start(FAKE_CAT_DIES="1", FAKE_WAIT="15").returncode == 1
    assert outside() == before and list((tmp_path / "home").iterdir()) == []
    made = {path.name for path in tmp_path.iterdir()} - {"bin", "home", "calls.log", "cats.pids", "cat.pythonpath"}
    assert made == {LAUNCHER.name, "requirements.txt", ".venv", "data"}
    assert {path.name for path in (tmp_path / "data").iterdir()} == {"cat.log"}
    assert "osascript" not in (tmp_path / "calls.log").read_text()


# The .bat cannot be run on a Mac, so these check its text.

# The empty quotes are the title `start` wants before a quoted path.
WINDOWS_START = 'start "" ".venv\\Scripts\\pythonw.exe" -m deskcat'
NO_PYTHONW = "The file .venv\\Scripts\\pythonw.exe is missing, so delete the folder .venv and start this again."
PYTHONW_CHECK = 'if not exist ".venv\\Scripts\\pythonw.exe" goto :nopythonw'
# A running cat holds the lock open, and Windows deletes no file that is held
# open: still there after the delete means a cat is there.
LOCK_DELETED = 'if exist "data\\cat.lock" del "data\\cat.lock" >nul 2>nul'
LOCK_STILL_THERE = 'if exist "data\\cat.lock" goto :already'
ALREADY_THERE = "The cat is already on the desktop."
# What is asked when a cat is already there, and what S and Enter leads to.
ANSWER_EMPTIED = 'set "ANSWER="'
QUESTION = "Type S and press Enter to put the cat away, or press Enter alone to leave it there: "
ASKED = f'set /p "ANSWER={QUESTION}"'
NO_ANSWER = "if not defined ANSWER exit /b 0"
QUOTES_OUT = 'set "ANSWER=%ANSWER:"=%"'
NOT_S = 'if /i not "%ANSWER%"=="S" exit /b 0'
# The cat ends, with a save, within a second of finding this file.
STOP_WRITTEN = 'type nul > "data\\cat.stop"'
ASKED_TO_GO = "The cat was asked to go away."
# After S: a count, the loop that waits for the cat to go, and its two ends.
COUNT_FROM_0 = 'set "TRIES=0"'
ONE_SECOND = "ping -n 2 127.0.0.1 >nul"
LOCK_GONE = 'if not exist "data\\cat.lock" goto :gone'
ONE_MORE_TRY = "set /a TRIES+=1"
NOT_YET_10 = 'if not "%TRIES%"=="10" goto :waiting'
WINDOWS_DID_NOT_GO = "The cat did not go away. Start this again and answer S once more."
PUT_AWAY = "The cat was put away. Double-click this file again to bring it back."
CLOSES_BY_ITSELF = "This window closes by itself in a few seconds."
FIVE_SECONDS = "ping -n 6 127.0.0.1 >nul"
# After the start: the same count, in a loop that waits for the cat to come.
STARTING = "Starting the cat..."
LOCK_HELD = 'if exist "data\\cat.lock" goto :started'
STILL_NOT_10 = 'if not "%TRIES%"=="10" goto :starting'
WINDOWS_NOT_STARTED = "The cat could not start. The lines above are the end of data\\cat.log in this folder."
# Only single quotes inside and no percent sign: cmd.exe reads double quotes
# and percent signs. No `try` fits on one line, so the log is asked for.
LOG_CODE = (
    "import pathlib, sys; sys.stdout.reconfigure(errors='replace'); p = pathlib.Path('data/cat.log'); "
    "print(*(p.read_text(encoding='utf-8', errors='replace').splitlines()[-15:]"
    " if p.is_file() else ['The cat wrote no log.']), sep='\\n')"
)
LOG_SHOWN = f'".venv\\Scripts\\python.exe" -c "{LOG_CODE}"'
WINDOWS_ON_THE_DESKTOP = "The cat is on the desktop."
# These characters mean something to cmd.exe even inside an echo line.
MEANT_FOR_CMD = set("&|<>()%")


def test_windows_launcher_uses_windows_line_endings():
    data = WINDOWS_LAUNCHER.read_bytes()
    assert data.count(b"\n") == data.count(b"\r\n") > 0


def test_windows_launcher_works_from_its_own_folder_and_stays_inside_it():
    lines = WINDOWS_LAUNCHER.read_text().splitlines()
    assert 'cd /d "%~dp0"' in lines
    assert 'set "TMP=%CD%\\.venv\\tmp"' in lines
    assert 'set "TEMP=%CD%\\.venv\\tmp"' in lines
    assert WINDOWS_START in lines


def test_windows_launcher_puts_its_folder_first_on_the_cats_path_and_keeps_what_was_there():
    lines = WINDOWS_LAUNCHER.read_text().splitlines()
    path = [i for i, line in enumerate(lines) if "PYTHONPATH" in line]
    # In this order: the other way round the second line would find the path
    # the first one has just set, and put the folder on it twice. The :"= takes
    # the quote marks out of the old value, which would end the set early.
    assert [lines[i] for i in path] == [
        'if defined PYTHONPATH set "PYTHONPATH=%CD%;%PYTHONPATH:"=%"',
        'if not defined PYTHONPATH set "PYTHONPATH=%CD%"',
    ]
    # After the setup, so that venv and pip do not see it, and before the cat.
    assert lines.index(":run") < path[0] and path[1] == path[0] + 1
    assert path[1] < lines.index(WINDOWS_START)


def test_windows_launcher_starts_the_cat_on_its_own_with_no_console_and_closes_by_itself():
    lines = [line for line in WINDOWS_LAUNCHER.read_text().splitlines() if not line.startswith("rem ")]
    run, start = lines.index(":run"), lines.index(WINDOWS_START)
    # Nothing is left that runs the cat and waits for it, a console window
    # open all the while.
    assert run < start and [line for line in lines if "-m deskcat" in line] == [WINDOWS_START]
    # Looked for first: without it `start` shows a box of its own that says little.
    assert PYTHONW_CHECK in lines[run:start]
    missing = lines.index(":nopythonw")
    assert lines[missing + 1 : missing + 3] == [f"echo {NO_PYTHONW}", "goto :stop"]
    # `start` gives no exit code for the cat, so the lock is asked whether
    # one came: a line of words, the count's start, and the script runs on
    # into the loop that waits for it.
    assert lines[start + 1 : start + 5] == [f"echo {STARTING}", COUNT_FROM_0, "", ":starting"]
    # A cat that came: two lines of words, about five seconds (`timeout`
    # fails in a window with no keyboard) and the window goes, with no key
    # waited for.
    assert commands_under(lines, ":started") == [
        f"echo {WINDOWS_ON_THE_DESKTOP}",
        f"echo {CLOSES_BY_ITSELF}",
        FIVE_SECONDS,
        "exit /b 0",
    ]
    assert "pause" not in lines[run : lines.index(":already")]
    assert not MEANT_FOR_CMD & set(STARTING + WINDOWS_ON_THE_DESKTOP + CLOSES_BY_ITSELF + NO_PYTHONW)


def test_windows_launcher_jumps_only_to_labels_that_exist():
    lines = WINDOWS_LAUNCHER.read_text().splitlines()
    labels = {line for line in lines if line.startswith(":")}
    jumps = {line.split("goto ")[1] for line in lines if "goto " in line}
    assert jumps and jumps <= labels
    assert labels - jumps == set()


def test_windows_launcher_never_closes_without_waiting():
    lines = WINDOWS_LAUNCHER.read_text().splitlines()
    spoken = ("echo ", "rem ")
    exits = [i for i, line in enumerate(lines) if "exit" in line.split() and not line.startswith(spoken)]
    # Whatever went wrong stays on screen until a key is pressed.
    bad = [i for i in exits if lines[i] == "exit /b 1"]
    assert bad and all(lines[i - 1] == "pause" for i in bad)
    # Two ways out need no wait: the owner has just answered that the cat
    # stays, and nothing is left to read.
    answered = [i for i in exits if lines[i] in (NO_ANSWER, NOT_S)]
    assert [lines[i] for i in answered] == [NO_ANSWER, NOT_S]
    # The two other ways out wait a few seconds, with no key asked for: a
    # cat that came, and a cat that was put away.
    good = sorted(set(exits) - set(bad) - set(answered))
    assert [lines[i - 1 : i + 1] for i in good] == [[FIVE_SECONDS, "exit /b 0"]] * 2
    assert [commands_under(lines, label)[-2:] for label in (":started", ":gone")] == [[FIVE_SECONDS, "exit /b 0"]] * 2
    assert answered[-1] < good[-1]


def test_windows_launcher_asks_whether_a_cat_is_there_right_before_it_starts_one():
    lines = WINDOWS_LAUNCHER.read_text().splitlines()
    check, deleted, still_there, start = (lines.index(line) for line in (PYTHONW_CHECK, LOCK_DELETED, LOCK_STILL_THERE, WINDOWS_START))
    # The delete first, then the look: the other way round a lock left by a
    # cat that died would be taken for a cat.
    assert lines.index(":run") < check < deleted and still_there == deleted + 1
    # Nothing but words lies between asking and starting.
    assert still_there < start and all(line.startswith("rem ") for line in lines[still_there + 1 : start])
    # `del` gives no exit code when it fails, so none is asked for: these two
    # lines are all there is. The lock is touched in two more places only,
    # the same way: where the launcher waits for the cat it started, and
    # where it waits for a cat to go.
    named = [line for line in lines if "cat.lock" in line and not line.startswith("rem ")]
    assert named == [LOCK_DELETED, LOCK_STILL_THERE, LOCK_DELETED, LOCK_HELD, LOCK_DELETED, LOCK_GONE]
    # cmd.exe reads some of these even in a line of words.
    assert not any(MEANT_FOR_CMD & set(line) for line in lines[check + 1 : deleted])


def lines_under(lines, label):
    start = lines.index(label)
    after = [i for i in range(start + 1, len(lines)) if lines[i].startswith(":")]
    return lines[start + 1 : after[0] if after else len(lines)]


def commands_under(lines, label):
    return [line for line in lines_under(lines, label) if line and not line.startswith("rem ")]


def test_windows_launcher_tells_of_a_cat_that_is_already_there_waits_and_starts_none():
    lines = WINDOWS_LAUNCHER.read_text().splitlines()
    already = lines.index(":already")
    under = commands_under(lines, ":already")
    # The owner is asked. S and Enter: the cat is told, and the count for
    # the wait starts. An answer that is not S leaves with code 0: a cat that
    # is there is no error.
    assert under == [
        f"echo {ALREADY_THERE}",
        ANSWER_EMPTIED,
        ASKED,
        NO_ANSWER,
        QUOTES_OUT,
        NOT_S,
        STOP_WRITTEN,
        f"echo {ASKED_TO_GO}",
        COUNT_FROM_0,
    ]
    # Nothing ends or jumps away after the S: the script runs on into the wait.
    assert lines[already + 1 + len(lines_under(lines, ":already"))] == ":waiting"
    # No cat is started here.
    assert not any("start" in line.split() or "deskcat" in line for line in under)
    # Reached by its jump alone: what stands above it ends the script or
    # jumps away, so a good start does not run on into it.
    above = [line for line in lines[:already] if line][-1]
    assert above.startswith(("exit /b ", "goto "))
    assert lines.index(WINDOWS_START) < already


def test_windows_launcher_asks_before_it_tells_the_cat_to_go_and_takes_only_s_for_a_yes():
    lines = WINDOWS_LAUNCHER.read_text().splitlines()
    under = lines_under(lines, ":already")
    emptied, asked, no_answer, quotes_out, not_s, stop = (
        under.index(line) for line in (ANSWER_EMPTIED, ASKED, NO_ANSWER, QUOTES_OUT, NOT_S, STOP_WRITTEN)
    )
    # `set /p` leaves the name as it was when Enter alone is pressed, so it is
    # emptied right before: one left over would be taken for an answer.
    assert asked == emptied + 1
    # "Not set" first: on a name that is not set the line after it gives back
    # its own text. That one takes the quote marks out, which would break the
    # compare that follows.
    assert asked < no_answer and (quotes_out, not_s) == (no_answer + 1, no_answer + 2)
    # Only an S gets as far as the stop file: nothing but words lies between,
    # and nothing else in the file touches it.
    assert not_s < stop and all(line.startswith("rem ") for line in under[not_s + 1 : stop])
    assert [line for line in lines if "cat.stop" in line and not line.startswith("rem ")] == [STOP_WRITTEN]
    # cmd.exe reads some of these even in a line of words.
    words = [line for line in under if line.startswith("rem ")] + [ALREADY_THERE, QUESTION, ASKED_TO_GO]
    assert len(words) > 3 and not MEANT_FOR_CMD & set("".join(words))


def test_windows_launcher_waits_for_the_cat_to_go_and_says_what_happened():
    lines = WINDOWS_LAUNCHER.read_text().splitlines()
    waiting, gone = commands_under(lines, ":waiting"), commands_under(lines, ":gone")
    # The cat looks for the stop file once a second, so the wait comes before
    # the look. The delete first, as before a start: a lock left by a cat
    # that ended without deleting it counts as gone.
    assert waiting[:3] == [ONE_SECOND, LOCK_DELETED, LOCK_GONE]
    # The loop ends: the count starts above the label, one line raises it,
    # and the only jump back is the line that asks for ten.
    assert waiting[3:5] == [ONE_MORE_TRY, NOT_YET_10]
    counted = lines[lines.index(":already") :]
    assert [line for line in counted if "TRIES" in line] == [COUNT_FROM_0, ONE_MORE_TRY, NOT_YET_10]
    assert counted.index(COUNT_FROM_0) < counted.index(":waiting")
    assert [line for line in lines if ":waiting" in line] == [":waiting", NOT_YET_10]
    # Did not go: said, then a key and code 1.
    assert waiting[5:] == [f"echo {WINDOWS_DID_NOT_GO}", "goto :stop"]
    assert commands_under(lines, ":stop") == ["echo.", "pause", "exit /b 1"]
    # Gone, reached by its jump alone: said, a few seconds, code 0. As after
    # a good start nothing is left to do, so no key is asked for.
    assert [line for line in lines if ":gone" in line] == [LOCK_GONE, ":gone"]
    assert gone == [f"echo {PUT_AWAY}", f"echo {CLOSES_BY_ITSELF}", FIVE_SECONDS, "exit /b 0"]
    # No cat is started in either.
    assert not any("start" in line.split() or "deskcat" in line for line in waiting + gone)
    # cmd.exe reads some of these even in a line of words.
    words = [line for label in (":waiting", ":gone") for line in lines_under(lines, label) if line.startswith("rem ")]
    assert len(words) > 3
    assert not MEANT_FOR_CMD & set("".join(words) + WINDOWS_DID_NOT_GO + PUT_AWAY + CLOSES_BY_ITSELF)


def test_windows_launcher_waits_for_the_cat_it_started_and_says_so_when_none_came():
    lines = WINDOWS_LAUNCHER.read_text().splitlines()
    starting, started = commands_under(lines, ":starting"), commands_under(lines, ":started")
    # A loop and not one fixed wait: a quick PC hears of its cat after a
    # second. The wait before the look, and the delete first: still there
    # after it means the cat holds the lock, and one left by a cat that
    # broke never counts.
    assert starting[:3] == [ONE_SECOND, LOCK_DELETED, LOCK_HELD]
    # The loop ends: each of the two counts starts above its label, one line
    # raises it, and the only jump back is the line that asks for ten.
    assert starting[3:5] == [ONE_MORE_TRY, STILL_NOT_10]
    counts = [COUNT_FROM_0, ONE_MORE_TRY, STILL_NOT_10, COUNT_FROM_0, ONE_MORE_TRY, NOT_YET_10]
    assert [line for line in lines if "TRIES" in line] == counts
    assert lines.index(COUNT_FROM_0) < lines.index(":starting")
    assert [line for line in lines if ":starting" in line] == [":starting", STILL_NOT_10]
    # No cat came: the end of its log, said, then a key and code 1.
    assert starting[5:] == ["echo.", LOG_SHOWN, f"echo {WINDOWS_NOT_STARTED}", "goto :stop"]
    assert commands_under(lines, ":stop") == ["echo.", "pause", "exit /b 1"]
    # The good sentences come only after the lock was seen: :started stands
    # right below, where the jump away ends the loop, and is reached by its
    # jump alone. Its four lines are held by the test of the start.
    labels = [line for line in lines if line.startswith(":")]
    assert labels[labels.index(":run") :][:4] == [":run", ":starting", ":started", ":already"]
    assert [line for line in lines if ":started" in line] == [LOCK_HELD, ":started"]
    assert len(started) == 4
    # No second cat is started.
    assert not any("start" in line.split() or "deskcat" in line for line in starting + started)
    # cmd.exe reads some of these even in a line of words.
    start = lines.index(WINDOWS_START)
    words = [line for line in lines[start + 1 : lines.index(":already")] if line.startswith("rem ")]
    assert len(words) > 3 and not MEANT_FOR_CMD & set("".join(words) + WINDOWS_NOT_STARTED)


def log_code(lines):
    (line,) = [line for line in lines if 'python.exe" -c ' in line]
    opened = '".venv\\Scripts\\python.exe" -c "'
    assert line.startswith(opened) and line.endswith('"')
    return line[len(opened) : -1]


def test_windows_launcher_shows_the_end_of_the_log_of_a_cat_that_could_not_start():
    lines = WINDOWS_LAUNCHER.read_text().splitlines()
    # The reason first, then the sentence that says where it is from, as on
    # macOS. No check round the Python line or after it: whatever it does,
    # the sentence and the key follow.
    assert commands_under(lines, ":starting")[-4:] == ["echo.", LOG_SHOWN, f"echo {WINDOWS_NOT_STARTED}", "goto :stop"]
    assert WINDOWS_NOT_STARTED == NOT_STARTED.replace("/", "\\")
    # Exactly one line gives python.exe code to run, and not pythonw.exe,
    # which prints nowhere. A double quote in the code would end it for
    # cmd.exe, which reads a percent sign everywhere.
    assert not set('"%') & set(log_code(lines))


@pytest.mark.parametrize(
    "log, window, shown",
    [
        ("".join(f"line {n}\n" for n in range(40)).encode(), "utf-8", [f"line {n}" for n in range(25, 40)]),
        (b"one\ntwo\nthree\n", "utf-8", ["one", "two", "three"]),
        (None, "utf-8", ["The cat wrote no log."]),
        # Bytes that are not UTF-8, and a letter the window cannot show.
        (b"caf\xe9\n\xff\nlast\n", "utf-8", ["caf\ufffd", "\ufffd", "last"]),
        ("caf\u00e9\n".encode(), "ascii", ["caf?"]),
    ],
)
def test_the_windows_launchers_code_shows_the_last_lines_of_the_log_and_no_error_of_its_own(tmp_path, log, window, shown):
    code = log_code(WINDOWS_LAUNCHER.read_text().splitlines())
    if log is not None:
        (tmp_path / "data").mkdir()
        (tmp_path / "data" / "cat.log").write_bytes(log)
    # PYTHONIOENCODING stands in for a window that knows fewer letters.
    ran = subprocess.run(
        [sys.executable, "-c", code],
        cwd=tmp_path,
        env={**os.environ, "PYTHONIOENCODING": window},
        capture_output=True,
    )
    assert (ran.returncode, ran.stderr) == (0, b"")
    assert ran.stdout.decode(window).splitlines() == shown


def test_windows_launcher_marks_setup_done_only_after_the_install_worked():
    lines = WINDOWS_LAUNCHER.read_text().splitlines()
    to_run = [line for line in lines if line.endswith("goto :run")]
    assert to_run == ['if exist ".venv\\setup_done" goto :run']
    install = lines.index(
        '".venv\\Scripts\\python.exe" -m pip install -r requirements.txt'
    )
    assert lines[install + 1 : install + 4] == [
        'if not "%errorlevel%"=="0" goto :nopip',
        'type nul > ".venv\\setup_done"',
        "",
    ]
    assert sum("setup_done" in line for line in lines) == 2


def test_windows_launcher_checks_the_python_version_before_making_the_venv():
    lines = WINDOWS_LAUNCHER.read_text().splitlines()
    check = lines.index(f'%PY% -c "{VERSION_CHECK}"')
    assert lines[check + 1] == 'if not "%errorlevel%"=="0" goto :oldpython'
    assert check < lines.index("%PY% -m venv .venv")
    told = lines[lines.index(":oldpython") + 1]
    assert told.startswith("echo Python 3.11 or newer is needed")


def test_windows_launcher_sees_a_crash_with_a_negative_exit_code():
    lines = WINDOWS_LAUNCHER.read_text().splitlines()
    checks = [line for line in lines if "errorlevel" in line.lower()]
    one_way = re.compile(r'if (not )?"%errorlevel%"=="0" \S.*')
    assert checks and all(one_way.fullmatch(line) for line in checks)
    # Inside a ( ) block %errorlevel% is read too early and hides a failure.
    assert not any(line.endswith("(") or line.startswith(")") for line in lines)


def test_windows_launcher_says_what_to_do_when_the_venv_cannot_be_made():
    lines = WINDOWS_LAUNCHER.read_text().splitlines()
    venv = lines.index("%PY% -m venv .venv")
    assert lines[venv + 1] == 'if not "%errorlevel%"=="0" goto :novenv'
    told = lines[lines.index(":novenv") + 1]
    assert told == f"echo {NO_VENV}"
    assert "3.11" not in told and "python.org" not in told
    assert not MEANT_FOR_CMD & set(told)
