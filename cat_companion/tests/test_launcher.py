import os
import re
import shutil
import subprocess
import sys

import pytest

from deskcat.__main__ import NOT_BUILT_YET, main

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
FAKE_PYTHON = """#!/bin/bash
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


def test_main_says_plainly_that_there_is_no_window_yet(capsys):
    assert main() == 0
    assert capsys.readouterr().out.strip() == NOT_BUILT_YET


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
    """Run a copy of the launcher in tmp_path with the fake python3 on PATH."""
    shutil.copy(LAUNCHER, tmp_path)
    (tmp_path / "requirements.txt").write_text("")
    fake = tmp_path / "bin" / "python3"
    fake.parent.mkdir()
    fake.write_text(FAKE_PYTHON)
    fake.chmod(0o755)
    path = f"{fake.parent}{os.pathsep}{os.environ['PATH']}"

    def run(**extra):
        return subprocess.run(
            ["bash", str(tmp_path / LAUNCHER.name)],
            cwd=tmp_path,
            env={**os.environ, "PATH": path, **extra},
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
        )

    return run


@needs_bash
def test_launcher_tries_a_failed_install_again(launch, tmp_path):
    marker = tmp_path / ".venv" / "setup_done"
    install = "-m pip install -r requirements.txt"

    def calls():
        return (tmp_path / "calls.log").read_text().splitlines()

    first = launch()
    assert first.returncode == 1 and "Could not install" in first.stdout
    assert not marker.exists() and "-m deskcat" not in calls()

    second = launch()
    assert second.returncode == 0 and marker.exists()
    assert calls().count(install) == 2
    assert calls()[-2:] == [install, "-m deskcat"]

    assert launch().returncode == 0
    assert calls().count(install) == 2
    assert calls()[-2:] == ["-m deskcat", "-m deskcat"]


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


# The .bat cannot be run on a Mac, so these check its text.


def test_windows_launcher_uses_windows_line_endings():
    data = WINDOWS_LAUNCHER.read_bytes()
    assert data.count(b"\n") == data.count(b"\r\n") > 0


def test_windows_launcher_works_from_its_own_folder_and_stays_inside_it():
    lines = WINDOWS_LAUNCHER.read_text().splitlines()
    assert 'cd /d "%~dp0"' in lines
    assert 'set "TMP=%CD%\\.venv\\tmp"' in lines
    assert 'set "TEMP=%CD%\\.venv\\tmp"' in lines
    assert '".venv\\Scripts\\python.exe" -m deskcat' in lines


def test_windows_launcher_jumps_only_to_labels_that_exist():
    lines = WINDOWS_LAUNCHER.read_text().splitlines()
    labels = {line for line in lines if line.startswith(":")}
    jumps = {line.split("goto ")[1] for line in lines if "goto " in line}
    assert jumps and jumps <= labels
    assert labels - jumps == set()


def test_windows_launcher_never_closes_without_waiting():
    lines = WINDOWS_LAUNCHER.read_text().splitlines()
    exits = [i for i, line in enumerate(lines) if line.startswith("exit /b")]
    assert len(exits) == 2
    assert all(lines[i - 1] == "pause" for i in exits)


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
    run = lines.index('".venv\\Scripts\\python.exe" -m deskcat')
    assert lines[run + 1] == 'if not "%errorlevel%"=="0" goto :failed'
    # Inside a ( ) block %errorlevel% is read too early and hides a failure.
    assert not any(line.endswith("(") or line.startswith(")") for line in lines)


def test_windows_launcher_says_what_to_do_when_the_venv_cannot_be_made():
    lines = WINDOWS_LAUNCHER.read_text().splitlines()
    venv = lines.index("%PY% -m venv .venv")
    assert lines[venv + 1] == 'if not "%errorlevel%"=="0" goto :novenv'
    told = lines[lines.index(":novenv") + 1]
    assert told == f"echo {NO_VENV}"
    assert "3.11" not in told and "python.org" not in told
    # These characters mean something to cmd.exe even inside an echo line.
    assert not set("&|<>()%") & set(told)
