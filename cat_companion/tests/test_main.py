import contextlib
import io
import sys
import traceback
import types
from datetime import datetime

import pytest

import deskcat.windows
from deskcat import store
from deskcat.__main__ import NO_TKINTER, NO_WINDOW_HERE, main

NOON = datetime(2026, 11, 28, 12, 0, 0)
STARTED = "--- started 2026-11-28 12:00:00 ---\n"
NO_WINDOW = NO_WINDOW_HERE + "\n"


def at_noon():
    return NOON


@pytest.fixture
def log(monkeypatch, tmp_path):
    """The place of the log: next to a save file whose folder is not there
    yet, on a system the cat has no window for (it prints one message)."""
    monkeypatch.setattr(store, "DEFAULT_PATH", tmp_path / "data" / "state.json")
    monkeypatch.setattr(sys, "platform", "linux")
    return tmp_path / "data" / "cat.log"


@contextlib.contextmanager
def no_console():
    """A Python with no console (pythonw). Inside the test and not in a
    fixture: pytest puts its own two streams back as the test's body starts.
    Afterwards those are put back and whatever the cat opened is closed."""
    before = sys.stdout, sys.stderr
    sys.stdout = sys.stderr = None
    try:
        yield
    finally:
        opened = {sys.stdout, sys.stderr} - {None}
        sys.stdout, sys.stderr = before
        for stream in opened:
            stream.close()


def test_with_no_console_what_is_printed_and_a_traceback_land_in_the_log(log):
    with no_console():
        assert main(clock=at_noon) == 0
        # Read with nothing closed or flushed: a line is in the file once it is said.
        assert log.read_text(encoding="utf-8") == STARTED + NO_WINDOW
        try:
            raise ValueError("caf\u00e9 \udcff")  # the last letter cannot be written as it is
        except ValueError:
            traceback.print_exc()
        lines = log.read_text(encoding="utf-8").splitlines()
    assert lines[3] == "Traceback (most recent call last):"
    assert lines[-1] == "ValueError: caf\u00e9 \\udcff"


def test_a_second_start_adds_to_the_log_and_does_not_wipe_it(log):
    with no_console():
        assert main(clock=at_noon) == 0
    with no_console():
        assert main(clock=lambda: NOON.replace(hour=13)) == 0
    assert log.read_text(encoding="utf-8") == STARTED + NO_WINDOW + "--- started 2026-11-28 13:00:00 ---\n" + NO_WINDOW


def test_the_log_is_there_before_the_window_layer_starts(log, monkeypatch):
    def run():
        # Not print: with no stream to print to, it quietly uses the other one.
        sys.stderr.write("from the window layer\n")
        return 7

    monkeypatch.setitem(sys.modules, "deskcat.macos.app", types.SimpleNamespace(run=run))
    monkeypatch.setattr(sys, "platform", "darwin")
    with no_console():
        assert main(clock=at_noon) == 7
    assert log.read_text(encoding="utf-8") == STARTED + "from the window layer\n"


def test_with_a_console_no_log_and_no_folder_is_made(log, monkeypatch):
    console = io.StringIO()
    monkeypatch.setattr(sys, "stdout", console)
    monkeypatch.setattr(sys, "stderr", console)
    assert main(clock=at_noon) == 0
    assert sys.stdout is console and sys.stderr is console
    assert console.getvalue() == NO_WINDOW
    assert not log.parent.exists()


def test_a_log_that_cannot_be_opened_does_not_stop_the_cat(log):
    # A plain file stands where the folder should be: the folder cannot be made.
    log.parent.write_text("not a folder")
    with no_console():
        assert main(clock=at_noon) == 0
        assert sys.stdout is None and sys.stderr is None
    # A folder stands where the log should be: the log cannot be opened.
    log.parent.unlink()
    log.mkdir(parents=True)
    with no_console():
        assert main(clock=at_noon) == 0
        assert sys.stdout is None and sys.stderr is None


class Failing:
    """Stands first where Python looks for a module: loading the Windows layer
    ends in `error`, as it does when one of the layer's own imports fails."""

    def __init__(self, error):
        self.error = error

    def find_spec(self, name, path=None, target=None):
        if name == "deskcat.windows.app":
            raise self.error


@pytest.fixture
def layer_fails(monkeypatch):
    """Windows with its layer not loaded yet; call it with the error that
    loading the layer is to end in."""
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.delitem(sys.modules, "deskcat.windows.app", raising=False)
    monkeypatch.delattr(deskcat.windows, "app", raising=False)
    return lambda error: monkeypatch.setattr(sys, "meta_path", [Failing(error), *sys.meta_path])


@pytest.mark.parametrize("name", ["tkinter", "_tkinter"])
def test_a_python_without_tkinter_gets_one_plain_sentence_and_code_1(layer_fails, capsys, name):
    layer_fails(ModuleNotFoundError(f"No module named '{name}'", name=name))
    assert main() == 1
    assert capsys.readouterr() == ("", NO_TKINTER + "\n")
    assert "\n" not in NO_TKINTER and "has no tkinter" in NO_TKINTER and '"tcl/tk" option' in NO_TKINTER


@pytest.mark.parametrize("name", ["ctypes", "deskcat.windows.window", "tkinter.font", None])
def test_any_other_import_that_fails_comes_out_as_it_is(layer_fails, capsys, name):
    error = ImportError("something else is missing", name=name)
    layer_fails(error)
    with pytest.raises(ImportError) as raised:
        main()
    assert raised.value is error
    assert capsys.readouterr() == ("", "")


def test_an_import_that_fails_while_the_cat_runs_is_not_taken_for_a_missing_tkinter(monkeypatch, capsys):
    error = ModuleNotFoundError("No module named 'tkinter'", name="tkinter")

    def run():
        raise error

    monkeypatch.setitem(sys.modules, "deskcat.windows.app", types.SimpleNamespace(run=run))
    monkeypatch.setattr(sys, "platform", "win32")
    with pytest.raises(ImportError) as raised:
        main()
    assert raised.value is error
    assert capsys.readouterr() == ("", "")


def test_with_no_console_the_sentence_about_tkinter_lands_in_the_log(log, layer_fails):
    layer_fails(ModuleNotFoundError("No module named '_tkinter'", name="_tkinter"))
    with no_console():
        assert main(clock=at_noon) == 1
    assert log.read_text(encoding="utf-8") == STARTED + NO_TKINTER + "\n"
