import ast
import contextlib
import importlib
import sys
import types

import pytest

import deskcat.windows
from deskcat.menu import ENTRIES, Entry

from .conftest import PROJECT_ROOT
from .test_windows_window import missing_from_real_tkinter

SOURCE = PROJECT_ROOT / "deskcat" / "windows" / "menu.py"
MODULE = "deskcat.windows.menu"


def fake_tkinter():
    """No menu on any screen: only what a Tk menu would hold. Stricter than
    Tk: it knows the one way of emptying and the three options used here."""
    fake = types.ModuleType("tkinter")

    class Menu:
        def __init__(self, parent, **options):
            self.parent, self.options, self.items = parent, options, []

        def delete(self, first, last):
            assert (first, last) == (0, "end")
            self.items.clear()

        def add_command(self, *, label, state, command):
            self.items.append((label, state, command))

    fake.Menu = Menu
    return fake


@contextlib.contextmanager
def loaded_menu():
    """deskcat.windows.menu bound to the fake tkinter; both are gone afterwards."""
    before = {name: sys.modules.pop(name, None) for name in ("tkinter", MODULE)}
    sys.modules["tkinter"] = fake_tkinter()
    try:
        yield importlib.import_module(MODULE)
    finally:
        vars(deskcat.windows).pop("menu", None)
        for name, module in before.items():
            sys.modules.pop(name, None)
            if module is not None:
                sys.modules[name] = module


@pytest.fixture
def win():
    with loaded_menu() as module:
        yield module


class Driver:
    """Hands out `entries` and writes down what was chosen."""

    def __init__(self, entries=ENTRIES):
        self.entries, self.chosen = entries, []

    def choose(self, key):
        self.chosen.append(key)


def held(cat_menu):
    """(title, state) of each item in the menu, top first."""
    return [(label, state) for label, state, _ in cat_menu.menu.items]


AS_MADE = [("Feed", "disabled"), ("Play", "disabled"), ("Sleep", "normal"), ("Name...", "normal"), ("Quit", "normal")]


def test_no_other_test_sees_the_fake_or_a_menu_bound_to_it():
    before = sys.modules.get("tkinter")
    with loaded_menu() as module:
        assert sys.modules["tkinter"] is module.tkinter is not before
    assert sys.modules.get("tkinter") is before and MODULE not in sys.modules
    assert not hasattr(deskcat.windows, "menu")


def test_the_menu_hangs_on_the_root_and_holds_the_entries_in_order_with_feed_and_play_greyed_out(win):
    root = object()
    cat_menu = win.CatMenu(Driver(), root)
    assert cat_menu.menu.parent is root and cat_menu.menu.options == {"tearoff": 0}
    assert held(cat_menu) == AS_MADE


def test_filled_again_the_menu_holds_each_entry_once_and_follows_a_changed_list(win):
    driver = Driver()
    cat_menu = win.CatMenu(driver, None)
    cat_menu.fill()
    assert held(cat_menu) == AS_MADE
    driver.entries = (Entry("wake", "Wake up"), Entry("quit", "Quit", enabled=False))
    cat_menu.fill()
    assert held(cat_menu) == [("Wake up", "normal"), ("Quit", "disabled")]


def test_each_item_sends_the_key_of_its_own_entry_to_the_driver(win):
    driver = Driver()
    cat_menu = win.CatMenu(driver, None)
    for _, _, command in cat_menu.menu.items:
        command()  # as Tk calls it: with nothing
    assert driver.chosen == ["feed", "play", "sleep", "settings", "quit"]


def test_entries_that_cannot_be_read_leave_the_menu_as_it_was_and_the_error_comes_out(win):
    def half_read():
        yield Entry("wake", "Wake up")
        raise RuntimeError("the cat cannot say what it is doing")

    driver = Driver()
    cat_menu = win.CatMenu(driver, None)
    for broken in (half_read(), [Entry("wake", "Wake up"), "not an entry"]):
        driver.entries = broken
        with pytest.raises((RuntimeError, AttributeError)):
            cat_menu.fill()
        assert held(cat_menu) == AS_MADE


def calls_in_source():
    """{what a method is called on: the methods called on it} in menu.py."""
    calls = {}
    for node in ast.walk(ast.parse(SOURCE.read_text())):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            calls.setdefault(ast.unparse(node.func.value), set()).add(node.func.attr)
    return calls


# The fake has only the names typed in this file: one misspelt in menu.py
# would be missed or, worse, typed wrong here too. This asks the real tkinter,
# as tests/test_windows_window.py does (from its source where it cannot load).
def test_every_tkinter_class_and_method_used_exists_in_the_real_tkinter():
    calls = calls_in_source()
    # Everything called in the file, so that a new call cannot go unasked.
    # The first two are tkinter's; the others are plain Python.
    tk = {"tkinter": {"Menu"}, "self.menu": {"add_command", "delete"}}
    assert calls == {**tk, "self": {"fill"}, "functools": {"partial"}}
    classes, methods = sorted(tk["tkinter"]), sorted(tk["self.menu"])
    assert missing_from_real_tkinter(classes, methods) == ""
    assert missing_from_real_tkinter([*classes, "Meun"], [*methods, "add_comand"]) == "Meun,add_comand"
