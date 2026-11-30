import os
import runpy
import sys
from pathlib import Path

import pytest

import deskcat.__main__ as cat_main
from deskcat.windows import startup

from .conftest import PROJECT_ROOT

SCRIPT = PROJECT_ROOT / "start_cat.pyw"
HERE = str(PROJECT_ROOT)


def the_cats_modules():
    return {name: module for name, module in sys.modules.items() if name.split(".")[0] in ("deskcat", "__main__", "start_cat")}


def the_environment():
    # Without pytest's own note of which test is running, which it changes itself.
    return {name: value for name, value in os.environ.items() if name != "PYTEST_CURRENT_TEST"}


@pytest.fixture(autouse=True)
def everything_as_before():
    """Every other test must see the path, the cat's modules, its main and
    the environment as they were. Set up before monkeypatch, so it looks
    after that has undone its work."""
    path, entries, modules, main = sys.path, list(sys.path), the_cats_modules(), cat_main.main
    environment = the_environment()
    yield
    assert sys.path is path and sys.path == entries
    assert the_cats_modules() == modules
    assert cat_main.main is main
    assert the_environment() == environment


class Main:
    """In place of the cat's main: no cat is started and no window opened."""

    def __init__(self, code=0):
        self.code = code
        self.calls = []

    def __call__(self, *args, **kwargs):
        self.calls.append((args, kwargs))
        return self.code


@pytest.fixture
def main(monkeypatch):
    main = Main()
    monkeypatch.setattr(cat_main, "main", main)
    # A copy, so the real path is as before after the test.
    monkeypatch.setattr(sys, "path", list(sys.path))
    return main


def others():
    return [entry for entry in sys.path if entry != HERE]


@pytest.mark.parametrize("code", [0, 1])
def test_run_as_the_main_program_it_calls_main_once_and_ends_with_its_code(main, code):
    main.code = code
    with pytest.raises(SystemExit) as stopped:
        runpy.run_path(str(SCRIPT), run_name="__main__")
    assert stopped.value.code == code
    assert main.calls == [((), {})]


def test_a_folder_that_was_not_on_the_path_at_all_is_put_first(main):
    rest = others()
    sys.path[:] = rest
    with pytest.raises(SystemExit):
        runpy.run_path(str(SCRIPT), run_name="__main__")
    assert sys.path == [HERE, *rest]


def test_a_folder_that_is_first_already_is_not_put_there_a_second_time(main):
    rest = others()
    sys.path[:] = [HERE, *rest]
    with pytest.raises(SystemExit):
        runpy.run_path(str(SCRIPT), run_name="__main__")
    assert sys.path == [HERE, *rest]


def test_a_folder_that_is_further_back_on_the_path_is_put_first_too(main):
    rest = others()
    sys.path[:] = [*rest, HERE]
    with pytest.raises(SystemExit):
        runpy.run_path(str(SCRIPT), run_name="__main__")
    assert sys.path == [HERE, *rest, HERE]  # the one further back is left where it was


def test_the_path_is_set_before_main_is_called(main, monkeypatch):
    sys.path[:] = others()
    seen = []
    monkeypatch.setattr(cat_main, "main", lambda: seen.append(sys.path[0]))
    with pytest.raises(SystemExit) as stopped:
        runpy.run_path(str(SCRIPT), run_name="__main__")
    assert seen == [HERE]
    assert stopped.value.code is None  # a main that gives no code is a good end


def test_under_another_name_it_starts_nothing_but_the_path_is_still_set(main):
    rest = others()
    sys.path[:] = rest
    runpy.run_path(str(SCRIPT), run_name="start_cat")  # no SystemExit
    assert main.calls == []
    assert sys.path == [HERE, *rest]


def test_it_sets_no_temp_folder_moves_nowhere_and_prints_nothing(main, monkeypatch, tmp_path, capsys):
    monkeypatch.chdir(tmp_path)
    environment = dict(os.environ)
    with pytest.raises(SystemExit):
        runpy.run_path(str(SCRIPT), run_name="__main__")
    assert dict(os.environ) == environment
    assert Path.cwd() == tmp_path.resolve() and list(tmp_path.iterdir()) == []
    assert sys.path[0] == HERE  # its own folder, not the one it was started in
    assert capsys.readouterr() == ("", "")


def test_a_copy_in_another_folder_finds_the_cat_next_to_itself(monkeypatch, tmp_path):
    """The whole point of the file: started from anywhere, with a path that
    does not lead to the cat, it finds the deskcat beside it. A copy with a
    stand-in deskcat is run, so it is not the real cat that is found."""
    folder = tmp_path / "cat"
    (folder / "deskcat").mkdir(parents=True)
    (folder / "deskcat" / "__init__.py").write_text("")
    (folder / "deskcat" / "__main__.py").write_text("def main():\n    return 7\n")
    copy = folder / SCRIPT.name
    copy.write_bytes(SCRIPT.read_bytes())
    (tmp_path / "elsewhere").mkdir()
    monkeypatch.chdir(tmp_path / "elsewhere")
    for name in [name for name in sys.modules if name.split(".")[0] == "deskcat"]:
        monkeypatch.delitem(sys.modules, name)  # put back afterwards, over the stand-in
    # No way left to the real cat: a script that looked anywhere but beside itself finds none.
    monkeypatch.setattr(sys, "path", [entry for entry in sys.path if not (Path(entry or ".") / "deskcat").exists()])
    monkeypatch.setattr(sys, "dont_write_bytecode", True)
    try:
        with pytest.raises(SystemExit) as stopped:
            runpy.run_path(str(copy), run_name="__main__")
        assert stopped.value.code == 7
        assert sys.path[0] == str(folder.resolve())
        assert Path(sys.modules["deskcat"].__file__).parent == folder.resolve() / "deskcat"
    finally:
        sys.path_importer_cache.pop(str(folder.resolve()), None)


def test_the_file_is_the_one_the_login_command_names():
    assert SCRIPT.is_file()
    assert startup._own_folder() / startup.LOGIN_SCRIPT == SCRIPT
    assert (SCRIPT.parent / "run_cat.bat").is_file()  # next to the launcher
    assert startup.login_command(r"C:\cat").endswith(f'"C:\\cat\\{SCRIPT.name}"')


def test_the_file_is_plain_ascii():
    assert SCRIPT.read_bytes().isascii()


def test_the_real_main_and_the_real_cat_are_back():
    assert cat_main.main.__module__ == "deskcat.__main__" and cat_main.main.__name__ == "main"
    assert sys.modules["deskcat.__main__"] is cat_main
    assert Path(sys.modules["deskcat"].__file__).parent == PROJECT_ROOT / "deskcat"
    assert "start_cat" not in sys.modules
