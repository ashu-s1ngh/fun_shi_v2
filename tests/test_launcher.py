import os
import subprocess

from deskcat.__main__ import NOT_BUILT_YET, main

from .conftest import REPO_ROOT

LAUNCHER = REPO_ROOT / "run_cat.command"
WINDOWS_LAUNCHER = REPO_ROOT / "run_cat.bat"


def test_main_says_plainly_that_there_is_no_window_yet(capsys):
    assert main() == 0
    assert capsys.readouterr().out.strip() == NOT_BUILT_YET


def test_launcher_can_be_double_clicked():
    assert os.access(LAUNCHER, os.X_OK)
    assert LAUNCHER.read_text().startswith("#!/bin/bash\n")
    assert subprocess.run(["bash", "-n", str(LAUNCHER)]).returncode == 0


def test_launcher_works_from_its_own_folder_and_stays_inside_it():
    text = LAUNCHER.read_text()
    assert 'cd "$(dirname "$0")"' in text
    assert 'TMPDIR="$PWD/.venv/tmp"' in text
    assert ".venv/bin/python -m deskcat" in text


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
