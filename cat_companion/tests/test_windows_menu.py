import ast
import contextlib
import importlib
import subprocess
import sys
import types
import weakref

import pytest

import deskcat.windows
from deskcat.menu import ENTRIES, Entry
from deskcat.store import NAME_LIMIT

from .conftest import PROJECT_ROOT
from .test_windows_window import missing_from_real_tkinter

SOURCE = PROJECT_ROOT / "deskcat" / "windows" / "menu.py"
MODULE = "deskcat.windows.menu"


def add_menu_fakes(fake):
    """Adds what the menu and the name window need to a fake tkinter, and
    gives it back.

    No menu on any screen: only what a Tk menu would hold. Stricter than
    Tk: it knows the one way of emptying, the three options used here and
    the one way of opening. `shown` is each opening, with what the menu held
    then, and each letting go of the mouse; `broken` is an error to open with.

    A switch is a checkbutton item: it wants the three options and its
    variable, a BooleanVar, with True for on and False for off. `ticks` goes
    in step with `items`: None for a plain item, and for a switch its
    variable, held weakly, as Tk holds only the variable's name: one that
    nobody else keeps is gone, and the tick with it.

    And no name window: `simpledialog.answers` is what each one in turn will
    give back (None is Cancel), `simpledialog.log` what each one was opened
    with. An answer that is a function is run while that window is open, and
    what it gives back is the answer; one that raises is a window that fails.
    It takes the two options used here, and both must be given."""

    class BooleanVar:
        def __init__(self, *, master, value):
            assert isinstance(value, bool)
            self.master, self.value = master, value

        def get(self):
            return self.value

        def set(self, value):
            self.value = bool(value)

    class Menu:
        def __init__(self, parent, **options):
            self.parent, self.options, self.items = parent, options, []
            self.shown, self.broken = [], None
            self.ticks = []

        def delete(self, first, last):
            assert (first, last) == (0, "end")
            self.items.clear()
            self.ticks.clear()

        def add_command(self, *, label, state, command):
            self.items.append((label, state, command))
            self.ticks.append(None)

        def add_checkbutton(self, *, label, state, command, variable, onvalue, offvalue):
            assert isinstance(variable, BooleanVar) and onvalue is True and offvalue is False
            self.items.append((label, state, command))
            self.ticks.append(weakref.ref(variable))

        def tk_popup(self, x, y):
            self.shown.append((x, y, [(label, state) for label, state, _ in self.items]))
            if self.broken is not None:
                raise self.broken

        def grab_release(self):
            self.shown.append("let go")

    def askstring(title, prompt, *, initialvalue, parent):
        assert isinstance(initialvalue, str)  # Tk would show "None" for None
        fake.simpledialog.log.append((title, prompt, initialvalue, parent))
        answer = fake.simpledialog.answers.pop(0)
        if callable(answer):
            answer = answer()
        assert answer is None or isinstance(answer, str)  # all a real one gives
        return answer

    fake.Menu = Menu
    fake.BooleanVar = BooleanVar
    fake.simpledialog = types.SimpleNamespace(askstring=askstring, answers=[], log=[])
    return fake


def fake_tkinter():
    """A fake tkinter with the menu and the name window and nothing else."""
    return add_menu_fakes(types.ModuleType("tkinter"))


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
    # Nor a "name window is open" mark that another test left up.
    module._asking = True
    with loaded_menu() as fresh:
        assert fresh is not module and fresh._asking is False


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


def half_read():
    """Entries that fail after the first one."""
    yield Entry("wake", "Wake up")
    raise RuntimeError("the cat cannot say what it is doing")


def test_entries_that_cannot_be_read_leave_the_menu_as_it_was_and_the_error_comes_out(win):
    driver = Driver()
    cat_menu = win.CatMenu(driver, None)
    for broken in (half_read(), [Entry("wake", "Wake up"), "not an entry"]):
        driver.entries = broken
        with pytest.raises((RuntimeError, AttributeError)):
            cat_menu.fill()
        assert held(cat_menu) == AS_MADE


def test_the_menu_opens_where_it_is_told_with_the_entries_read_again_and_then_lets_the_mouse_go(win):
    driver = Driver()
    cat_menu = win.CatMenu(driver, None)
    driver.entries = (Entry("wake", "Wake up"), Entry("quit", "Quit", enabled=False))
    assert cat_menu.popup(300, 40) is None
    assert cat_menu.menu.shown == [(300, 40, [("Wake up", "normal"), ("Quit", "disabled")]), "let go"]
    driver.entries = ENTRIES
    cat_menu.popup(5, 900)
    assert cat_menu.menu.shown[2:] == [(5, 900, AS_MADE), "let go"]


def test_a_menu_that_cannot_open_lets_the_mouse_go_and_the_error_comes_out(win):
    cat_menu = win.CatMenu(Driver(), None)
    cat_menu.menu.broken = RuntimeError("Tk cannot show a menu")
    with pytest.raises(RuntimeError, match="Tk cannot show a menu"):
        cat_menu.popup(300, 40)
    assert cat_menu.menu.shown == [(300, 40, AS_MADE), "let go"]


def test_entries_that_cannot_be_read_are_shown_as_an_error_and_the_menu_opens_as_it_was(win, capsys):
    driver = Driver()
    cat_menu = win.CatMenu(driver, None)
    driver.entries = half_read()
    assert cat_menu.popup(300, 40) is None
    assert cat_menu.menu.shown == [(300, 40, AS_MADE), "let go"]
    shown = capsys.readouterr().err
    assert shown.startswith("Traceback") and "RuntimeError: the cat cannot say what it is doing" in shown


def test_an_error_that_cannot_even_be_shown_still_opens_the_menu_as_it_was(win, monkeypatch):
    class NoLog:
        def write(self, text):
            raise OSError("the log cannot be written")

    driver = Driver()
    cat_menu = win.CatMenu(driver, None)
    driver.entries = half_read()
    monkeypatch.setattr(sys, "stderr", NoLog())
    assert cat_menu.popup(300, 40) is None
    assert cat_menu.menu.shown == [(300, 40, AS_MADE), "let go"]


def switch(checked, enabled=True):
    return Entry("login", "Start at login", enabled=enabled, checked=checked)


def with_switch(checked, enabled=True):
    return (Entry("sleep", "Sleep"), switch(checked, enabled), Entry("quit", "Quit"))


def ticks(cat_menu):
    """What each item in the menu shows, top first: None for no tick at all,
    True and False for a switch that is on or off. A switch whose variable
    is gone has lost its tick, and that is an error here."""
    return [None if tick is None else tick().get() for tick in cat_menu.menu.ticks]


def variables(cat_menu):
    """The variables the Tk menu shows its ticks from, top first."""
    return [tick() for tick in cat_menu.menu.ticks if tick is not None]


def same(these, those):
    """The very same objects, in the same order."""
    return len(these) == len(those) and all(this is that for this, that in zip(these, those))


@pytest.mark.parametrize("checked", [True, False])
def test_a_switch_is_a_checkbutton_item_whose_variable_holds_on_or_off(win, checked):
    cat_menu = win.CatMenu(Driver(with_switch(checked)), object())
    assert ticks(cat_menu) == [None, checked, None]  # False is a switch too, not a plain item
    assert held(cat_menu) == [("Sleep", "normal"), ("Start at login", "normal"), ("Quit", "normal")]


def test_a_plain_entry_is_a_command_item_with_no_variable(win):
    cat_menu = win.CatMenu(Driver(), object())
    assert held(cat_menu) == AS_MADE
    assert ticks(cat_menu) == [None] * 5 and cat_menu.ticks == []


@pytest.mark.parametrize("checked", [True, False])
def test_a_greyed_out_switch_is_disabled_and_still_holds_its_tick(win, checked):
    cat_menu = win.CatMenu(Driver(with_switch(checked, enabled=False)), object())
    assert held(cat_menu)[1] == ("Start at login", "disabled")
    assert ticks(cat_menu) == [None, checked, None]


def test_the_items_stand_in_the_order_of_the_entries_switches_included(win):
    entries = (Entry("a", "First", checked=False), Entry("b", "Second"), Entry("c", "Third", checked=True))
    cat_menu = win.CatMenu(Driver(entries), object())
    assert held(cat_menu) == [("First", "normal"), ("Second", "normal"), ("Third", "normal")]
    assert ticks(cat_menu) == [False, None, True]


def test_a_switch_sends_its_own_key_to_the_driver_as_every_item_does(win):
    driver = Driver(with_switch(True))
    cat_menu = win.CatMenu(driver, object())
    for _, _, command in cat_menu.menu.items:
        command()  # as Tk calls it: with nothing
    assert driver.chosen == ["sleep", "login", "quit"]


def test_the_variables_hang_on_the_root_and_are_still_held_by_the_menu_after_the_fill(win):
    root = object()
    cat_menu = win.CatMenu(Driver(with_switch(True)), root)
    assert len(cat_menu.ticks) == 1 and same(cat_menu.ticks, variables(cat_menu))
    assert cat_menu.ticks[0].master is root
    assert isinstance(cat_menu.ticks[0], win.tkinter.BooleanVar)


def test_filled_again_the_tick_follows_the_entries_and_only_the_new_variables_are_held(win):
    driver = Driver(with_switch(True))
    cat_menu = win.CatMenu(driver, object())
    (old,) = cat_menu.ticks
    driver.entries = with_switch(False)
    cat_menu.fill()
    assert ticks(cat_menu) == [None, False, None]
    assert len(cat_menu.ticks) == 1 and same(cat_menu.ticks, variables(cat_menu)) and cat_menu.ticks[0] is not old
    driver.entries = (switch(True), switch(False), Entry("quit", "Quit"))
    cat_menu.fill()
    assert ticks(cat_menu) == [True, False, None]
    assert len(cat_menu.ticks) == 2 and same(cat_menu.ticks, variables(cat_menu))
    driver.entries = ENTRIES
    cat_menu.fill()
    assert ticks(cat_menu) == [None] * 5 and cat_menu.ticks == []


def test_the_tick_shown_is_what_the_entries_say_whatever_tk_turned_over_at_the_click(win):
    cat_menu = win.CatMenu(Driver(with_switch(True)), object())
    cat_menu.ticks[0].set(False)  # Tk does this by itself at the click, before the command runs
    cat_menu.popup(300, 40)
    assert ticks(cat_menu) == [None, True, None]


def switch_then_error():
    """Entries that fail after a switch."""
    yield switch(False)
    raise RuntimeError("the cat cannot say what it is doing")


def test_entries_that_cannot_be_read_leave_the_menu_and_its_variables_as_they_were(win):
    driver = Driver(with_switch(True))
    cat_menu = win.CatMenu(driver, object())
    before = list(cat_menu.ticks)
    for broken in (switch_then_error(), [switch(False), "not an entry"]):
        driver.entries = broken
        with pytest.raises((RuntimeError, AttributeError)):
            cat_menu.fill()
        assert held(cat_menu) == [("Sleep", "normal"), ("Start at login", "normal"), ("Quit", "normal")]
        assert ticks(cat_menu) == [None, True, None]
        assert same(cat_menu.ticks, before) and same(variables(cat_menu), before)


def test_a_variable_that_cannot_be_made_leaves_the_menu_and_its_variables_as_they_were(win, monkeypatch):
    driver = Driver(with_switch(True))
    cat_menu = win.CatMenu(driver, object())
    before = list(cat_menu.ticks)

    class SecondOneFails(win.tkinter.BooleanVar):
        made = 0

        def __init__(self, **options):
            SecondOneFails.made += 1
            if SecondOneFails.made == 2:
                raise RuntimeError("Tk cannot make a variable")
            super().__init__(**options)

    monkeypatch.setattr(win.tkinter, "BooleanVar", SecondOneFails)
    driver.entries = (switch(False), switch(False), Entry("quit", "Quit"))
    with pytest.raises(RuntimeError, match="Tk cannot make a variable"):
        cat_menu.fill()
    assert held(cat_menu) == [("Sleep", "normal"), ("Start at login", "normal"), ("Quit", "normal")]
    assert ticks(cat_menu) == [None, True, None]
    assert same(cat_menu.ticks, before) and same(variables(cat_menu), before)


def test_the_fake_switch_takes_only_the_six_options_used_and_wants_them_all(win):
    menu, good = win.tkinter.Menu(None), {"label": "Start at login", "state": "normal", "command": print}
    tick = win.tkinter.BooleanVar(master=None, value=True)
    full = {**good, "variable": tick, "onvalue": True, "offvalue": False}
    for name in full:
        with pytest.raises(TypeError):
            menu.add_checkbutton(**{key: value for key, value in full.items() if key != name})
    with pytest.raises(TypeError):
        menu.add_checkbutton(**full, accelerator="L")
    for wrong in ({"variable": True}, {"onvalue": 1}, {"offvalue": 0}):
        with pytest.raises(AssertionError):
            menu.add_checkbutton(**{**full, **wrong})
    assert menu.items == [] and menu.ticks == []
    for options in ({"master": None}, {"value": True}, {"master": None, "value": True, "name": "tick"}):
        with pytest.raises(TypeError):
            win.tkinter.BooleanVar(**options)
    with pytest.raises(AssertionError):
        win.tkinter.BooleanVar(master=None, value=None)
    with pytest.raises(TypeError):
        win.tkinter.BooleanVar(None, True)  # by name only


class Root:
    """Stands for the Tk root: all it can do is ring the bell, written into
    the name windows' log."""

    def __init__(self, win):
        self.log = win.simpledialog.log

    def bell(self):
        self.log.append("bell")


def window(root, text):
    """What the log holds for one name window over `root` with `text` in its field."""
    return ("Name", f"What is the cat called? (1 to {NAME_LIMIT} characters)", text, root)


def test_the_name_window_is_over_the_root_holds_the_name_and_gives_back_what_was_typed(win):
    root = Root(win)
    win.simpledialog.answers[:] = ["  Momo "]
    assert win.ask_name(root, "Mochi") == "  Momo "  # as typed: the one rule for a name is the store's
    assert root.log == [window(root, "Mochi")] and NAME_LIMIT == 40


def test_the_name_window_gives_none_at_cancel_and_starts_empty_for_a_cat_with_no_name(win):
    root = Root(win)
    win.simpledialog.answers[:] = [None, None]
    assert win.ask_name(root, "Mochi") is None
    assert win.ask_name(root, None) is None
    assert root.log == [window(root, "Mochi"), window(root, "")]


def test_a_refused_name_gets_a_bell_and_the_window_again_with_what_was_typed_still_in_it(win):
    root, too_long = Root(win), "m" * (NAME_LIMIT + 1)
    win.simpledialog.answers[:] = [too_long, "  ", too_long[:-1]]
    assert win.ask_name(root, "Mochi") == too_long[:-1]
    assert root.log == [window(root, "Mochi"), "bell", window(root, too_long), "bell", window(root, "  ")]


def test_cancel_after_a_refused_name_gives_none(win):
    root = Root(win)
    win.simpledialog.answers[:] = ["", None]
    assert win.ask_name(root, "Mochi") is None
    assert root.log == [window(root, "Mochi"), "bell", window(root, "")]


def test_the_mark_is_up_while_a_name_window_is_open_and_down_after_ok_cancel_and_a_refused_name(win):
    root, seen = Root(win), []

    def open_now(answer):
        def while_it_is_open():
            seen.append(win._asking)
            return answer

        return while_it_is_open

    assert win._asking is False
    for answers, back in ((["Momo"], "Momo"), ([None], None), (["", "Tama"], "Tama"), (["", None], None)):
        win.simpledialog.answers[:] = [open_now(answer) for answer in answers]
        assert win.ask_name(root, "Mochi") == back
        assert win._asking is False
    assert seen == [True] * 6


def test_a_second_name_window_is_not_opened_on_top_of_the_first_nor_of_the_one_after_a_refused_name(win):
    root, asked_again = Root(win), []

    def asks_again(answer):
        def while_it_is_open():
            asked_again.append(win.ask_name(root, "Mochi"))
            return answer

        return while_it_is_open

    win.simpledialog.answers[:] = [asks_again(""), asks_again("Momo"), "Tama"]
    assert win.ask_name(root, "Mochi") == "Momo"
    # Two windows and the one bell of the refused name: the calls from inside opened and rang nothing.
    assert asked_again == [None, None] and root.log == [window(root, "Mochi"), "bell", window(root, "")]
    assert win.ask_name(root, "Momo") == "Tama"  # and it can be asked again afterwards
    assert root.log[3:] == [window(root, "Momo")]


def test_a_name_window_that_fails_lets_the_error_out_and_can_be_asked_again(win):
    def fails():
        raise RuntimeError("the name window broke")

    root = Root(win)
    win.simpledialog.answers[:] = [fails, "Tama"]
    with pytest.raises(RuntimeError, match="the name window broke"):  # keeping it out of Tk is the caller's
        win.ask_name(root, "Mochi")
    assert win._asking is False
    assert win.ask_name(root, "Mochi") == "Tama"
    assert root.log == [window(root, "Mochi"), window(root, "Mochi")]


def test_the_fake_name_window_takes_only_the_two_options_used_and_wants_both(win):
    ask = win.simpledialog.askstring
    for options in ({"initialvalue": ""}, {"parent": None}, {"initialvalue": "", "parent": None, "show": "*"}):
        with pytest.raises(TypeError):
            ask("Name", "What?", **options)
    with pytest.raises(AssertionError):
        ask("Name", "What?", initialvalue=None, parent=None)
    assert win.simpledialog.log == []
    win.simpledialog.answers[:] = [lambda: 7]
    with pytest.raises(AssertionError):
        ask("Name", "What?", initialvalue="", parent=None)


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
    # The first four are tkinter's; the others are plain Python. `root` is
    # a Tk; `simpledialog` is a module, asked about in the next test.
    tk = {
        "tkinter": {"Menu", "BooleanVar"},
        "self.menu": {"add_command", "add_checkbutton", "delete", "tk_popup", "grab_release"},
        "root": {"bell"},
        "simpledialog": {"askstring"},
    }
    plain = {"self": {"fill"}, "functools": {"partial"}, "contextlib": {"suppress"}, "traceback": {"print_exc"}}
    assert calls == {**tk, **plain}
    classes, methods = sorted(tk["tkinter"]), sorted(tk["self.menu"])
    assert missing_from_real_tkinter(classes, methods) == ""
    assert missing_from_real_tkinter([*classes, "Meun"], [*methods, "add_comand"]) == "Meun,add_comand"
    assert missing_from_real_tkinter(["Tk"], ["bell"]) == ""
    assert missing_from_real_tkinter(["Tk"], ["bell", "bel"]) == "bel"


# The functions that tkinter's simpledialog.py defines, read from the file
# next to tkinter's own: nothing is imported, so no `_tkinter` is needed.
SIMPLEDIALOG_PROBE = """
import ast, importlib.util, pathlib, sys
spec = importlib.util.find_spec("tkinter")
source = pathlib.Path(spec.origin).with_name("simpledialog.py") if spec and spec.origin else None
if source is None or not source.is_file():
    sys.exit(3)
body = ast.parse(source.read_text(encoding="utf-8")).body
written = {node.name for node in body if isinstance(node, ast.FunctionDef)}
print(",".join(name for name in sys.argv[1].split(",") if name not in written))
"""


def missing_from_real_simpledialog(names):
    done = subprocess.run(
        [sys.executable, "-c", SIMPLEDIALOG_PROBE, ",".join(names)], cwd=PROJECT_ROOT, capture_output=True, text=True
    )
    if done.returncode == 3:
        pytest.skip("this Python has no tkinter source to read")
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


def test_the_name_window_is_a_function_of_the_real_simpledialog_which_is_taken_from_tkinter():
    names = sorted(calls_in_source()["simpledialog"])
    assert names == ["askstring"]
    assert missing_from_real_simpledialog(names) == ""
    assert missing_from_real_simpledialog([*names, "askstrnig"]) == "askstrnig"
    # The name in menu.py is tkinter's part and nothing else of that name.
    imports = [node for node in ast.parse(SOURCE.read_text()).body if isinstance(node, ast.ImportFrom)]
    assert [(node.module, [name.name for name in node.names]) for node in imports if node.module == "tkinter"] == [
        ("tkinter", ["simpledialog"])
    ]
