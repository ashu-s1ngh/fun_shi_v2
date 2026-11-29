import ast
import json
import os
import random
import signal
import subprocess
import sys
import types
from datetime import datetime, timedelta

import pytest

import deskcat.macos
from deskcat import store
from deskcat.__main__ import main

from .conftest import PROJECT_ROOT
from .test_macos_menu import CAT_FACE, FOUR, add_menu_fakes, loaded, opened, pick, status_item
from .test_macos_window import SIDE, Notes, Point, appkit_used_in, fake_appkit, missing_from_real_appkit, mouse, rect, said

SOURCE = PROJECT_ROOT / "deskcat" / "macos" / "app.py"
MODULES = ("AppKit", "deskcat.macos.window", "deskcat.macos.menu", "deskcat.macos.app")
REAL_SAVE = store.DEFAULT_PATH
NOON = datetime(2026, 11, 28, 12, 0, 0)
SCREEN_CHANGED = "NSApplicationDidChangeScreenParametersNotification"
WILL_END = "NSApplicationWillTerminateNotification"


class Exited(BaseException):
    """The process ending, where the real one would: after terminate_ has
    saved. No `except Exception` in the app or the driver catches it."""


class Timer:
    def __init__(self, interval, repeats, block):
        self.interval, self.repeats, self.block = interval, repeats, block
        self.valid, self.mode = True, None

    def invalidate(self):
        self.valid = False

    def fire(self):
        assert self.valid and self.mode, "AppKit does not fire a timer that was stopped or never added"
        self.block(self)


def fake_app_appkit():
    """The window's and the menu's fake AppKit plus an app, timers and
    notifications. `during_run` is what happens while the app runs: the fake
    run() calls it."""
    fake = add_menu_fakes(fake_appkit())
    log, fake.timers, fake.watching = fake.log, [], {}
    fake.during_run = lambda: None

    class App:
        main_menu = None  # as in AppKit: an app has none until it is given one

        def setActivationPolicy_(self, policy):
            log.append(("app.setActivationPolicy_", (policy,)))

        def setMainMenu_(self, menu):
            log.append(("app.setMainMenu_", (menu,)))
            self.main_menu = menu

        def activateIgnoringOtherApps_(self, flag):
            log.append(("app.activateIgnoringOtherApps_", (flag,)))

        def run(self):
            log.append(("app.run", ()))
            fake.during_run()

        def terminate_(self, sender):
            log.append(("app.terminate_", (sender,)))
            fake.watching[WILL_END]("a notification")
            raise Exited(0)

    def shared():
        log.append(("NSApplication.sharedApplication", ()))
        return fake.app

    def timer(interval, repeats, block):
        fake.timers.append(Timer(interval, repeats, block))
        return fake.timers[-1]

    def watch(name, sender, queue, block):
        assert sender is None and queue is None and name not in fake.watching
        fake.watching[name] = block

    fake.app = App()
    fake.NSApplication = types.SimpleNamespace(sharedApplication=shared)
    fake.NSTimer = types.SimpleNamespace(timerWithTimeInterval_repeats_block_=timer)
    run_loop = types.SimpleNamespace(addTimer_forMode_=lambda timer, mode: setattr(timer, "mode", mode))
    fake.NSRunLoop = types.SimpleNamespace(currentRunLoop=lambda: run_loop)
    centre = types.SimpleNamespace(addObserverForName_object_queue_usingBlock_=watch)
    fake.NSNotificationCenter = types.SimpleNamespace(defaultCenter=lambda: centre)
    # The values the real AppKit gives, read from it by hand.
    fake.NSApplicationActivationPolicyAccessory = 1
    fake.NSRunLoopCommonModes = "kCFRunLoopCommonModes"
    fake.NSApplicationDidChangeScreenParametersNotification = SCREEN_CHANGED
    fake.NSApplicationWillTerminateNotification = WILL_END
    return fake


@pytest.fixture
def mac(monkeypatch, tmp_path):
    """deskcat.macos.app bound to the fake AppKit. Under it no test can write
    the real save file, end the test run or change the real signal handlers."""

    def ended(code):
        raise AssertionError(f"the driver ended the process with code {code}")

    saved = REAL_SAVE.stat().st_mtime_ns if REAL_SAVE.exists() else None
    with loaded(fake_app_appkit(), "app") as (module,):
        module.handlers = {}
        monkeypatch.setattr(store, "DEFAULT_PATH", tmp_path / "default" / "state.json")
        monkeypatch.setattr(os, "_exit", ended)
        monkeypatch.setattr(module.signal, "signal", module.handlers.__setitem__)
        yield module
    assert (REAL_SAVE.stat().st_mtime_ns if REAL_SAVE.exists() else None) == saved


class Clock:
    def __init__(self):
        self.now = NOON

    def __call__(self):
        return self.now


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def loops(mac, monkeypatch):
    """Puts a loop that only writes down what it is told in place of the real
    one. Its cat writes into the same list, so the order can be read off."""

    class FakeLoop:
        made, fails, wanted = [], {}, 10

        def __init__(self, window, path, rng):
            self.window, self.path, self.rng, self.calls = window, path, rng, []
            self.cat = Notes()
            self.cat.calls = self.calls
            self.made.append(self)

        @property
        def rate(self):
            self.calls.append(("rate",))
            return self.wanted

        def __getattr__(self, name):
            def call(*args):
                self.calls.append((name, *args))
                if name in self.fails:
                    raise self.fails[name]

            return call

    monkeypatch.setattr(mac, "Loop", FakeLoop)
    return FakeLoop


@pytest.fixture
def real_loops(mac, monkeypatch):
    """The real loop, kept where a test can reach it and its cat."""
    made, real = [], mac.Loop
    monkeypatch.setattr(mac, "Loop", lambda *args: made.append(real(*args)) or made[-1])
    return made


def run(mac, during=lambda: None, **options):
    mac.AppKit.during_run = during
    return mac.run(**options)


def view_of(mac):
    return said(mac, "NSPanel.setContentView_")[0][0]


def solid_spot(view):
    """A spot of the view that is on the cat in the frame now showing."""
    pixel = next(i for i in range(len(view.rgba) // 4) if view.rgba[i * 4 + 3])
    row, column = divmod(pixel, SIDE // 2)
    return (column * 2 + 1, SIDE - row * 2 - 1)


def names_in(mac):
    return [name for name, _ in mac.AppKit.log]


def test_an_accessory_app_is_made_before_the_window_and_everything_is_ready_when_it_runs(mac, clock, tmp_path):
    seen = {}

    def during():
        seen["hand"] = view_of(mac).hand
        seen["timers"] = [(t.interval, t.repeats, t.mode, t.valid) for t in mac.AppKit.timers]
        seen["watching"] = sorted(mac.AppKit.watching)
        seen["signals"] = set(mac.handlers)

    assert run(mac, during, path=tmp_path / "state.json", clock=clock) == 0
    order = [names_in(mac).index(name) for name in (
        "NSApplication.sharedApplication", "app.setActivationPolicy_", "app.setMainMenu_", "NSPanel.alloc",
        "NSPanel.setFrameOrigin_", "NSPanel.orderFrontRegardless", "app.run",
    )]
    assert order == sorted(order)
    assert said(mac, "app.setActivationPolicy_") == [(1,)]
    assert all(hasattr(seen["hand"], name) for name in ("press", "move", "release"))
    assert seen["timers"] == [(0.1, True, "kCFRunLoopCommonModes", True)]
    assert seen["watching"] == [SCREEN_CHANGED, WILL_END]
    assert seen["signals"] == {signal.SIGINT, signal.SIGTERM, signal.SIGHUP}


def test_the_app_holds_a_main_menu_with_the_four_of_the_edit_menu_set_once(mac, clock, tmp_path):
    seen = {}

    def during():
        seen["menu"] = mac.AppKit.app.main_menu

    assert mac.AppKit.app.main_menu is None
    assert run(mac, during, path=tmp_path / "state.json", clock=clock) == 0
    # Held while the app runs, and the one it was given: Cmd-V and its like
    # are looked up in it when the name window is open.
    assert said(mac, "app.setMainMenu_") == [(seen["menu"],)]
    own, edit = seen["menu"].items
    assert (own.title, own.submenu.items, edit.title, edit.submenu.title) == ("", [], "Edit", "Edit")
    four = edit.submenu.items
    assert [(item.title, item.action, item.key) for item in four] == FOUR == list(deskcat.macos.menu.EDIT_ENTRIES)
    assert all(item.target() is None for item in four)  # so the action goes to the name field


def test_the_loop_gets_the_window_the_save_path_and_its_own_random_numbers(mac, loops, clock, tmp_path):
    run(mac, clock=clock)
    mac.AppKit.watching.clear()  # a second start, as in a new process
    run(mac, path=tmp_path / "elsewhere.json", clock=clock)
    first, second = loops.made
    assert first.path == store.DEFAULT_PATH != REAL_SAVE and second.path == tmp_path / "elsewhere.json"
    assert isinstance(first.window, mac.CatWindow) and type(first.rng) is random.Random
    # Started with the clock's time, and saved when the app stops running.
    assert first.calls == [("start", NOON), ("rate",), ("quit", NOON)]
    assert mac.run.__defaults__ == (None, datetime.now)


def test_a_timer_tick_reaches_the_loop_with_the_time_of_the_clock(mac, loops, clock):
    def during():
        for _ in range(3):
            clock.now += timedelta(seconds=0.1)
            mac.AppKit.timers[-1].fire()

    run(mac, during, clock=clock)
    ticks = [call for call in loops.made[0].calls if call[0] == "tick"]
    assert ticks == [("tick", NOON + timedelta(seconds=0.1 * n)) for n in (1, 2, 3)]


def test_the_timer_is_made_again_when_the_rate_changes_and_only_then(mac, loops, clock):
    def during():
        timers = mac.AppKit.timers
        timers[-1].fire()
        assert len(timers) == 1
        loops.wanted = 1  # the cat fell asleep
        timers[-1].fire()
        timers[-1].fire()
        assert [(t.interval, t.mode, t.valid) for t in timers] == [
            (0.1, "kCFRunLoopCommonModes", False),
            (1.0, "kCFRunLoopCommonModes", True),
        ]
        loops.wanted = 10
        timers[-1].fire()
        assert [(t.interval, t.valid) for t in timers] == [(0.1, False), (1.0, False), (0.1, True)]
        assert loops.made[0].calls[-2:] == [("tick", NOON), ("rate",)]

    run(mac, during, clock=clock)


def test_no_screen_at_the_start_says_so_and_returns_1_without_running_the_app(mac, clock, capsys, tmp_path):
    mac.AppKit.screens.attached = []
    assert run(mac, path=tmp_path / "state.json", clock=clock) == 1
    said_so = capsys.readouterr()
    assert said_so.err == "The cat could not start: no screen is attached, so there is nowhere to put the cat.\n"
    assert said_so.out == ""
    assert not {"app.run", "NSPanel.orderFrontRegardless"} & set(names_in(mac))
    assert mac.AppKit.timers == [] and mac.AppKit.watching == {} and mac.handlers == {}
    assert view_of(mac).hand is None and not (tmp_path / "state.json").exists()
    assert view_of(mac).menu() is None and status_item(mac) is None and mac.AppKit.alerts == []


def test_a_screen_change_brings_the_cat_back_onto_the_screen(mac, real_loops, clock, tmp_path):
    def during():
        cat = real_loops[0].cat
        assert cat.x > 500
        mac.AppKit.screen.frame = rect(0, 40, 300, 200)
        mac.AppKit.watching[SCREEN_CHANGED]("a notification")
        assert cat.x == 300 - SIDE
        assert said(mac, "NSPanel.setFrameOrigin_")[-1] == (Point(300 - SIDE, 40),)

    run(mac, during, path=tmp_path / "state.json", clock=clock)


def test_the_app_ending_saves_the_cat(mac, real_loops, clock):
    def during():
        clock.now += timedelta(seconds=30)
        mac.AppKit.watching[WILL_END]("a notification")
        assert json.loads(store.DEFAULT_PATH.read_text())["saved_at"] == "2026-11-28T12:00:30"
        mac.AppKit.timers[-1].fire()  # a late tick does no harm

    assert not store.DEFAULT_PATH.exists()
    assert run(mac, during, clock=clock) == 0
    assert json.loads(store.DEFAULT_PATH.read_text())["saved_at"] == "2026-11-28T12:00:30"


@pytest.mark.parametrize("number", [signal.SIGINT, signal.SIGTERM, signal.SIGHUP])
def test_ctrl_c_and_the_other_ways_to_end_it_from_outside_save_first(mac, clock, tmp_path, number):
    path = tmp_path / "state.json"

    def during():
        clock.now += timedelta(seconds=5)
        mac.handlers[number](number, None)

    with pytest.raises(Exited) as ended:
        run(mac, during, path=path, clock=clock)
    assert ended.value.args == (0,)
    assert said(mac, "app.terminate_") == [(None,)]
    assert json.loads(path.read_text())["saved_at"] == "2026-11-28T12:00:05"


def test_a_click_wakes_the_real_cat_and_a_drag_moves_the_window_between_ticks(mac, real_loops, clock, tmp_path):
    def during():
        cat, view, timers = real_loops[0].cat, view_of(mac), mac.AppKit.timers
        cat.nap()
        clock.now += timedelta(seconds=0.1)
        timers[-1].fire()
        assert cat.asleep and [t.interval for t in timers] == [0.1, 1.0]

        mouse(mac, view, "mouseDown_", 800, 100, solid_spot(view))
        mouse(mac, view, "mouseUp_", 800, 100)
        assert not cat.asleep and [(t.interval, t.valid) for t in timers][1:] == [(1.0, False), (0.1, True)]

        start = said(mac, "NSPanel.setFrameOrigin_")[-1][0]
        mouse(mac, view, "mouseDown_", 800, 100, solid_spot(view))
        mouse(mac, view, "mouseDragged_", 800, 104)
        mouse(mac, view, "mouseDragged_", 700, 304)
        assert cat.held and said(mac, "NSPanel.setFrameOrigin_")[-1] == (Point(start.x - 100, start.y + 200),)
        mouse(mac, view, "mouseUp_", 700, 304)
        assert not cat.held and cat.y == 200

    run(mac, during, path=tmp_path / "state.json", clock=clock)


def right_click(view):
    """What AppKit is given to open at a right click on the cat."""
    return view.menuForEvent_(types.SimpleNamespace(locationInWindow=lambda: Point(*solid_spot(view))))


def test_one_menu_on_the_cat_and_in_the_menu_bar_reaches_the_real_cat(mac, real_loops, clock, tmp_path):
    path = tmp_path / "state.json"

    def during():
        loop, timers, menu = real_loops[0], mac.AppKit.timers, right_click(view_of(mac))
        item = status_item(mac)
        assert item.menu is menu and item.title == CAT_FACE
        assert [title for title, _ in opened(menu)] == ["Feed", "Play", "Sleep", "Name...", "Quit"]

        pick(menu, "Sleep")
        assert loop.cat.asleep and [(t.interval, t.valid) for t in timers] == [(0.1, False), (1.0, True)]

        mac.AppKit.user = [("Momo", "OK")]
        pick(menu, "Name...")
        assert mac.AppKit.alerts[0].shown == "Mochi" and json.loads(path.read_text())["name"] == "Momo"

        clock.now += timedelta(seconds=9)
        pick(menu, "Quit")

    with pytest.raises(Exited) as ended:
        run(mac, during, path=path, clock=clock)
    assert ended.value.args == (0,) and said(mac, "app.terminate_") == [(None,)]
    assert json.loads(path.read_text())["saved_at"] == "2026-11-28T12:00:09"


def test_quit_from_the_menu_only_asks_the_app_to_end_and_saves_nothing_by_itself(mac, real_loops, clock, tmp_path):
    path = tmp_path / "state.json"

    def during():
        mac.AppKit.watching[WILL_END] = lambda notification: None  # an app that ends without saying so
        pick(status_item(mac).menu, "Quit")

    with pytest.raises(Exited):
        run(mac, during, path=path, clock=clock)
    assert said(mac, "app.terminate_") == [(None,)] and not path.exists()


def test_main_starts_the_macos_layer_on_a_mac_and_loads_it_nowhere_else(monkeypatch, capsys):
    for name in MODULES:
        monkeypatch.delitem(sys.modules, name, raising=False)
    monkeypatch.delattr(deskcat.macos, "app", raising=False)
    monkeypatch.setattr(sys, "platform", "linux")
    assert main() == 0
    assert "no window for this system yet" in capsys.readouterr().out
    assert not set(MODULES) & set(sys.modules)

    monkeypatch.setitem(sys.modules, "deskcat.macos.app", types.SimpleNamespace(run=lambda: 7))
    monkeypatch.setattr(sys, "platform", "darwin")
    assert main() == 7
    assert capsys.readouterr().out == ""


def test_main_names_the_macos_layer_only_inside_the_function():
    tree = ast.parse((PROJECT_ROOT / "deskcat" / "__main__.py").read_text())
    top = [ast.unparse(node) for node in tree.body if isinstance(node, (ast.Import, ast.ImportFrom))]
    assert top == ["import sys", "from deskcat import __version__"]


# What calls are made on in app.py that is plain Python (see appkit_used_in).
PLAIN = {"loop", "window", "driver", "cat_menu"}


# Whether a method takes a Python function where AppKit wants a block.
BLOCK_PROBE = """
import sys, AppKit
for place in sys.argv[1:]:
    owner, method = place.split(".")
    last = getattr(getattr(AppKit, owner), method).__metadata__()["arguments"][-1]
    print(place, last["type"] == b"@?" and len(last["callable"]["arguments"]) == 2)
"""


@pytest.mark.skipif(sys.platform != "darwin", reason="AppKit exists only on macOS")
def test_every_appkit_name_and_method_used_exists_in_the_real_appkit():
    names, methods, plain = appkit_used_in(SOURCE.read_text(), PLAIN)
    assert names == [
        "NSApplication", "NSApplicationActivationPolicyAccessory", "NSApplicationDidChangeScreenParametersNotification",
        "NSApplicationWillTerminateNotification", "NSNotificationCenter", "NSRunLoop", "NSRunLoopCommonModes", "NSTimer",
    ]
    assert methods == [
        "addObserverForName_object_queue_usingBlock_", "addTimer_forMode_", "currentRunLoop", "defaultCenter", "invalidate",
        "run", "setActivationPolicy_", "setMainMenu_", "sharedApplication", "terminate_",
        "timerWithTimeInterval_repeats_block_",
    ]
    assert PLAIN <= plain  # nothing is listed that is not there
    assert missing_from_real_appkit(names, methods) == ""
    assert missing_from_real_appkit([*names, "NSTimre"], [*methods, "terminate"]) == "NSTimre,terminate"

    # Names only, in a child process: no app is made. The block is called
    # with one thing, the timer or the notification (and its own self).
    blocks = ["NSTimer.timerWithTimeInterval_repeats_block_", "NSNotificationCenter.addObserverForName_object_queue_usingBlock_"]
    done = subprocess.run([sys.executable, "-B", "-c", BLOCK_PROBE, *blocks], cwd=PROJECT_ROOT, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    assert done.stdout.split() == [blocks[0], "True", blocks[1], "True"]


def test_a_call_on_anything_not_listed_as_plain_is_asked_of_the_real_appkit():
    source = "import os\nos.getcwd()\nself._loop.tick()\nself._timer.invalidate()\napp.run()\nAppKit.NSTimer.alloc().fire()\nhelper.quit()"
    assert appkit_used_in(source, {"self._loop"}) == (["NSTimer"], ["alloc", "fire", "invalidate", "quit", "run"], {"os", "self._loop"})
