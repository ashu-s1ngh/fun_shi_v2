import ast
import contextlib
import ctypes
import functools
import importlib
import json
import os
import random
import signal
import sys
import types
from datetime import datetime, timedelta

import pytest

import deskcat.macos
import deskcat.windows
from deskcat import store
from deskcat.__main__ import main
from deskcat.sprites import ORANGE_TABBY, SIZE, to_rgba
from deskcat.windows import startup

from .conftest import PROJECT_ROOT
from .test_windows_dot import add_dot_fakes
from .test_windows_menu import AS_MADE, add_menu_fakes, ticks
from .test_windows_window import (
    KEY,
    SIDE,
    User32,
    bound,
    loaded_window,
    missing_from_real_tkinter,
    rows_of,
    said,
    shown,
)

SOURCE = PROJECT_ROOT / "deskcat" / "windows" / "app.py"
MODULE = "deskcat.windows.app"
MENU_MODULE = "deskcat.windows.menu"
DOT_MODULE = "deskcat.windows.dot"
REAL_SAVE = store.DEFAULT_PATH
NOON = datetime(2026, 11, 28, 12, 0, 0)
# Only a Windows Python has it; anywhere else the tests make one up.
BREAK = getattr(signal, "SIGBREAK", 21)
# What the app's menu holds, seven entries: the five as made; after Sleep
# "Laser dot", since the real loop can chase; and, before Quit, the switch,
# which can be turned unless a test says otherwise.
WITH_SWITCH = [*AS_MADE[:3], ("Laser dot", "normal"), AS_MADE[3], ("Start at login", "normal"), AS_MADE[-1]]


class Ended(BaseException):
    """The main loop ending, where the real one would: after the call in
    which quit() was asked for. It cuts the test's script short there; no
    `except Exception` in the app or the driver catches it."""


def add_main_loop(fake):
    """Adds Tk's timers and main loop to the window's fake tkinter, on a clock
    of its own: `fake.ms` is the time in milliseconds, and nothing waits.
    mainloop() runs `fake.during`, the test's script, which lets time pass
    with `fake.wait(ms)`; the calls that fall due are made as Tk makes them,
    one at a time and in order."""
    log = fake.log
    fake.ms, fake.waiting, fake.made, fake.ended, fake.destroyed = 0, {}, 0, False, False
    fake.during = lambda: None

    def after(self, ms, callback):
        assert type(ms) is int and ms > 0, "Tk takes whole milliseconds and nothing else"
        fake.made += 1
        fake.waiting[f"after#{fake.made}"] = (fake.ms + ms, fake.made, callback)
        log.append(("Tk.after", (ms, callback), {}))
        return f"after#{fake.made}"

    def after_cancel(self, name):
        # Stricter than Tk, which shrugs at a name it does not know: the app
        # only ever takes back the one that is waiting.
        del fake.waiting[name]
        log.append(("Tk.after_cancel", (name,), {}))

    def protocol(self, name, callback):
        log.append(("Tk.protocol", (name, callback), {}))

    def quit(self):
        fake.ended = True
        log.append(("Tk.quit", (), {}))

    def mainloop(self):
        log.append(("Tk.mainloop", (), {}))
        with contextlib.suppress(Ended):
            fake.during()

    def destroy(self):
        assert not fake.destroyed, "Tk raises when a destroyed root is destroyed again"
        fake.destroyed = True
        fake.waiting.clear()
        log.append(("Tk.destroy", (), {}))

    def wait(ms):
        until = fake.ms + ms
        while True:
            if fake.ended:
                raise Ended
            due = sorted((when, order, name) for name, (when, order, _) in fake.waiting.items())
            if not due or due[0][0] > until:
                break
            fake.ms, _, name = due[0]
            try:
                fake.waiting.pop(name)[2]()
            except Exception as error:
                raise AssertionError("an error went back into Tk") from error
        fake.ms = until

    for method in (after, after_cancel, protocol, quit, mainloop, destroy):
        setattr(fake.Tk, method.__name__, method)
    fake.wait = wait
    return fake


def fake_switch():
    """A class to stand where the app has LoginSwitch, a new one for each app
    that is loaded. `stands` is what starts() says and `reachable` what
    available() says; a turn moves `stands`. `fails` maps a call to the error
    it raises, `made` holds each switch the app made and `turned` the ways
    it was asked to turn."""

    class Switch:
        stands, reachable, fails, made, turned = False, True, {}, [], []

        def __init__(self):
            self.made.append(self)

        def _answer(self, name, answer):
            if name in self.fails:
                raise self.fails[name]
            return answer

        def starts(self):
            return self._answer("starts", self.stands)

        def available(self):
            return self._answer("available", self.reachable)

        def set(self, on):
            self.turned.append(on)
            self._answer("set", None)
            type(self).stands = on
            return True

    return Switch


@contextlib.contextmanager
def loaded_app():
    """deskcat.windows.app, and the window, the menu and the dot under it,
    bound to a fake tkinter with a main loop, menus, name windows and what
    the dot is made of; all of it is gone afterwards. Its LoginSwitch is a
    fake one, and the one it had is kept as `real_switch`."""
    before = {name: sys.modules.pop(name, None) for name in (MODULE, MENU_MODULE, DOT_MODULE)}
    with loaded_window() as window:
        add_main_loop(add_menu_fakes(add_dot_fakes(window.tkinter)))
        try:
            module = importlib.import_module(MODULE)
            # Here, so that it holds for every test there is and will be: no
            # app under test reaches the registry. On a Windows PC the real
            # switch would write to it at a choice of Start at login.
            module.real_switch, module.LoginSwitch = module.LoginSwitch, fake_switch()
            yield module
        finally:
            for name, module in before.items():
                vars(deskcat.windows).pop(name.rpartition(".")[2], None)
                sys.modules.pop(name, None)
                if module is not None:
                    sys.modules[name] = module


@pytest.fixture
def win(monkeypatch, tmp_path):
    """deskcat.windows.app bound to the fake tkinter and a fake Windows:
    win.tkinter and win.user32. Under it no test can write the real save
    file, end the test run or change the real signal handlers."""

    def ended(code):
        raise AssertionError(f"the driver ended the process with code {code}")

    saved = REAL_SAVE.stat().st_mtime_ns if REAL_SAVE.exists() else None
    user32 = User32()
    monkeypatch.setattr(ctypes, "windll", types.SimpleNamespace(user32=user32), raising=False)
    monkeypatch.setattr(signal, "SIGBREAK", BREAK, raising=False)
    with loaded_app() as module:
        # The app itself holds no tkinter: only the root the window hands it.
        module.tkinter, module.user32, module.handlers = sys.modules["tkinter"], user32, {}
        monkeypatch.setattr(store, "DEFAULT_PATH", tmp_path / "default" / "state.json")
        monkeypatch.setattr(os, "_exit", ended)
        monkeypatch.setattr(module.signal, "signal", module.handlers.__setitem__)
        yield module
    assert (REAL_SAVE.stat().st_mtime_ns if REAL_SAVE.exists() else None) == saved


@pytest.fixture
def loops(win, monkeypatch):
    """Puts a loop that only writes down what it is told in place of the real
    one. `wanted` is the rate it asks for, `fails` maps a call to the error
    it raises and `does` maps a call to what happens during it."""

    class FakeLoop:
        made, fails, does, wanted, screen_error = [], {}, {}, 10, None
        chasing = False  # a word and nothing to call: __getattr__ below would answer with a function, which is true
        can_chase = False  # the same; so the menu round it holds no "Laser dot" and never asks `chasing`

        # Four things, each by its place and none by a name: what the real loop is made with.
        def __init__(self, window, path, rng, pointer, /):
            self.window, self.path, self.rng, self.pointer, self.calls = window, path, rng, pointer, []
            self.cat = object()
            self.made.append(self)

        @property
        def rate(self):
            self.calls.append(("rate",))
            return self.wanted

        def __getattr__(self, name):
            def call(*args):
                self.calls.append((name, *args))
                self.does.get(name, lambda: None)()
                if name in self.fails:
                    raise self.fails[name]

            return call

    monkeypatch.setattr(win, "Loop", FakeLoop)
    return FakeLoop


@pytest.fixture
def real(win, monkeypatch):
    """The real loop, the real driver and the real menu, kept where a test can
    reach them: real.loop, real.driver, real.menu (the CatMenu), and
    real.ticks, the time of every tick so far."""
    kept = types.SimpleNamespace(ticks=[])

    class Loop(win.Loop):
        def tick(self, now):
            kept.ticks.append(now)
            super().tick(now)

    def keep(name, make):
        def made(*args):
            setattr(kept, name, make(*args))
            return getattr(kept, name)

        return made

    monkeypatch.setattr(win, "Loop", keep("loop", Loop))
    monkeypatch.setattr(win, "Driver", keep("driver", win.Driver))
    monkeypatch.setattr(win, "CatMenu", keep("menu", win.CatMenu))
    return kept


def at(ms):
    """The clock's time when the fake Tk's is `ms`."""
    return NOON + timedelta(milliseconds=ms)


def run(win, during=lambda: None, ends=False, **options):
    """Run the app with `during` as what happens while the main loop runs.
    The clock is the fake Tk's, so time passes only where a test says so.
    `ends` says whether the app is to end the main loop itself. Where it is
    not, the script must have run to its last line: a main loop that never
    ran or an end nobody expected would skip the checks in it unseen."""
    finished = []

    def script():
        during()
        finished.append(True)

    win.tkinter.during = script
    code = win.run(clock=lambda: at(win.tkinter.ms), **options)
    assert win.tkinter.ended == ends and (ends or finished)
    return code


def due(win, name):
    """When each `after` that is waiting for this callback falls due, in ms."""
    return sorted(when for when, _, callback in win.tkinter.waiting.values() if callback.__name__ == name)


def names_in(win):
    return [name for name, _, _ in win.tkinter.log]


def calls(loop, name):
    return [call for call in loop.calls if call[0] == name]


def place(win):
    """Where the window was last put."""
    return said(win, "Tk.geometry")[-1][0][0]


def corner(win):
    """The top-left corner of the window on the screen, as Tk counts."""
    return tuple(map(int, place(win).split("+")[1:]))


def on_the_cat(win):
    """A place on the screen that is on a solid pixel of the frame now shown."""
    rows = rows_of(shown(win))
    row, column = next((r, c) for r, colours in enumerate(rows) for c, colour in enumerate(colours) if colour != KEY)
    left, top = corner(win)
    return left + column * SIDE // SIZE, top + row * SIDE // SIZE


def mouse(win, kind, x_root, y_root):
    """Tk's event of this kind with the pointer there on the screen, given to
    what the window bound to its label, as Tk gives it."""
    left, top = corner(win)
    bound(win, kind)(types.SimpleNamespace(x_root=x_root, y_root=y_root, x=x_root - left, y=y_root - top))


def pick(win, real, title):
    """The user right-clicks the cat and chooses the item with this title.
    The click goes to what the window bound to its label, and the choice is
    made as Tk makes it: the item's command is called with nothing."""
    tk_menu, (x, y) = real.menu.menu, on_the_cat(win)
    before = len(tk_menu.shown)
    mouse(win, "<Button-3>", x, y)
    (*there, held), let_go = tk_menu.shown[before:]
    assert there == [x, y] and (title, "normal") in held and let_go == "let go"
    (command,) = [command for label, _, command in tk_menu.items if label == title]
    command()


def painted(frame):
    """A frame as the window paints it: a colour for each pixel, row by row,
    the clear ones in the key colour."""
    rgba = to_rgba(frame, ORANGE_TABBY)
    flat = ["#%02x%02x%02x" % tuple(rgba[i : i + 3]) if rgba[i + 3] else KEY for i in range(0, len(rgba), 4)]
    return [flat[i : i + SIZE] for i in range(0, len(flat), SIZE)]


def saved_at(path):
    return json.loads(path.read_text())["saved_at"]


def test_no_other_test_sees_the_fake_or_an_app_bound_to_it():
    before = sys.modules.get("tkinter")
    with loaded_app() as module:
        assert sys.modules[MODULE] is module and sys.modules["tkinter"] is not before
        # The menu under the app is bound to the same fake as the window.
        assert sys.modules[MENU_MODULE].tkinter is sys.modules["tkinter"] is sys.modules["deskcat.windows.window"].tkinter
        assert module.CatMenu is sys.modules[MENU_MODULE].CatMenu
    assert sys.modules.get("tkinter") is before
    assert not {MODULE, MENU_MODULE, "deskcat.windows.window"} & set(sys.modules)
    assert not any(hasattr(deskcat.windows, name) for name in ("app", "menu", "window"))


def test_everything_is_ready_when_the_main_loop_starts_and_gone_when_it_ends(win, tmp_path):
    seen = {}

    def during():
        seen["due"] = (due(win, "tick"), due(win, "watch"), len(win.tkinter.waiting))
        seen["signals"] = set(win.handlers)

    assert run(win, during, path=tmp_path / "state.json") == 0
    assert seen["due"] == ([100], [win.WATCH_MS], 2) and win.WATCH_MS == 1000
    assert seen["signals"] == {signal.SIGINT, signal.SIGTERM, BREAK}
    names = names_in(win)
    order = [names.index(name) for name in ("Tk", "Tk.withdraw", "Tk.deiconify", "Tk.mainloop", "Tk.destroy")]
    assert order == sorted(order) and names[-1] == "Tk.destroy"
    assert win.tkinter.waiting == {}


def test_the_loop_gets_the_window_the_save_path_its_own_random_numbers_and_the_windows_pointer(win, loops, tmp_path):
    run(win)
    win.tkinter.destroyed = False  # a second start, as in a new process
    run(win, path=tmp_path / "elsewhere.json")
    first, second = loops.made
    assert first.path == store.DEFAULT_PATH != REAL_SAVE and second.path == tmp_path / "elsewhere.json"
    assert isinstance(first.window, win.CatWindow) and type(first.rng) is random.Random
    # Fourth, where the dot is for the cat: window.py's pointer_x over the very window the loop got, and nothing more.
    assert win.pointer_x is sys.modules["deskcat.windows.window"].pointer_x
    for loop in (first, second):
        assert type(loop.pointer) is functools.partial and loop.pointer.func is win.pointer_x
        assert len(loop.pointer.args) == 1 and loop.pointer.args[0] is loop.window and loop.pointer.keywords == {}
    assert first.window is not second.window
    # Started with the clock's time, and saved when the main loop is over.
    assert first.calls == [("start", NOON), ("rate",), ("quit", NOON)]
    assert win.run.__defaults__ == (None, datetime.now)


def test_the_pointer_the_loop_is_handed_asks_the_apps_own_window_and_says_the_dots_x_for_the_cat(win, loops):
    def during():
        pointer, tk = loops.made[0].pointer, win.tkinter
        assert "Tk.winfo_pointerxy" not in names_in(win)  # not called at once, to hand in its answer
        tk.tk.pointer = (300, 500)
        before = len(tk.log)
        assert pointer() == 300 - SIDE / 2 == 268  # called with nothing: the pointer's x less half the window's side
        assert tk.log[before:] == [("Tk.winfo_pointerxy", (), {})]  # the one root there is: the window's
        tk.tk.pointer = (0, 0)
        assert pointer() == -32  # asked anew each time, nothing kept
        tk.tk.pointer = (-1, -1)
        assert pointer() is None

    run(win, during)


def test_the_real_loop_the_app_makes_can_chase_and_asks_no_pointer_while_no_cat_chases(win, real):
    def during():
        assert real.loop.can_chase is True and real.loop.chasing is False
        win.tkinter.wait(3000)  # a cat that sleeps is ticked too, once a second
        assert len(real.ticks) > 1 and real.loop.chasing is False
        assert "Tk.winfo_pointerxy" not in names_in(win)

    run(win, during)


def test_one_timer_tick_moves_the_window_and_updates_the_frame(win, real):
    def during():
        cat = real.loop.cat
        cat.pick_up()
        cat.drop(cat.x, 300)  # in the air, so the very next tick moves it
        before = (place(win), len(said(win, "Label.configure")), cat.frame)

        win.tkinter.wait(100)
        assert real.ticks == [at(100)] and 280 < cat.y < 300 and cat.frame != before[2]
        assert place(win) == f"+{round(cat.x)}+{round(1040 - cat.y - SIDE)}" != before[0]
        assert len(said(win, "Label.configure")) == before[1] + 1
        assert rows_of(shown(win)) == painted(cat.frame)

    run(win, during)


def test_ten_ticks_a_second_awake_one_asleep_and_never_two_timers_or_none(win, real):
    def during():
        tk, cat = win.tkinter, real.loop.cat
        tk.wait(1000)
        assert real.ticks == [at(ms) for ms in range(100, 1001, 100)]

        cat.nap()
        tk.wait(100)  # the tick that finds the cat asleep asks for the slow timer itself
        assert cat.asleep and due(win, "tick") == [2100]
        tk.wait(3000)
        assert real.ticks[10:] == [at(ms) for ms in (1100, 2100, 3100, 4100)]
        assert cat.asleep and due(win, "tick") == [5100]

        # Woken between two ticks, as a click will do it.
        real.driver.press(cat.x, cat.y)
        real.driver.release(cat.x, cat.y)
        assert not cat.asleep and due(win, "tick") == [4200]
        tk.wait(1000)
        assert real.ticks[14:] == [at(ms) for ms in range(4200, 5101, 100)]
        assert due(win, "tick") == [5200] and len(said(win, "Tk.after_cancel")) == 2

    run(win, during)


def test_the_next_tick_is_set_before_this_one_runs(win, loops):
    seen = []
    loops.does["tick"] = lambda: seen.append(due(win, "tick"))
    run(win, lambda: win.tkinter.wait(300))
    assert seen == [[200], [300], [400]]


def test_the_bounds_come_from_the_work_area(win, real):
    def during():
        cat = real.loop.cat
        assert (cat.x, cat.y) == ((62 + 1920 - SIDE) / 2, 0)
        cat.pick_up()
        cat.drag_to(1e9, 1e9)
        assert (cat.x, cat.y) == (1920 - SIDE, 1040 - 30 - SIDE)
        cat.drag_to(-1e9, -1e9)
        assert (cat.x, cat.y) == (62, 0)

    run(win, during)


def test_a_changed_work_area_reaches_the_loop_within_a_second_and_an_unchanged_one_never(win, loops):
    def during():
        tk, loop = win.tkinter, loops.made[0]
        tk.wait(5000)
        assert calls(loop, "screen_changed") == []

        win.user32.area = (0, 0, 800, 600)
        tk.wait(999)
        assert calls(loop, "screen_changed") == []
        tk.wait(1)
        assert calls(loop, "screen_changed") == [("screen_changed",)]

        # The taskbar goes from the bottom to the top: the same room for the
        # cat, so nothing to tell the loop. The next tick puts the window right.
        win.user32.area = (0, 40, 800, 640)
        tk.wait(5000)
        assert len(calls(loop, "screen_changed")) == 1 and due(win, "watch") == [12000]

    run(win, during)


def test_a_taskbar_that_grows_brings_the_real_cat_back_inside(win, real):
    def during():
        cat = real.loop.cat
        cat.pick_up()
        cat.drop(1e9, 0)
        assert cat.x == 1920 - SIDE
        win.user32.area = (0, 0, 300, 200)
        win.tkinter.wait(1000)
        assert cat.x == 300 - SIDE and place(win) == f"+{300 - SIDE}+{200 - SIDE}"

    run(win, during)


def test_a_taskbar_that_moves_while_the_cat_starts_is_seen_a_second_later_and_not_missed(win, real, monkeypatch):
    show = win.CatWindow.show

    def show_while_the_taskbar_moves(self):
        # The last step of the loop's start: the loop has read the work area
        # by now, and the app does not read it again before the main loop.
        win.user32.area = (0, 0, 800, 600)
        show(self)

    monkeypatch.setattr(win.CatWindow, "show", show_while_the_taskbar_moves)

    def during():
        cat = real.loop.cat
        # The cat did start in the old work area, and the change is there.
        assert cat.x == (62 + 1920 - SIDE) / 2 and win.user32.area == (0, 0, 800, 600)
        win.tkinter.wait(1000)
        cat.pick_up()
        cat.drag_to(1e9, 1e9)
        assert (cat.x, cat.y) == (800 - SIDE, 600 - SIDE)
        cat.drag_to(-1e9, -1e9)
        assert (cat.x, cat.y) == (0, 0)

    run(win, during)


def test_a_work_area_that_cannot_be_read_stops_nothing_and_is_asked_for_again(win, loops):
    def during():
        tk, loop = win.tkinter, loops.made[0]
        win.user32.answer = 0
        tk.wait(3000)
        assert calls(loop, "screen_changed") == [] and len(calls(loop, "tick")) == 30

        win.user32.answer, win.user32.area = 1, (0, 0, 800, 600)
        tk.wait(1000)
        assert len(calls(loop, "screen_changed")) == 1

    assert run(win, during) == 0


def test_a_change_the_loop_could_not_take_is_handed_over_until_it_does(win, loops):
    def during():
        tk, loop = win.tkinter, loops.made[0]
        win.user32.area = (0, 0, 800, 600)
        loops.screen_error = OSError("Windows did not say where the taskbar is")
        tk.wait(3000)
        assert len(calls(loop, "screen_changed")) == 3

        loops.screen_error = None
        tk.wait(3000)
        assert len(calls(loop, "screen_changed")) == 4

    run(win, during)


@pytest.fixture
def saves(win, monkeypatch):
    """Writes each save into the fake Tk's list, so the order can be read off."""
    save = store.save

    def noted(*args):
        win.tkinter.log.append(("store.save", (), {}))
        save(*args)

    monkeypatch.setattr(store, "save", noted)


def test_quit_only_ends_the_main_loop_and_the_one_save_comes_after_it(win, real, saves, tmp_path):
    path = tmp_path / "state.json"

    def during():
        win.tkinter.wait(5000)
        real.driver.choose("quit")
        assert names_in(win)[-1] == "Tk.quit" and not path.exists()
        win.tkinter.wait(60000)
        raise AssertionError("the main loop went on after quit")

    assert run(win, during, path=path, ends=True) == 0
    names = names_in(win)
    assert names[-3:] == ["Tk.quit", "store.save", "Tk.destroy"] and names.count("store.save") == 1
    assert names.index("Tk.mainloop") < names.index("Tk.quit")
    assert saved_at(path) == "2026-11-28T12:00:05" and len(real.ticks) == 50


def test_a_request_to_close_the_window_is_the_same_way_out_as_quit(win, real, saves, tmp_path):
    path = tmp_path / "state.json"

    def during():
        ((name, close), _) = said(win, "Tk.protocol")[0]
        assert name == "WM_DELETE_WINDOW" and len(said(win, "Tk.protocol")) == 1
        win.tkinter.wait(2000)
        close()
        win.tkinter.wait(60000)

    assert run(win, during, path=path, ends=True) == 0
    assert names_in(win)[-3:] == ["Tk.quit", "store.save", "Tk.destroy"]
    assert saved_at(path) == "2026-11-28T12:00:02"


@pytest.mark.parametrize("number", [signal.SIGINT, signal.SIGTERM, BREAK])
def test_ctrl_c_and_the_other_end_signals_end_the_main_loop_so_the_save_still_comes(win, real, saves, tmp_path, number):
    path = tmp_path / "state.json"

    def during():
        win.tkinter.wait(5000)
        win.handlers[number](number, None)
        win.tkinter.wait(60000)

    assert run(win, during, path=path, ends=True) == 0
    assert names_in(win)[-3:] == ["Tk.quit", "store.save", "Tk.destroy"]
    assert saved_at(path) == "2026-11-28T12:00:05" and len(real.ticks) == 50


def test_no_work_area_at_the_start_says_so_and_returns_1_without_a_main_loop(win, capsys, tmp_path):
    win.user32.answer = 0
    assert win.run(path=tmp_path / "state.json", clock=lambda: NOON) == 1
    said_so = capsys.readouterr()
    assert said_so.err == "The cat could not start: Windows did not say where the taskbar is.\n"
    assert said_so.out == ""
    names = names_in(win)
    assert not {"Tk.mainloop", "Tk.deiconify", "Tk.after", "Tk.protocol", "Tk.quit"} & set(names)
    assert names[-1] == "Tk.destroy" and win.handlers == {} and not (tmp_path / "state.json").exists()


def broken(*ignored):
    raise RuntimeError("something of the app's own is broken")


@pytest.mark.parametrize(
    "owner, name, ends",
    [
        (lambda win: win.tkinter.Tk, "after", "2026-11-28T12:00:00.100000"),  # met by the first tick
        (lambda win: win.CatWindow, "bounds", "2026-11-28T12:00:01"),  # met by the first look at the work area
    ],
)
def test_an_error_in_what_tk_calls_here_is_shown_saves_and_ends_with_code_1(
    win, real, saves, monkeypatch, capsys, tmp_path, owner, name, ends
):
    path = tmp_path / "state.json"

    def during():
        monkeypatch.setattr(owner(win), name, broken)
        win.tkinter.wait(60000)

    # Nothing went back into Tk: the fake's wait() would have said so.
    assert run(win, during, path=path, ends=True) == 1
    assert names_in(win)[-3:] == ["Tk.quit", "store.save", "Tk.destroy"] and saved_at(path) == ends
    assert "RuntimeError: something of the app's own is broken" in capsys.readouterr().err


def test_an_error_while_the_error_is_shown_stays_inside_and_the_end_was_asked_for_first(
    win, real, saves, monkeypatch, tmp_path
):
    path = tmp_path / "state.json"
    asked_to_end = []

    def cannot_show():
        asked_to_end.append(win.tkinter.ended)
        raise ValueError("I/O operation on closed file.")  # what a closed stderr says

    def during():
        monkeypatch.setattr(win.traceback, "print_exc", cannot_show)
        monkeypatch.setattr(win.CatWindow, "bounds", broken)
        win.tkinter.wait(60000)

    # Nothing went back into Tk: the fake's wait() would have said so.
    assert run(win, during, path=path, ends=True) == 1
    assert asked_to_end == [True]
    names = names_in(win)
    assert names[-3:] == ["Tk.quit", "store.save", "Tk.destroy"] and names.count("store.save") == 1
    assert saved_at(path) == "2026-11-28T12:00:01"


def test_a_menu_that_cannot_open_stays_out_of_tk_is_shown_saves_once_and_ends_with_code_1(
    win, real, saves, capsys, tmp_path
):
    path = tmp_path / "state.json"

    def during():
        tk_menu = real.menu.menu
        tk_menu.broken = RuntimeError("Tk cannot show a menu")
        win.tkinter.wait(2000)
        x, y = on_the_cat(win)
        mouse(win, "<Button-3>", x, y)  # as Tk calls the label's binding: an error out of it would be in Tk
        # Tried where the click was, and the mouse let go; the end is asked for and nothing saved yet.
        assert tk_menu.shown == [(x, y, WITH_SWITCH), "let go"]
        assert names_in(win)[-1] == "Tk.quit" and not path.exists()
        win.tkinter.wait(60000)
        raise AssertionError("the main loop went on after the error")

    assert run(win, during, path=path, ends=True) == 1
    names = names_in(win)
    assert names[-3:] == ["Tk.quit", "store.save", "Tk.destroy"] and names.count("store.save") == 1
    assert saved_at(path) == "2026-11-28T12:00:02"
    shown_error = capsys.readouterr().err
    assert shown_error.startswith("Traceback") and shown_error.count("RuntimeError: Tk cannot show a menu") == 1


def test_a_main_loop_that_fails_still_saves_once_then_destroys_and_its_error_comes_out(win, real, saves, tmp_path):
    path = tmp_path / "state.json"
    error = RuntimeError("Tk's main loop gave up")

    def during():
        win.tkinter.wait(3000)
        raise error  # out of the fake main loop, as out of a real one

    with pytest.raises(RuntimeError) as raised:
        run(win, during, path=path)
    assert raised.value is error
    names = names_in(win)
    assert names[-2:] == ["store.save", "Tk.destroy"] and names.count("store.save") == 1
    assert saved_at(path) == "2026-11-28T12:00:03"


def test_a_destroy_that_fails_too_does_not_hide_the_error_of_the_main_loop(win, real, saves, monkeypatch, tmp_path):
    path = tmp_path / "state.json"
    error = RuntimeError("Tk's main loop gave up")
    tried = []

    def gone(self):
        tried.append(names_in(win).count("store.save"))
        raise RuntimeError("the application has been destroyed")

    def during():
        monkeypatch.setattr(win.tkinter.Tk, "destroy", gone)
        raise error

    with pytest.raises(RuntimeError) as raised:
        run(win, during, path=path)
    assert raised.value is error
    assert tried == [1] and names_in(win).count("store.save") == 1  # tried once, after the one save


@pytest.fixture
def locks(win, saves, monkeypatch):
    """Keeps each lock the app opens, and writes its opening and its closing
    into the fake Tk's list, so the order can be read off. Each lock also
    holds `closed_at_delete`: for each time its file was to be deleted,
    whether it was closed by then."""
    kept, here, remove = [], win._here, os.remove

    def noted(folder):
        lock = here(folder)
        kept.append(lock)
        win.tkinter.log.append(("lock.open", (), {}))
        if lock is not None:
            close = lock.close
            lock.close = lambda: (win.tkinter.log.append(("lock.close", (), {})), close())
            lock.closed_at_delete = []
        return lock

    def asked(path):
        # Windows deletes no file that is still open, and the Mac these
        # tests run on deletes it all the same: the file being gone
        # afterwards says nothing about the order.
        for lock in kept:
            if lock is not None and os.fspath(lock.name) == os.fspath(path):
                lock.closed_at_delete.append(lock.closed)
        remove(path)

    monkeypatch.setattr(win, "_here", noted)
    monkeypatch.setattr(win.os, "remove", asked)
    return kept


def let_go_last(win, locks, folder):
    """The one lock was closed after the window went, its file was deleted
    once and only after that, and it is gone."""
    (lock,) = locks
    closed_last = lock.closed and names_in(win)[-2:] == ["Tk.destroy", "lock.close"]
    return closed_last and lock.closed_at_delete == [True] and not (folder / "cat.lock").exists()


def test_the_lock_is_held_from_before_the_window_until_after_the_save_and_the_destroy(win, real, locks, capsys):
    folder = store.DEFAULT_PATH.parent  # with no path given: next to the default save file
    assert not folder.exists() and win.LOCK == "cat.lock"

    def during():
        win.tkinter.wait(3000)
        assert not locks[0].closed and (folder / "cat.lock").read_text() == str(os.getpid())

    assert run(win, during) == 0
    names = names_in(win)
    assert names[:2] == ["lock.open", "Tk"] and names[-3] == "store.save" and let_go_last(win, locks, folder)
    assert capsys.readouterr() == ("", "")  # a cat with its lock has nothing to say


def test_the_lock_is_let_go_last_when_the_cat_could_not_start(win, locks, capsys, tmp_path):
    win.user32.answer = 0
    assert win.run(path=tmp_path / "state.json", clock=lambda: NOON) == 1
    assert names_in(win)[:2] == ["lock.open", "Tk"] and let_go_last(win, locks, tmp_path)


def test_the_lock_is_let_go_last_when_something_of_the_apps_own_broke(win, real, locks, monkeypatch, capsys, tmp_path):
    def during():
        monkeypatch.setattr(win.CatWindow, "bounds", broken)
        win.tkinter.wait(60000)

    assert run(win, during, path=tmp_path / "state.json", ends=True) == 1
    assert names_in(win)[-4:-2] == ["Tk.quit", "store.save"] and let_go_last(win, locks, tmp_path)


# The last two are no Exception: Ctrl-C where no handler took it, and an exit
# asked for from inside. A lock let go only for an Exception would stay.
@pytest.mark.parametrize(
    "error",
    [RuntimeError("Tk's main loop gave up"), KeyboardInterrupt(), SystemExit(3)],
    ids=["an error", "ctrl-c", "an exit"],
)
def test_the_lock_is_let_go_last_when_the_main_loop_failed_and_a_leftover_one_was_no_trouble(
    win, real, locks, tmp_path, error
):
    (tmp_path / "cat.lock").write_text("left by a cat that was killed")

    def during():
        assert not locks[0].closed and (tmp_path / "cat.lock").read_text() == str(os.getpid())
        raise error

    with pytest.raises(type(error)) as raised:
        run(win, during, path=tmp_path / "state.json")
    assert raised.value is error
    assert names_in(win)[-3] == "store.save" and let_go_last(win, locks, tmp_path)


def refused(path, *ignored, **options):
    raise PermissionError(13, "Access is denied", str(path))


@pytest.mark.parametrize(
    "block",
    [
        lambda win, folder, monkeypatch: folder.write_text("a plain file where the folder should be"),
        # No lock is to be had in a folder that is there. (A folder where the
        # lock should be is no such case any more: it reads as a cat's lock.)
        lambda win, folder, monkeypatch: monkeypatch.setattr(win, "open", refused, raising=False),
    ],
)
def test_a_lock_that_cannot_be_opened_stops_nothing(win, real, locks, monkeypatch, capsys, tmp_path, block):
    said = []

    def during():
        said.append(capsys.readouterr())  # by now: later the launcher has long looked for the cat
        win.tkinter.wait(1000)

    block(win, tmp_path / "data", monkeypatch)
    assert run(win, during, path=tmp_path / "data" / "state.json") == 0
    assert locks == [None] and len(real.ticks) == 10
    assert win.NO_LOCK == "The cat could not make its lock file, so the launcher will not see this cat:"
    # On stderr, which is the log where there is no console.
    assert [*said, capsys.readouterr()] == [("", f"{win.NO_LOCK} {tmp_path / 'data' / 'cat.lock'}\n"), ("", "")]


def test_a_disk_too_full_for_the_number_still_gives_a_lock_and_closing_it_stops_nothing(
    win, loops, locks, monkeypatch, tmp_path
):
    met = []

    def full():
        met.append(names_in(win)[-1:])
        raise OSError(28, "No space left on device")

    def opened(*args, **options):
        lock = open(*args, **options)
        lock.flush = full  # close() asks for it too
        return lock

    monkeypatch.setattr(win, "open", opened, raising=False)
    assert run(win, lambda: locks[0].closed and broken(), path=tmp_path / "state.json") == 0
    assert let_go_last(win, locks, tmp_path)
    # Met twice and no more: for the number, before anything else, and in
    # close(). A lock opened some other way would meet no full disk at all.
    assert met == [[], ["lock.close"]]


def test_a_lock_that_cannot_be_deleted_afterwards_is_left_there_and_stops_nothing(
    win, loops, locks, monkeypatch, tmp_path
):
    def held(path):
        raise PermissionError(13, "The process cannot access the file", str(path))

    monkeypatch.setattr(win.os, "remove", held)
    assert run(win, path=tmp_path / "state.json") == 0
    assert locks[0].closed and (tmp_path / "cat.lock").exists()


def test_a_second_cat_says_that_one_is_there_and_touches_nothing_of_the_first(
    win, locks, monkeypatch, capsys, tmp_path
):
    path, lock, stop, remove = tmp_path / "state.json", tmp_path / "cat.lock", tmp_path / "cat.stop", os.remove
    lock.write_text("4711")
    stop.write_text("meant for the cat that is there")
    tried = []

    def held(file):
        # Windows deletes no file that a program holds open. This Mac would.
        if os.fspath(file) == os.fspath(lock):
            tried.append(file)
            raise PermissionError(13, "The process cannot access the file", str(file))
        remove(file)

    monkeypatch.setattr(win.os, "remove", held)
    assert win.run(path=path, clock=lambda: NOON) == 0 and win.ALREADY_HERE == "The cat is already on the desktop."
    said_so = capsys.readouterr()
    assert said_so.out == win.ALREADY_HERE + "\n" and said_so.err == ""  # no error: not where the errors go
    # No window, no save, no lock of its own, and the one try at the other's was the question.
    assert names_in(win) == [] and locks == [] and not path.exists() and len(tried) == 1
    assert lock.read_text() == "4711" and stop.read_text() == "meant for the cat that is there"


def test_a_stop_file_ends_the_cat_within_a_second_with_one_save_and_is_gone(win, real, locks, monkeypatch, tmp_path):
    path, stop = tmp_path / "state.json", tmp_path / "cat.stop"

    def during():
        win.tkinter.wait(2500)
        stop.write_text("")
        # Looked for before the work area: this would end the cat with code 1.
        monkeypatch.setattr(win.CatWindow, "bounds", broken)
        win.tkinter.wait(60000)

    assert run(win, during, path=path, ends=True) == 0 and win.STOP == "cat.stop"
    names = names_in(win)
    assert names[-4:-2] == ["Tk.quit", "store.save"] and names.count("store.save") == 1
    assert saved_at(path) == "2026-11-28T12:00:03" and not stop.exists() and let_go_last(win, locks, tmp_path)


def test_a_stop_file_in_the_cats_first_second_is_obeyed_and_not_taken_for_an_old_one(win, real, locks, tmp_path):
    path, stop = tmp_path / "state.json", tmp_path / "cat.stop"

    def during():
        stop.write_text("")  # the main loop has only just begun: the old ones went before the lock
        win.tkinter.wait(60000)

    assert run(win, during, path=path, ends=True) == 0
    names = names_in(win)
    assert names[-4:-2] == ["Tk.quit", "store.save"] and names.count("store.save") == 1
    # The very first look, to the millisecond: it comes before the tick that is due with it.
    assert saved_at(path) == "2026-11-28T12:00:01" and real.ticks == [at(ms) for ms in range(100, 1000, 100)]
    assert not stop.exists() and let_go_last(win, locks, tmp_path)


def test_a_stop_file_that_cannot_be_deleted_still_ends_the_cat(win, loops, locks, tmp_path):
    def during():
        (tmp_path / "cat.stop").mkdir()  # a folder: nothing deletes it as a file
        win.tkinter.wait(60000)

    assert run(win, during, path=tmp_path / "state.json", ends=True) == 0
    assert calls(loops.made[0], "quit") == [("quit", at(1000))] and let_go_last(win, locks, tmp_path)


def test_a_stop_file_left_from_before_is_gone_before_the_window_is_made_and_the_cat_stays(
    win, real, locks, monkeypatch, tmp_path
):
    stop, made, there = tmp_path / "cat.stop", win.CatWindow, []
    stop.write_text("")
    monkeypatch.setattr(win, "CatWindow", lambda: there.append(stop.exists()) or made())
    assert run(win, lambda: win.tkinter.wait(5000), path=tmp_path / "state.json") == 0
    assert there == [False] and len(real.ticks) == 50 and let_go_last(win, locks, tmp_path)


def test_a_stop_file_from_before_that_cannot_be_deleted_says_so_and_no_cat_starts(win, locks, capsys, tmp_path):
    stop = tmp_path / "cat.stop"
    stop.mkdir()
    assert win.run(path=tmp_path / "state.json", clock=lambda: NOON) == 1
    said_so = capsys.readouterr()
    assert said_so.err == f"The cat could not start: {stop} is left from before and could not be deleted.\n"
    assert said_so.out == ""
    # No window, and no lock was ever taken: nothing says that a cat is here.
    assert names_in(win) == [] and locks == [] and not (tmp_path / "cat.lock").exists()


@pytest.fixture
def screen(win, monkeypatch):
    """Windows' answer to "has an app the whole screen?", for a test to set:
    screen.full. screen.asked counts how often the app asked."""
    screen = types.SimpleNamespace(full=False, asked=0)

    def app_is_full_screen():
        screen.asked += 1
        return screen.full

    monkeypatch.setattr(win, "app_is_full_screen", app_is_full_screen)
    return screen


def hidden_and_shown(win):
    """(how often the app hid the window, how often it was shown): the
    window's own withdraw, as it is made, is not counted."""
    names = names_in(win)
    return names.count("Tk.withdraw") - 1, names.count("Tk.deiconify")


def test_full_screen_is_seen_within_a_second_and_the_window_is_hidden_once_and_shown_once_after(win, real, screen):
    def during():
        tk = win.tkinter
        tk.wait(2500)
        assert hidden_and_shown(win) == (0, 1)  # the one show is the loop's, at the start
        screen.full = True
        tk.wait(499)
        assert hidden_and_shown(win) == (0, 1)
        tk.wait(1)
        assert hidden_and_shown(win) == (1, 1)
        tk.wait(60000)  # however long it lasts
        assert hidden_and_shown(win) == (1, 1)

        screen.full = False
        tk.wait(999)
        assert hidden_and_shown(win) == (1, 1)
        tk.wait(1)
        assert hidden_and_shown(win) == (1, 2)
        tk.wait(60000)
        assert hidden_and_shown(win) == (1, 2)

        screen.full = True  # and again: what was shown can be hidden
        tk.wait(1000)
        assert hidden_and_shown(win) == (2, 2)
        assert screen.asked == 125 and due(win, "watch") == [126000]  # once a second, with the look

    assert run(win, during) == 0


def test_with_no_full_screen_ever_the_window_is_never_hidden_and_never_shown_again(win, real, screen):
    def during():
        win.tkinter.wait(60000)
        assert hidden_and_shown(win) == (0, 1) and screen.asked == 60

    assert run(win, during) == 0


def test_a_held_cat_stays_under_full_screen_until_it_is_put_down_and_is_hidden_then(win, real, screen):
    def during():
        tk, cat = win.tkinter, real.loop.cat
        tk.wait(100)
        x, y = on_the_cat(win)
        mouse(win, "<ButtonPress-1>", x, y)
        mouse(win, "<B1-Motion>", x, y - 4)
        screen.full = True
        tk.wait(3300)
        assert cat.held and screen.asked == 3 and hidden_and_shown(win) == (0, 1)
        mouse(win, "<ButtonRelease-1>", x, y - 4)
        assert not cat.held
        tk.wait(599)
        assert hidden_and_shown(win) == (0, 1)
        tk.wait(1)  # the first look after it was put down
        assert hidden_and_shown(win) == (1, 1)

    assert run(win, during) == 0


def test_a_hidden_cat_is_not_ticked_moved_drawn_or_saved_however_long_it_lasts(win, real, screen, saves, tmp_path):
    path = tmp_path / "state.json"

    def during():
        tk, cat = win.tkinter, real.loop.cat
        screen.full = True
        tk.wait(1000)
        # The look comes before the tick that is due with it, and takes that one back.
        assert hidden_and_shown(win) == (1, 1) and real.ticks == [at(ms) for ms in range(100, 1000, 100)]
        assert due(win, "tick") == [] and len(win.tkinter.waiting) == 1
        cat.pick_up()
        cat.drop(cat.x, 300)  # in the air, so any tick would move it
        before = (place(win), len(said(win, "Label.configure")), len(said(win, "PhotoImage")), cat.y, cat.energy)
        tk.wait(600000)
        assert len(real.ticks) == 9 and due(win, "tick") == []
        after = (place(win), len(said(win, "Label.configure")), len(said(win, "PhotoImage")), cat.y, cat.energy)
        assert after == before
        assert names_in(win).count("store.save") == 0 and not path.exists()  # nothing by the clock: nothing changes
        # The look itself goes on, every second.
        assert screen.asked == 601 and due(win, "watch") == [602000] and hidden_and_shown(win) == (1, 1)

    assert run(win, during, path=path) == 0
    assert names_in(win).count("store.save") == 1 and saved_at(path) == "2026-11-28T12:10:01"  # the one at the end


def test_a_timer_asked_for_while_hidden_sets_no_tick_and_its_rate_is_used_after(win, loops, screen, monkeypatch):
    drivers, make = [], win.Driver
    monkeypatch.setattr(win, "Driver", lambda *args: drivers.append(make(*args)) or drivers[-1])

    def during():
        tk, loop = win.tkinter, loops.made[0]
        loop.cat = types.SimpleNamespace(held=False)
        screen.full = True
        tk.wait(1000)
        assert due(win, "tick") == [] and len(said(win, "Tk.after_cancel")) == 1  # the waiting one, taken back
        loops.wanted = 1
        drivers[0].follow_rate()  # the driver's set_timer, as after a choice from the menu
        assert due(win, "tick") == [] and len(said(win, "Tk.after_cancel")) == 1
        tk.wait(5000)
        assert len(calls(loop, "tick")) == 9 and due(win, "tick") == []

        screen.full = False
        tk.wait(1000)
        assert calls(loop, "tick")[9:] == [("tick", at(7000))]
        assert due(win, "tick") == [8000] and len(said(win, "Tk.after_cancel")) == 1  # once a second, as asked
        tk.wait(3000)
        assert len(calls(loop, "tick")) == 13 and due(win, "tick") == [11000]

    assert run(win, during) == 0


def test_on_the_way_back_one_tick_comes_before_the_show_and_exactly_one_is_waiting_after(win, loops, screen):
    loops.does["tick"] = lambda: win.tkinter.log.append(("loop.tick", (), {}))

    def during():
        tk, loop = win.tkinter, loops.made[0]
        loop.cat = types.SimpleNamespace(held=False)
        for back in (32000, 35000):  # hidden and back twice: never two timers or none
            ticks = len(calls(loop, "tick"))
            screen.full = True
            tk.wait(back - 1000 - tk.ms)
            assert due(win, "tick") == [] and len(win.tkinter.waiting) == 1
            screen.full = False
            tk.wait(999)
            assert due(win, "tick") == [] and names_in(win)[-1] != "Tk.deiconify"
            tk.wait(1)
            # The next tick is set, the cat is ticked once, and only then is it shown.
            assert names_in(win)[-3:] == ["Tk.after", "loop.tick", "Tk.deiconify"]
            assert calls(loop, "tick")[-1] == ("tick", at(back)) and due(win, "tick") == [back + 100]
            tk.wait(1000)
            assert due(win, "tick") == [back + 1100] and len(win.tkinter.waiting) == 2
        assert len(calls(loop, "tick")) == ticks + 9 + 1 + 10

    assert run(win, during) == 0


def test_a_cat_that_asks_for_another_rate_as_it_comes_back_gets_one_timer_at_that_rate(win, loops, screen):
    def during():
        tk, loop = win.tkinter, loops.made[0]
        loop.cat = types.SimpleNamespace(held=False)
        screen.full = True
        tk.wait(1000)
        loops.wanted = 1  # found by the tick that brings the cat back, which asks for the slow timer itself
        screen.full = False
        tk.wait(1000)
        assert due(win, "tick") == [3000] and len(win.tkinter.waiting) == 2
        tk.wait(3000)
        assert calls(loop, "tick")[9:] == [("tick", at(ms)) for ms in (2000, 3000, 4000, 5000)]

    assert run(win, during) == 0


def test_a_cat_hidden_for_ten_minutes_has_rested_and_has_not_walked_ten_minutes_worth(win, real, screen, tmp_path):
    path = tmp_path / "state.json"
    store.save(path, store.State(energy=85.0), NOON)  # too rested to nap by day, with room left to rest

    def during():
        tk, cat = win.tkinter, real.loop.cat
        screen.full = True
        tk.wait(1000)
        tired, x = cat.energy, cat.x
        assert tired < 85 and len(real.ticks) == 9
        tk.wait(600000)
        assert (cat.energy, cat.x, len(real.ticks)) == (tired, x, 9)

        screen.full = False
        tk.wait(1000)
        assert real.ticks[9:] == [at(602000)]  # one tick for the ten minutes, not six thousand
        assert cat.energy > 99 > tired
        assert abs(cat.x - x) <= 6  # one tick's walk at the most: 60 a second
        # Put where it is and drawn as it is before it is seen, and ticked on from there.
        assert names_in(win)[-2:] == ["Tk.geometry", "Tk.deiconify"]
        assert place(win) == f"+{round(cat.x)}+{round(1040 - cat.y - SIDE)}"
        assert rows_of(shown(win)) == painted(cat.frame)
        assert due(win, "tick") == [602100] and hidden_and_shown(win) == (1, 2)

    assert run(win, during, path=path) == 0


def test_a_stop_file_is_obeyed_while_the_cat_is_hidden_with_the_one_save(win, real, locks, screen, tmp_path):
    path, stop = tmp_path / "state.json", tmp_path / "cat.stop"

    def during():
        screen.full = True
        win.tkinter.wait(2500)
        assert hidden_and_shown(win) == (1, 1)
        stop.write_text("")
        win.tkinter.wait(60000)

    assert run(win, during, path=path, ends=True) == 0
    names = names_in(win)
    assert names[-4:-2] == ["Tk.quit", "store.save"] and names.count("store.save") == 1
    assert saved_at(path) == "2026-11-28T12:00:03" and not stop.exists() and let_go_last(win, locks, tmp_path)
    assert hidden_and_shown(win) == (1, 1)  # it goes as it is: not brought back first


def test_a_cat_asked_to_go_is_not_hidden_first_the_stop_file_comes_before_the_question(win, real, screen, tmp_path):
    def during():
        screen.full = True
        (tmp_path / "cat.stop").write_text("")
        win.tkinter.wait(60000)

    assert run(win, during, path=tmp_path / "state.json", ends=True) == 0
    assert screen.asked == 0 and hidden_and_shown(win) == (0, 1)


def test_the_work_area_is_looked_at_as_before_while_the_cat_is_hidden(win, loops, screen):
    def during():
        tk, loop = win.tkinter, loops.made[0]
        loop.cat = types.SimpleNamespace(held=False)
        screen.full = True
        tk.wait(1000)
        assert hidden_and_shown(win) == (1, 0) and calls(loop, "screen_changed") == []
        win.user32.area = (0, 0, 800, 600)
        tk.wait(1000)
        assert calls(loop, "screen_changed") == [("screen_changed",)]
        tk.wait(5000)
        assert len(calls(loop, "screen_changed")) == 1 and hidden_and_shown(win) == (1, 0)

    assert run(win, during) == 0


def test_full_screen_is_asked_about_and_acted_on_while_the_work_area_cannot_be_read(win, loops, screen):
    def during():
        tk, loop = win.tkinter, loops.made[0]
        loop.cat = types.SimpleNamespace(held=False)
        win.user32.answer = 0  # asked before the work area, so this stops neither the hiding nor the coming back
        screen.full = True
        tk.wait(1000)
        assert hidden_and_shown(win) == (1, 0)
        screen.full = False
        tk.wait(1000)
        assert hidden_and_shown(win) == (1, 1) and screen.asked == 2

    assert run(win, during) == 0


def test_the_real_question_is_the_one_asked_and_says_no_where_there_is_no_shell32(win):
    import deskcat.windows.fullscreen

    assert win.app_is_full_screen is deskcat.windows.fullscreen.app_is_full_screen
    assert win.app_is_full_screen() is False  # the fake Windows of these tests has only user32


@pytest.fixture
def lock_screen(win, screen, monkeypatch):
    """Windows' answer to "is the screen locked?", for a test to set:
    lock_screen.on. With it both questions are replaced: the other one is
    `screen`. lock_screen.asked counts how often the app asked."""
    lock_screen = types.SimpleNamespace(on=False, asked=0)

    def screen_is_locked():
        lock_screen.asked += 1
        return lock_screen.on

    monkeypatch.setattr(win, "screen_is_locked", screen_is_locked)
    return lock_screen


def test_a_locked_screen_hides_the_window_once_and_stops_the_ticks_and_one_tick_brings_it_back(win, real, lock_screen):
    def during():
        tk = win.tkinter
        tk.wait(2500)
        lock_screen.on = True
        tk.wait(499)
        assert hidden_and_shown(win) == (0, 1) and due(win, "tick") == [3000]
        tk.wait(1)  # seen within a second, and the tick due with that look is taken back
        assert hidden_and_shown(win) == (1, 1) and due(win, "tick") == []
        tk.wait(60000)  # however long it lasts
        assert hidden_and_shown(win) == (1, 1) and due(win, "tick") == []
        assert real.ticks == [at(ms) for ms in range(100, 3000, 100)]

        lock_screen.on = False
        tk.wait(999)
        assert hidden_and_shown(win) == (1, 1) and len(real.ticks) == 29
        tk.wait(1)
        # One tick, which puts the cat where it is, then the show, and one timer again.
        assert real.ticks[29:] == [at(64000)] and names_in(win)[-2:] == ["Tk.geometry", "Tk.deiconify"]
        assert hidden_and_shown(win) == (1, 2) and due(win, "tick") == [64100] and len(win.tkinter.waiting) == 2
        tk.wait(1000)
        assert len(real.ticks) == 40 and due(win, "tick") == [65100] and hidden_and_shown(win) == (1, 2)

    assert run(win, during) == 0


@pytest.mark.parametrize("first, then", [("locked", "full"), ("full", "locked")])
def test_from_locked_straight_to_full_screen_or_back_is_no_change_and_the_cat_stays_away(
    win, real, screen, lock_screen, first, then
):
    def say(what, yes):
        setattr(*{"locked": (lock_screen, "on"), "full": (screen, "full")}[what], yes)

    def during():
        tk = win.tkinter
        say(first, True)
        tk.wait(1000)
        assert hidden_and_shown(win) == (1, 1)
        say(then, True)  # both for a while
        tk.wait(3000)
        say(first, False)  # and only the other one from here
        tk.wait(3000)
        assert hidden_and_shown(win) == (1, 1) and len(real.ticks) == 9 and due(win, "tick") == []
        say(then, False)
        tk.wait(1000)
        assert hidden_and_shown(win) == (1, 2) and real.ticks[9:] == [at(8000)] and due(win, "tick") == [8100]

    assert run(win, during) == 0


def test_a_stop_file_is_obeyed_while_the_screen_is_locked_with_the_one_save(win, real, locks, lock_screen, tmp_path):
    path, stop = tmp_path / "state.json", tmp_path / "cat.stop"

    def during():
        lock_screen.on = True
        win.tkinter.wait(2500)
        assert hidden_and_shown(win) == (1, 1)
        stop.write_text("")
        win.tkinter.wait(60000)

    assert run(win, during, path=path, ends=True) == 0
    names = names_in(win)
    assert names[-4:-2] == ["Tk.quit", "store.save"] and names.count("store.save") == 1
    assert saved_at(path) == "2026-11-28T12:00:03" and not stop.exists() and let_go_last(win, locks, tmp_path)
    assert hidden_and_shown(win) == (1, 1) and len(real.ticks) == 9


def test_a_cat_locked_away_for_ten_minutes_has_rested_and_has_not_walked_ten_minutes_worth(
    win, real, lock_screen, tmp_path
):
    path = tmp_path / "state.json"
    store.save(path, store.State(energy=85.0), NOON)  # too rested to nap by day, with room left to rest

    def during():
        tk, cat = win.tkinter, real.loop.cat
        lock_screen.on = True
        tk.wait(1000)
        tired, x = cat.energy, cat.x
        assert tired < 85 and len(real.ticks) == 9
        tk.wait(600000)
        assert (cat.energy, cat.x, len(real.ticks)) == (tired, x, 9)

        lock_screen.on = False
        tk.wait(1000)
        assert real.ticks[9:] == [at(602000)] and cat.energy > 99 > tired
        assert abs(cat.x - x) <= 6  # one tick's walk at the most: 60 a second
        assert place(win) == f"+{round(cat.x)}+{round(1040 - cat.y - SIDE)}" and hidden_and_shown(win) == (1, 2)

    assert run(win, during, path=path) == 0


def test_a_held_cat_stays_while_the_screen_is_locked_and_goes_once_it_is_put_down(win, real, lock_screen):
    def during():
        tk, cat = win.tkinter, real.loop.cat
        cat.pick_up()
        lock_screen.on = True
        tk.wait(3300)
        assert cat.held and hidden_and_shown(win) == (0, 1) and len(real.ticks) == 33
        cat.drop(cat.x, 0)
        tk.wait(700)
        assert hidden_and_shown(win) == (1, 1) and due(win, "tick") == []

    assert run(win, during) == 0


def test_with_no_lock_and_no_full_screen_ever_both_are_asked_every_second_and_nothing_is_hidden(
    win, real, screen, lock_screen
):
    def during():
        win.tkinter.wait(60000)
        assert hidden_and_shown(win) == (0, 1) and (screen.asked, lock_screen.asked) == (60, 60)
        assert len(real.ticks) == 600

    assert run(win, during) == 0


def test_the_real_lock_question_is_the_one_asked_and_says_no_where_there_is_no_shell32(win):
    import deskcat.windows.fullscreen

    assert win.screen_is_locked is deskcat.windows.fullscreen.screen_is_locked
    assert win.screen_is_locked() is False  # the fake Windows of these tests has only user32


# All that is asked of Tk for a dot as it is made, in order: see tests/test_windows_dot.py.
DOT_AS_MADE = [
    "Toplevel",
    "Toplevel.withdraw",
    "Toplevel.overrideredirect",
    "Toplevel.attributes",
    "Toplevel.attributes",
    "Toplevel.configure",
    "Toplevel.geometry",
    "Canvas",
    "Canvas.pack",
    "Canvas.create_oval",
]


def of_the_dot(names):
    return [name for name in names if name.startswith(("Toplevel", "Canvas"))]


def test_the_app_makes_one_dot_on_its_own_root_off_the_screen_before_the_loop_is_made(win, real, monkeypatch):
    make, seen = win.Loop, []

    def loop(window, *rest):
        seen.append((names_in(win), window))  # what was asked of Tk by the time the loop is made
        return make(window, *rest)

    monkeypatch.setattr(win, "Loop", loop)
    assert run(win) == 0
    ((before_the_loop, window),) = seen
    assert of_the_dot(before_the_loop) == DOT_AS_MADE and DOT_AS_MADE[1] == "Toplevel.withdraw"
    # One, and on the one root there is: the cat's window's. No second Tk is made for it.
    assert said(win, "Toplevel") == [((win.tkinter.tk,), {})] and names_in(win).count("Tk") == 1
    assert win.tk_root(window) is win.tkinter.tk
    # After the cat's window is whole and before it is shown: the loop's start shows it.
    assert "Tk.deiconify" not in before_the_loop and before_the_loop.index("Toplevel") > before_the_loop.index("Tk")


def test_the_dot_is_never_shown_started_or_moved_through_a_whole_run(win, real, screen, saves, tmp_path):
    def during():
        tk = win.tkinter
        tk.wait(2500)  # ticks, and two looks at the work area
        screen.full = True
        tk.wait(2000)  # a cat that is away
        assert hidden_and_shown(win) == (1, 1)
        screen.full = False
        tk.wait(2000)  # and back
        assert hidden_and_shown(win) == (1, 2) and len(real.ticks) > 30

    assert run(win, during, path=tmp_path / "state.json") == 0
    names = names_in(win)
    assert names[-2:] == ["store.save", "Tk.destroy"]
    # Nothing was asked of the dot after it was made, at the end either: the root takes it along.
    assert of_the_dot(names) == DOT_AS_MADE
    # Said by name too: what the next steps will add is not here yet.
    assert not {"Toplevel.deiconify", "Toplevel.after", "Toplevel.after_cancel", "Toplevel.winfo_pointerxy"} & set(names)
    assert said(win, "Toplevel.geometry") == [(("14x14",), {})]  # its size, and never a place


@pytest.mark.parametrize("what", ["the cat's window", "the dot"])
def test_an_error_out_of_making_the_dot_comes_out_as_one_out_of_making_the_window_does(
    win, loops, locks, monkeypatch, tmp_path, what
):
    def refused(*ignored, **options):
        raise win.tkinter.TclError("no display")

    if what == "the dot":
        monkeypatch.setattr(win.tkinter, "Toplevel", refused)
    else:
        monkeypatch.setattr(win, "CatWindow", refused)
    with pytest.raises(win.tkinter.TclError, match="no display"):
        win.run(path=tmp_path / "state.json", clock=lambda: NOON)
    # No loop was made: nothing was started, so nothing is saved.
    names = names_in(win)
    assert loops.made == [] and "store.save" not in names and not (tmp_path / "state.json").exists()
    assert not {"Tk.mainloop", "Tk.deiconify", "Tk.after", "Tk.protocol", "Tk.quit"} & set(names) and win.handlers == {}
    # And the lock is let go, last of all.
    (lock,) = locks
    assert lock.closed and names[-1] == "lock.close" and lock.closed_at_delete == [True]
    assert not (tmp_path / "cat.lock").exists()


def test_the_dot_the_app_makes_is_the_real_one_and_no_other_test_sees_it_afterwards():
    with loaded_app() as module:
        dot = sys.modules[DOT_MODULE]
        assert module.Dot is dot.Dot and dot.Dot.__module__ == DOT_MODULE
        assert dot.__file__ == str(PROJECT_ROOT / "deskcat" / "windows" / "dot.py")
        # Bound to the same fake as the window and the menu, which has what a dot is made of.
        assert dot.tkinter is sys.modules["tkinter"] is sys.modules["deskcat.windows.window"].tkinter
        assert dot.tkinter.Toplevel and dot.tkinter.Canvas
    assert DOT_MODULE not in sys.modules and not hasattr(deskcat.windows, "dot")


# What is asked of Tk for a dot that comes out: its start, which is one step of following (where the
# pointer is, the place, the next step), and then its showing.
DOT_OUT = ["Toplevel.winfo_pointerxy", "Toplevel.geometry", "Toplevel.after", "Toplevel.deiconify"]
# And for one that is taken back: hidden, and then stopped.
DOT_BACK = ["Toplevel.withdraw", "Toplevel.after_cancel"]


def dot_since_made(win):
    """What was asked of Tk for the dot after it was made, in order."""
    names = of_the_dot(names_in(win))
    assert names[: len(DOT_AS_MADE)] == DOT_AS_MADE
    return names[len(DOT_AS_MADE) :]


def test_a_chase_brings_the_dot_out_with_the_next_tick_and_its_stop_takes_it_back_each_once(win, real):
    def during():
        tk = win.tkinter
        tk.toplevel.pointer = (700, 400)
        tk.wait(250)
        real.loop.chase(True)  # between two ticks
        assert real.loop.chasing and dot_since_made(win) == []  # nothing at once: the next tick's
        before = len(tk.log)
        tk.wait(50)
        # After the driver's tick, which has put the cat's window, and last of all: started, and then shown.
        tick = [name for name, _, _ in tk.log[before:]]
        assert tick[0] == "Tk.after" and "Tk.geometry" in tick[:-4] and tick[-4:] == DOT_OUT == dot_since_made(win)
        assert said(win, "Toplevel.geometry")[-1] == (("+686+386",), {})  # at the pointer before it is seen
        tk.wait(5000)
        assert real.loop.chasing and dot_since_made(win) == DOT_OUT  # 50 more ticks ask nothing of it

        real.loop.chase(False)
        assert dot_since_made(win) == DOT_OUT  # nothing at once here either
        tk.wait(100)
        assert dot_since_made(win) == DOT_OUT + DOT_BACK  # hidden, and then stopped
        assert said(win, "Toplevel.after_cancel") == [(("after#1",), {})]  # the step that was waiting
        tk.wait(2000)
        assert dot_since_made(win) == DOT_OUT + DOT_BACK

        tk.toplevel.pointer = (90, 80)
        real.loop.chase(True)  # a second chase: out again, at where the pointer is now
        tk.wait(100)
        assert dot_since_made(win) == DOT_OUT + DOT_BACK + DOT_OUT
        assert said(win, "Toplevel.geometry")[-1] == (("+76+66",), {})

    assert run(win, during) == 0


def test_a_chase_that_ends_by_itself_takes_the_dot_back_in_the_very_tick_that_ends_it(win, real):
    def during():
        tk = win.tkinter
        tk.wait(250)
        real.loop.chase(True)
        tk.wait(59000)
        assert real.loop.chasing and dot_since_made(win) == DOT_OUT
        while real.loop.chasing:
            assert dot_since_made(win) == DOT_OUT and tk.ms < 62000
            tk.wait(50)
        assert abs(tk.ms - 250 - 60000) <= 100  # its minute, which is the brain's, to a tick
        assert dot_since_made(win) == DOT_OUT + DOT_BACK
        tk.wait(2000)
        assert dot_since_made(win) == DOT_OUT + DOT_BACK

    assert run(win, during) == 0


def test_the_dot_goes_by_the_loops_word_alone_asked_once_a_tick_after_the_drivers_tick(win, loops, monkeypatch):
    word = [False]

    def chasing(self):
        self.calls.append(("chasing",))
        return word[0]

    monkeypatch.setattr(loops, "chasing", property(chasing))

    def during():
        tk, loop = win.tkinter, loops.made[0]
        tk.wait(300)
        assert [call[0] for call in loop.calls] == ["start", "rate", *["tick", "rate", "chasing"] * 3]
        assert dot_since_made(win) == []
        word[0] = True
        tk.wait(100)
        assert dot_since_made(win) == DOT_OUT
        tk.wait(1000)
        assert dot_since_made(win) == DOT_OUT
        word[0] = False
        tk.wait(100)
        assert dot_since_made(win) == DOT_OUT + DOT_BACK
        tk.wait(1000)
        assert dot_since_made(win) == DOT_OUT + DOT_BACK
        # A word that changes during the loop's tick counts in that very tick.
        loops.does["tick"] = lambda: word.__setitem__(0, True)
        tk.wait(100)
        assert dot_since_made(win) == DOT_OUT + DOT_BACK + DOT_OUT
        assert [call[0] for call in loop.calls[2:]] == ["tick", "rate", "chasing"] * 26

    assert run(win, during) == 0


@pytest.mark.parametrize("refuses, ends", [("deiconify", "12:00:01.100000"), ("withdraw", "12:00:02.100000")])
def test_an_error_out_of_the_dot_is_shown_stays_out_of_tk_saves_once_and_ends_with_code_1(
    win, real, saves, monkeypatch, capsys, tmp_path, refuses, ends
):
    path = tmp_path / "state.json"

    def during():
        tk = win.tkinter
        # The dot's window, when it is shown or when it is hidden. The fake has neither by name.
        monkeypatch.setattr(tk.Toplevel, refuses, broken, raising=False)
        tk.wait(1000)
        real.loop.chase(True)
        tk.wait(1000)
        real.loop.chase(False)
        tk.wait(60000)
        raise AssertionError("the main loop went on after the error")

    # Nothing went back into Tk: the fake's wait() would have said so.
    assert run(win, during, path=path, ends=True) == 1
    names = names_in(win)
    assert names[-3:] == ["Tk.quit", "store.save", "Tk.destroy"] and names.count("store.save") == 1
    assert saved_at(path) == f"2026-11-28T{ends}"
    shown_error = capsys.readouterr().err
    assert shown_error.startswith("Traceback")
    assert shown_error.count("RuntimeError: something of the app's own is broken") == 1


@pytest.mark.parametrize("away", ["full", "locked"])
def test_a_chasing_cat_that_is_sent_away_takes_its_dot_along_once_and_the_dot_is_out_again_as_it_comes_back(
    win, real, screen, lock_screen, away
):
    def say(yes):
        setattr(*{"locked": (lock_screen, "on"), "full": (screen, "full")}[away], yes)

    def during():
        tk = win.tkinter
        tk.wait(250)
        real.loop.chase(True)
        tk.wait(1250)
        assert dot_since_made(win) == DOT_OUT and hidden_and_shown(win) == (0, 1)
        say(True)
        tk.wait(499)
        assert dot_since_made(win) == DOT_OUT
        tk.wait(1)
        # With the look that hides the cat, after the cat's own window and tick: hidden, and then stopped.
        assert names_in(win)[-4:] == ["Tk.withdraw", "Tk.after_cancel", *DOT_BACK] and hidden_and_shown(win) == (1, 1)
        assert said(win, "Toplevel.after_cancel") == [(("after#1",), {})]  # the step that was waiting
        tk.wait(600000)  # however long it lasts: nothing more is asked of the dot
        assert dot_since_made(win) == DOT_OUT + DOT_BACK and hidden_and_shown(win) == (1, 1)
        assert real.loop.chasing and len(real.ticks) == 19  # the chase is the loop's: no tick, and its minute stands still

        tk.toplevel.pointer = (90, 80)
        say(False)
        tk.wait(1000)
        # The one tick that brings the cat back finds the chase: started, then shown, and then the cat is seen.
        assert names_in(win)[-5:] == [*DOT_OUT, "Tk.deiconify"] and hidden_and_shown(win) == (1, 2)
        assert dot_since_made(win) == DOT_OUT + DOT_BACK + DOT_OUT
        assert said(win, "Toplevel.geometry")[-1] == (("+76+66",), {})  # at where the pointer is now
        tk.wait(1000)
        assert real.loop.chasing and dot_since_made(win) == DOT_OUT + DOT_BACK + DOT_OUT

        say(True)  # and again: a dot that came back out goes along too
        tk.wait(1000)
        assert dot_since_made(win) == DOT_OUT + DOT_BACK + DOT_OUT + DOT_BACK and hidden_and_shown(win) == (2, 2)

    assert run(win, during) == 0


def test_a_cat_that_does_not_chase_goes_and_comes_back_with_nothing_asked_of_the_dot(win, real, screen):
    def during():
        tk = win.tkinter
        screen.full = True
        tk.wait(1000)
        screen.full = False
        tk.wait(1000)
        assert hidden_and_shown(win) == (1, 2) and dot_since_made(win) == []  # never chased

        real.loop.chase(True)
        tk.wait(500)
        screen.full = True
        tk.wait(1000)
        assert hidden_and_shown(win) == (2, 2) and dot_since_made(win) == DOT_OUT + DOT_BACK
        real.loop.chase(False)  # over while the cat is away: the dot stays away as the cat comes back
        screen.full = False
        tk.wait(3000)
        assert hidden_and_shown(win) == (2, 3) and dot_since_made(win) == DOT_OUT + DOT_BACK

    assert run(win, during) == 0


def test_a_held_cat_that_is_not_sent_away_keeps_its_dot_until_it_is_put_down(win, loops, screen, monkeypatch):
    # The loop's word alone: a real cat's chase ends as it is picked up, and its dot goes with the next tick.
    monkeypatch.setattr(loops, "chasing", True)

    def during():
        tk, loop = win.tkinter, loops.made[0]
        loop.cat = types.SimpleNamespace(held=True)
        screen.full = True
        tk.wait(3500)
        assert hidden_and_shown(win)[0] == 0 and len(calls(loop, "tick")) == 35
        assert screen.asked == 3 and dot_since_made(win) == DOT_OUT  # out, and left out by three looks
        loop.cat.held = False
        tk.wait(500)  # the first look after it was put down
        assert hidden_and_shown(win)[0] == 1 and dot_since_made(win) == DOT_OUT + DOT_BACK

    assert run(win, during) == 0


@pytest.mark.parametrize("refuses", ["withdraw", "after_cancel"])
def test_an_error_out_of_the_dot_as_the_cat_is_sent_away_is_shown_stays_out_of_tk_and_ends_with_code_1(
    win, real, screen, saves, monkeypatch, capsys, tmp_path, refuses
):
    path = tmp_path / "state.json"

    def during():
        tk = win.tkinter
        tk.wait(250)
        real.loop.chase(True)
        tk.wait(250)
        assert dot_since_made(win) == DOT_OUT
        # The dot's window, when it is hidden or when its step is taken back.
        monkeypatch.setattr(tk.Toplevel, refuses, broken, raising=False)
        screen.full = True
        tk.wait(60000)
        raise AssertionError("the main loop went on after the error")

    # Nothing went back into Tk: the fake's wait() would have said so.
    assert run(win, during, path=path, ends=True) == 1
    names = names_in(win)
    assert names[-3:] == ["Tk.quit", "store.save", "Tk.destroy"] and names.count("store.save") == 1
    assert saved_at(path) == "2026-11-28T12:00:01"  # the look that hides the cat
    shown_error = capsys.readouterr().err
    assert shown_error.startswith("Traceback")
    assert shown_error.count("RuntimeError: something of the app's own is broken") == 1


def asked(win):
    """For each name window so far: (the text it opened with, what it was over)."""
    return [(text, parent) for _, _, text, parent in win.tkinter.simpledialog.log]


def test_name_from_the_opened_menu_asks_over_the_root_renames_the_real_cat_and_saves_at_once(win, real, tmp_path):
    path = tmp_path / "state.json"

    def during():
        win.tkinter.wait(5000)
        assert real.loop.name == "Mochi" and not path.exists()
        win.tkinter.simpledialog.answers[:] = ["  Momo "]
        pick(win, real, "Name...")
        assert asked(win) == [("Mochi", win.tkinter.tk)]  # one window, with the name the cat had
        # Kept as the store's rule makes it, and in the file before any quit.
        assert real.loop.name == "Momo" and json.loads(path.read_text())["name"] == "Momo"
        assert saved_at(path) == "2026-11-28T12:00:05"

    assert run(win, during, path=path) == 0


def test_cancel_in_the_name_window_changes_nothing_and_saves_nothing(win, real, tmp_path):
    path = tmp_path / "state.json"

    def during():
        win.tkinter.simpledialog.answers[:] = [None]
        pick(win, real, "Name...")
        # It was asked: nothing that gives None by itself stands in for the window.
        assert asked(win) == [("Mochi", win.tkinter.tk)] and win.tkinter.simpledialog.answers == []
        assert real.loop.name == "Mochi" and not path.exists()

    assert run(win, during, path=path) == 0


def test_the_cat_ticks_on_under_an_open_name_window_and_the_name_is_saved_once_when_it_was_given(
    win, real, saves, tmp_path
):
    path, under = tmp_path / "state.json", []

    def typed_three_seconds_later():
        # Tk is believed to go on running its timers under its own window:
        # the ticks come in while the driver's choose is still asking.
        win.tkinter.wait(3000)
        under.append((len(real.ticks), due(win, "watch"), real.loop.name, path.exists()))
        return "Momo"

    def during():
        win.tkinter.wait(2000)
        win.tkinter.simpledialog.answers[:] = [typed_three_seconds_later]
        pick(win, real, "Name...")
        # Thirty ticks and three looks at the work area under the window, and nothing renamed or saved yet.
        assert under == [(50, [6000], "Mochi", False)] and real.ticks[-1] == at(5000)
        assert real.loop.name == "Momo" and json.loads(path.read_text())["name"] == "Momo"
        # Once, with the time at which the name was given and not the one at which the menu opened.
        assert saved_at(path) == "2026-11-28T12:00:05" and names_in(win).count("store.save") == 1
        assert due(win, "tick") == [5100]  # still the one timer
        win.tkinter.wait(1000)
        assert len(real.ticks) == 60 and due(win, "tick") == [6100]

    assert run(win, during, path=path) == 0


def test_a_right_click_on_the_real_cat_opens_the_menu_there_with_the_seven_entries_and_lets_the_mouse_go(win, real):
    def during():
        tk_menu = real.menu.menu
        assert tk_menu.parent is win.tkinter.tk and tk_menu.shown == []  # on the root, and shut until asked for
        win.tkinter.wait(100)
        (left, top), (x, y) = corner(win), on_the_cat(win)
        mouse(win, "<Button-3>", x, y)
        # Where the click was on the screen, not in the window.
        assert tk_menu.shown == [(x, y, WITH_SWITCH), "let go"] and (x, y) != (x - left, y - top)
        assert not real.loop.cat.held and real.ticks == [at(100)]  # and the cat itself heard nothing of it

    run(win, during)


def test_sleep_from_the_opened_menu_puts_the_real_cat_to_sleep_and_the_tick_goes_to_one_a_second(win, real):
    def during():
        cat = real.loop.cat
        win.tkinter.wait(100)
        assert not cat.asleep and due(win, "tick") == [200]
        pick(win, real, "Sleep")
        assert cat.asleep and due(win, "tick") == [1100]  # at once: no tick came in between
        assert rows_of(shown(win)) == painted(cat.frame) and real.ticks == [at(100)]

    run(win, during)


def laser_tick(win, real):
    """The user right-clicks the cat: the tick that "Laser dot", fourth in the menu, shows as it opens."""
    mouse(win, "<Button-3>", *on_the_cat(win))
    assert real.menu.menu.shown[-2][2][3] == ("Laser dot", "normal")
    return ticks(real.menu)[3]


def test_laser_dot_from_the_opened_menu_sends_the_real_cat_chasing_and_the_next_tick_brings_the_dot_out(win, real):
    def during():
        tk = win.tkinter
        tk.wait(250)
        assert laser_tick(win, real) is False
        pick(win, real, "Laser dot")  # the click and the choice, as Tk makes them
        assert real.loop.chasing and dot_since_made(win) == []  # at once, and nothing of the dot yet: the next tick's
        tk.wait(50)
        assert dot_since_made(win) == DOT_OUT  # started, and then shown
        tk.wait(2000)
        assert laser_tick(win, real) is True and real.loop.chasing  # opened again: the tick, and the chase goes on

        pick(win, real, "Laser dot")  # chosen again: the other way
        assert not real.loop.chasing and dot_since_made(win) == DOT_OUT
        tk.wait(100)
        assert dot_since_made(win) == DOT_OUT + DOT_BACK  # hidden, and then stopped
        assert laser_tick(win, real) is False
        tk.wait(1000)
        assert not real.loop.chasing and dot_since_made(win) == DOT_OUT + DOT_BACK

    assert run(win, during) == 0


def test_a_chase_chosen_from_the_menu_and_left_to_itself_ends_after_its_minute_with_the_dot_back_and_no_tick(win, real):
    def during():
        tk = win.tkinter
        tk.wait(250)
        pick(win, real, "Laser dot")
        tk.wait(59000)
        assert real.loop.chasing and dot_since_made(win) == DOT_OUT and laser_tick(win, real) is True
        while real.loop.chasing:
            assert dot_since_made(win) == DOT_OUT and tk.ms < 62000
            tk.wait(50)
        assert abs(tk.ms - 250 - 60000) <= 100  # its minute, to a tick
        assert dot_since_made(win) == DOT_OUT + DOT_BACK and laser_tick(win, real) is False

    assert run(win, during) == 0


def test_quit_from_the_opened_menu_ends_the_main_loop_and_the_one_save_comes_after_it(win, real, saves, tmp_path):
    path = tmp_path / "state.json"

    def during():
        win.tkinter.wait(5000)
        pick(win, real, "Quit")
        assert names_in(win)[-1] == "Tk.quit" and not path.exists()
        win.tkinter.wait(60000)
        raise AssertionError("the main loop went on after quit")

    assert run(win, during, path=path, ends=True) == 0
    names = names_in(win)
    assert names[-3:] == ["Tk.quit", "store.save", "Tk.destroy"] and names.count("store.save") == 1
    assert saved_at(path) == "2026-11-28T12:00:05" and len(real.ticks) == 50


def test_the_switch_the_app_names_is_the_one_from_startup_and_the_tests_get_a_fake_made_once(win):
    assert win.real_switch is startup.LoginSwitch
    assert win.LoginSwitch is not startup.LoginSwitch and win.LoginSwitch.made == []
    run(win)
    # One switch for the menu, and a switch: not the class itself.
    assert [type(switch) for switch in win.LoginSwitch.made] == [win.LoginSwitch]


@pytest.mark.parametrize("starts", [True, False])
@pytest.mark.parametrize("available, state", [(True, "normal"), (False, "disabled")])
def test_the_opened_menu_holds_start_at_login_before_quit_with_the_tick_and_the_state_the_switch_says(
    win, real, starts, available, state
):
    win.LoginSwitch.stands, win.LoginSwitch.reachable = starts, available

    def during():
        x, y = on_the_cat(win)
        mouse(win, "<Button-3>", x, y)
        held = [*AS_MADE[:3], ("Laser dot", "normal"), AS_MADE[3], ("Start at login", state), AS_MADE[-1]]
        assert real.menu.menu.shown == [(x, y, held), "let go"]
        # "Laser dot" is a switch that is off; greyed out, Start at login still shows its tick.
        assert ticks(real.menu) == [None, None, None, False, None, starts, None]

    run(win, during)


def test_a_choice_of_start_at_login_turns_the_switch_once_the_other_way_and_the_next_opening_shows_it(
    win, real, tmp_path
):
    path = tmp_path / "state.json"

    def during():
        switch, (x, y) = win.LoginSwitch, on_the_cat(win)
        pick(win, real, "Start at login")  # the click and the choice, as Tk makes them
        assert switch.turned == [True]
        mouse(win, "<Button-3>", x, y)
        assert ticks(real.menu)[-2] is True
        pick(win, real, "Start at login")
        assert switch.turned == [True, False]
        mouse(win, "<Button-3>", x, y)
        assert ticks(real.menu)[-2] is False
        # The one switch all along, and nothing of the cat's is saved for it.
        assert len(switch.made) == 1 and not path.exists()

    assert run(win, during, path=path) == 0


@pytest.mark.parametrize("asked", ["starts", "available"])
def test_a_switch_that_cannot_be_asked_as_the_menu_opens_is_shown_and_the_menu_opens_as_it_was_and_the_cat_stays(
    win, real, capsys, tmp_path, asked
):
    path = tmp_path / "state.json"

    def during():
        win.LoginSwitch.fails[asked] = RuntimeError("the switch is broken")
        x, y = on_the_cat(win)
        mouse(win, "<Button-3>", x, y)  # as Tk calls the label's binding: an error out of it would be in Tk
        # The menu's own rule (CatMenu.popup): it opens as it was, here as it was made.
        assert real.menu.menu.shown == [(x, y, WITH_SWITCH), "let go"] and ticks(real.menu)[-2] is False
        assert "Tk.quit" not in names_in(win) and not path.exists()
        win.tkinter.wait(1000)
        assert len(real.ticks) == 10  # the cat goes on

    assert run(win, during, path=path) == 0
    assert capsys.readouterr().err.count("RuntimeError: the switch is broken") == 1


@pytest.mark.parametrize("asked", ["starts", "set"])
def test_an_error_from_the_switch_at_a_choice_stays_out_of_tk_is_shown_saves_and_ends_the_process_with_code_1(
    win, real, saves, monkeypatch, capsys, tmp_path, asked
):
    path = tmp_path / "state.json"

    def gone(code):
        # The driver's rule for an error in a choice. The process would be
        # gone here; the test goes on, to look at what came before.
        win.tkinter.log.append(("os._exit", (code,), {}))

    def during():
        win.tkinter.wait(2000)
        switch, (x, y) = win.LoginSwitch, on_the_cat(win)
        mouse(win, "<Button-3>", x, y)  # opened while the switch still answers
        (command,) = [command for label, _, command in real.menu.menu.items if label == "Start at login"]
        switch.fails[asked] = RuntimeError("the switch is broken")
        command()  # as Tk calls the item: an error out of it would be in Tk
        assert names_in(win)[-2:] == ["store.save", "os._exit"] and said(win, "os._exit") == [((1,), {})]
        assert names_in(win).count("store.save") == 1 and saved_at(path) == "2026-11-28T12:00:02"
        assert switch.turned == ([True] if asked == "set" else [])

    monkeypatch.setattr(os, "_exit", gone)
    run(win, during, path=path)
    assert capsys.readouterr().err.count("RuntimeError: the switch is broken") == 1


def test_no_registry_is_reached_by_an_app_whose_menu_is_opened_and_whose_switch_is_turned(win, real, monkeypatch):
    reached = []

    class Trap(types.ModuleType):
        def __getattr__(self, name):
            # Written down too: an error may be caught and only shown.
            reached.append(name)
            raise AssertionError(f"an app under test reached the registry: winreg.{name}")

    monkeypatch.setitem(sys.modules, "winreg", Trap("winreg"))

    def during():
        pick(win, real, "Start at login")
        pick(win, real, "Start at login")

    run(win, during)
    assert reached == [] and win.LoginSwitch.turned == [True, False]


def test_a_drag_picks_the_real_cat_up_and_drops_it_and_the_window_follows_between_two_ticks(win, real):
    def during():
        cat = real.loop.cat
        win.tkinter.wait(100)
        (left, top), (x, y) = corner(win), on_the_cat(win)
        mouse(win, "<ButtonPress-1>", x, y)
        mouse(win, "<B1-Motion>", x, y - 4)
        assert cat.held and place(win) == f"+{left}+{top}"  # picked up where it is: no jump
        mouse(win, "<B1-Motion>", x - 100, y - 204)
        # Moved already, and the next tick is still to come.
        assert place(win) == f"+{left - 100}+{top - 200}" and rows_of(shown(win)) == painted(cat.frame)
        assert real.ticks == [at(100)] and due(win, "tick") == [200]
        mouse(win, "<ButtonRelease-1>", x - 100, y - 204)
        assert not cat.held and cat.y == 200

    run(win, during)


def test_a_click_wakes_the_real_cat_and_the_tick_is_back_at_ten_a_second_at_once(win, real):
    def during():
        cat = real.loop.cat
        cat.nap()
        win.tkinter.wait(100)
        assert cat.asleep and due(win, "tick") == [1100]
        x, y = on_the_cat(win)
        mouse(win, "<ButtonPress-1>", x, y)
        mouse(win, "<ButtonRelease-1>", x, y)
        assert not cat.asleep and due(win, "tick") == [200]
        assert rows_of(shown(win)) == painted(cat.frame)  # and is seen awake before that tick

    run(win, during)


def test_main_starts_this_layer_on_windows_the_macos_one_on_a_mac_and_loads_neither_elsewhere(monkeypatch, capsys):
    layers = ("deskcat.windows.app", "deskcat.windows.window", "deskcat.macos.app", "tkinter", "AppKit")
    for name in layers:
        monkeypatch.delitem(sys.modules, name, raising=False)
    for package in (deskcat.windows, deskcat.macos):
        monkeypatch.delattr(package, "app", raising=False)
    monkeypatch.setattr(sys, "platform", "linux")
    assert main() == 0
    assert "no window for this system yet" in capsys.readouterr().out
    assert not set(layers) & set(sys.modules)

    monkeypatch.setitem(sys.modules, "deskcat.windows.app", types.SimpleNamespace(run=lambda: 7))
    monkeypatch.setitem(sys.modules, "deskcat.macos.app", types.SimpleNamespace(run=lambda: 8))
    monkeypatch.setattr(sys, "platform", "win32")
    assert main() == 7
    monkeypatch.setattr(sys, "platform", "darwin")
    assert main() == 8
    assert capsys.readouterr().out == ""


def test_main_names_the_windows_layer_only_inside_its_own_branch():
    tree = ast.parse((PROJECT_ROOT / "deskcat" / "__main__.py").read_text())
    (function,) = [node for node in tree.body if getattr(node, "name", "") == "main"]
    ifs = [node for node in function.body if isinstance(node, ast.If)]
    branches = {ast.unparse(node.test): node for node in ifs}

    def inside(node, kinds):
        return [ast.unparse(part) for part in ast.walk(node) if isinstance(part, kinds)]

    # The branch may do more than these two lines (it says so in plain words
    # when tkinter is missing), but the layer is loaded in it and nowhere else.
    windows = branches["sys.platform == 'win32'"]
    layer = "from deskcat.windows import app"
    assert inside(windows, ast.ImportFrom) == [layer]
    assert [line for line in inside(tree, (ast.Import, ast.ImportFrom)) if "windows" in line] == [layer]
    assert "return app.run()" in inside(windows, ast.Return)
    mac = [ast.unparse(part) for part in branches["sys.platform == 'darwin'"].body]
    assert mac == ["from deskcat.macos import app", "return app.run()"]


def tk_names_used():
    """Every name app.py uses of the Tk root, whether it calls it or hands it
    on, and every import the file has."""
    tree = ast.parse(SOURCE.read_text())
    nodes = list(ast.walk(tree))
    of_root = {node.attr for node in nodes if isinstance(node, ast.Attribute) and ast.unparse(node.value) == "root"}
    imports = [ast.unparse(node) for node in nodes if isinstance(node, (ast.Import, ast.ImportFrom))]
    return sorted(of_root), imports


# The fake has only the methods this file gave it, but under names typed here:
# a misspelt one would be misspelt in both places. See the same check in
# tests/test_windows_window.py for how the real tkinter is asked.
def test_every_tk_name_used_exists_in_the_real_tkinter():
    names, imports = tk_names_used()
    assert names == ["after", "after_cancel", "destroy", "mainloop", "protocol", "quit"]
    # The root is all of Tk the app holds: it comes from the window, once.
    assert not [line for line in imports if "tkinter" in line or "ctypes" in line]
    assert SOURCE.read_text().count("tk_root(") == 1 and "    root = tk_root(window)\n" in SOURCE.read_text()
    assert missing_from_real_tkinter(["Tk"], names) == ""
    assert missing_from_real_tkinter(["Tk"], [*names, "after_cancle", "mainlop"]) == "after_cancle,mainlop"
