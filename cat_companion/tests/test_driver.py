import os
import sys
import types
from datetime import timedelta

import pytest

from deskcat import store
from deskcat.driver import Driver
from deskcat.hand import Hand
from deskcat.menu import ENTRIES, Menu
from deskcat.sprites import ANIMATIONS

from .test_loop import NOON, TAMA, TICK, rgba, shown, started
from .test_menu import MINUTE, Clock, Layer


class Told:
    """Stands in for the loop, the hand, the menu and the window layer's timer
    at once: every call is written into one list, so the order can be read
    off. `fails` maps the name of a call to the error it raises, and `wanted`
    is the rate the loop asks for."""

    def __init__(self):
        self.calls, self.fails, self.wanted = [], {}, 10
        self.entries = ("what", "the", "menu", "holds")

    @property
    def rate(self):
        self.calls.append(("rate",))
        if "rate" in self.fails:
            raise self.fails["rate"]
        return self.wanted

    def __getattr__(self, name):
        def call(*args):
            self.calls.append((name, *args))
            if name in self.fails:
                raise self.fails[name]

        return call


class Exited(BaseException):
    """The process ending, where the real one would. No `except Exception`
    in the driver catches it."""


def exit_instead(code):
    raise Exited(code)


@pytest.fixture(autouse=True)
def no_exit(monkeypatch):
    """No test here can end the test run, and none ends the cat unnoticed."""

    def ended(code):
        raise AssertionError(f"the driver ended the process with code {code}")

    monkeypatch.setattr(os, "_exit", ended)


@pytest.fixture
def exits(monkeypatch, no_exit):
    """The codes the process was ended with. The call comes back, which the
    real one does not, so a test also sees that nothing was raised."""
    codes = []
    monkeypatch.setattr(os, "_exit", codes.append)
    return codes


@pytest.fixture
def path(tmp_path):
    return tmp_path / "data" / "state.json"


def driven():
    told, clock = Told(), Clock()
    return Driver(told, told, told, clock, told.set_timer), told, clock


def real(path, answer=None):
    """A driver over the real loop, hand and menu, on a running Tama."""
    loop, window = started(path, TAMA)
    clock, timers = Clock(), []
    layer = Layer(answer, clock)
    driver = Driver(loop, Hand(loop.cat), Menu(loop, layer.ask_name, layer.end), clock, timers.append)
    return types.SimpleNamespace(driver=driver, loop=loop, cat=loop.cat, window=window, layer=layer, clock=clock, timers=timers)


def no_screen(*args):
    raise OSError("no screen")


def boom(*args):
    raise ValueError("something is broken")


def test_a_tick_reaches_the_loop_with_the_clocks_time_and_then_the_rate_is_looked_at():
    driver, told, clock = driven()
    driver.tick()
    clock.now += TICK
    driver.tick()
    assert told.calls == [("tick", NOON), ("rate",), ("set_timer", 10), ("tick", NOON + TICK), ("rate",)]


def test_the_timer_is_set_at_the_first_look_and_again_only_when_the_rate_changes():
    driver, told, _ = driven()
    driver.follow_rate()
    driver.follow_rate()
    driver.tick()
    told.wanted = 1  # the cat fell asleep
    driver.tick()
    driver.tick()
    driver.press(1, 2)
    told.wanted = 10
    driver.release(1, 2)
    driver.tick()
    assert [call for call in told.calls if call[0] == "set_timer"] == [("set_timer", 10), ("set_timer", 1), ("set_timer", 10)]


def test_a_nap_slows_the_timer_at_the_next_tick_and_a_click_wakes_the_cat_and_speeds_it_up_at_once(path):
    app = real(path)
    app.driver.follow_rate()
    app.cat.nap()
    app.clock.now += TICK
    app.driver.tick()
    assert app.cat.asleep and app.timers == [10, 1]
    app.driver.press(310, 10)
    app.driver.release(310, 10)
    assert not app.cat.asleep and app.timers == [10, 1, 10]
    assert app.window.calls[-2:] == shown(app.loop)


def test_a_mouse_event_goes_to_the_hand_then_the_window_is_refreshed_then_the_rate_is_looked_at():
    driver, told, clock = driven()
    driver.press(5, 6)
    driver.move(7, 8)
    told.wanted = 1
    driver.release(9, 10)
    assert told.calls == [
        ("press", 5, 6), ("refresh",), ("rate",), ("set_timer", 10),
        ("move", 7, 8), ("refresh",), ("rate",),
        ("release", 9, 10), ("refresh",), ("rate",), ("set_timer", 1),
    ]  # fmt: skip
    assert clock.reads == 0


def test_a_dragged_cat_follows_the_pointer_between_two_ticks_and_no_time_passes(path):
    app = real(path)
    app.driver.press(320, 10)
    app.driver.move(324, 10)
    app.driver.move(400, 200)
    # Held 24 to the right of and 10 above the corner of the cat, which is at (300, 0).
    assert app.cat.held and app.window.calls[-1] == ("move", 376, 190)
    app.driver.release(400, 200)
    assert not app.cat.held and (app.cat.x, app.cat.y) == (376, 190)
    assert app.window.calls[-2:] == shown(app.loop)
    assert app.clock.reads == 0 and app.cat.energy == 40


def test_no_screen_during_a_tick_a_mouse_event_a_screen_change_or_a_menu_choice_stops_nothing():
    driver, told, clock = driven()
    told.fails.update({name: OSError("no screen") for name in ("tick", "refresh", "screen_changed", "choose")})
    told.wanted = 1
    driver.tick()
    told.wanted = 10
    driver.press(1, 2)
    driver.screen_changed()
    told.wanted = 1
    driver.choose("sleep")
    # The rate was still followed, each time.
    assert told.calls == [
        ("tick", NOON), ("rate",), ("set_timer", 1),
        ("press", 1, 2), ("refresh",), ("rate",), ("set_timer", 10),
        ("screen_changed",),
        ("choose", "sleep", clock), ("rate",), ("set_timer", 1),
    ]  # fmt: skip
    told.fails.clear()
    driver.tick()
    assert told.calls[-2:] == [("tick", NOON), ("rate",)]


def test_a_window_with_no_screen_misses_what_happened_and_the_next_tick_shows_it(path):
    app = real(path)
    app.window.move_to = no_screen
    app.driver.tick()
    app.driver.press(310, 10)
    app.driver.screen_changed()
    app.driver.choose("sleep")
    assert app.cat.asleep and app.timers == [10, 1]
    del app.window.move_to
    app.clock.now += TICK
    app.driver.tick()
    assert app.window.calls[-2:] == [("frame", rgba(ANIMATIONS["sleep"].frames[0])), ("move", 300, 0)]


@pytest.mark.parametrize(
    ("broken", "call"),
    [
        ("tick", lambda driver: driver.tick()),
        ("rate", lambda driver: driver.tick()),
        ("set_timer", lambda driver: driver.tick()),
        ("press", lambda driver: driver.press(1, 2)),
        ("move", lambda driver: driver.move(1, 2)),
        ("release", lambda driver: driver.release(1, 2)),
        ("refresh", lambda driver: driver.move(1, 2)),
        ("screen_changed", lambda driver: driver.screen_changed()),
        ("choose", lambda driver: driver.choose("sleep")),
    ],
)
def test_any_other_error_is_shown_and_ends_the_cat_with_a_save_and_code_1_and_raises_nothing(exits, capsys, broken, call):
    driver, told, clock = driven()
    told.fails[broken] = ValueError("something is broken")
    clock.now += MINUTE
    call(driver)
    assert exits == [1]
    assert told.calls[-1] == ("quit", NOON + MINUTE)
    assert capsys.readouterr().err.strip().endswith("ValueError: something is broken")


def test_a_menu_key_that_no_entry_has_is_such_an_error_and_the_real_cat_is_saved(path, exits, capsys):
    app = real(path)
    app.clock.now += MINUTE
    app.driver.choose("nap")
    assert exits == [1]
    assert store.load(path, NOON).saved_at == NOON + MINUTE
    assert capsys.readouterr().err.strip().endswith("ValueError: the menu has no entry 'nap'")


@pytest.mark.parametrize("gone", ["no place to print to", "a place that cannot be printed to", "quit", "clock"])
def test_whatever_goes_wrong_while_ending_the_process_still_ends_with_code_1(monkeypatch, gone):
    driver, told, clock = driven()
    told.fails["tick"] = ValueError("something is broken")
    monkeypatch.setattr(os, "_exit", exit_instead)
    if gone == "no place to print to":
        # Started by pythonw on Windows, a program has no console.
        monkeypatch.setattr(sys, "stderr", None)
    elif gone == "a place that cannot be printed to":
        monkeypatch.setattr(sys, "stderr", types.SimpleNamespace(write=no_screen, flush=no_screen))
    elif gone == "quit":
        told.fails["quit"] = RuntimeError("cannot even save")
    else:
        clock.now = None
        monkeypatch.setattr(Clock, "__call__", boom)
    with pytest.raises(Exited) as ended:
        driver.tick()
    assert ended.value.args == (1,)
    # With only the printing gone, the cat is still saved.
    assert gone in ("quit", "clock") or told.calls[-1] == ("quit", NOON)


def test_a_timer_that_cannot_be_set_at_the_start_is_raised_to_the_window_layer():
    driver, told, _ = driven()
    told.fails["set_timer"] = RuntimeError("no timer")
    with pytest.raises(RuntimeError, match="no timer"):
        driver.follow_rate()
    told.fails.clear()
    driver.follow_rate()
    assert told.calls[-1] == ("set_timer", 10)


def test_a_screen_change_brings_the_real_cat_back_onto_the_screen(path):
    app = real(path)
    app.window.screen = (0, 200, 100)
    app.driver.screen_changed()
    assert app.cat.x == 200 and app.window.calls[-1] == ("move", 200, 0)
    assert app.timers == [] and app.clock.reads == 0


def test_quit_saves_the_cat_with_the_clocks_time_and_a_late_tick_does_no_harm(path):
    app = real(path)
    app.clock.now += MINUTE / 2
    app.driver.quit()
    assert store.load(path, NOON).saved_at == NOON + MINUTE / 2
    saved, calls = path.read_bytes(), list(app.window.calls)
    app.clock.now += TICK
    app.driver.tick()
    assert (path.read_bytes(), app.window.calls) == (saved, calls)


def test_sleep_from_the_menu_naps_the_cat_shows_it_and_slows_the_timer_at_once(path):
    app = real(path)
    app.driver.follow_rate()
    app.driver.choose("sleep")
    assert app.cat.asleep and app.timers == [10, 1]
    assert app.window.calls[-2:] == [("frame", rgba(ANIMATIONS["sleep"].frames[0])), ("move", 300, 0)]
    assert app.layer.calls == [] and app.clock.reads == 0


def test_a_name_from_the_menu_is_saved_with_the_time_it_was_typed_at(path):
    app = real(path, "Momo")
    app.driver.choose("settings")
    assert app.layer.calls == [("ask", "Tama")] and app.loop.name == "Momo"
    loaded = store.load(path, NOON)
    assert (loaded.name, loaded.saved_at) == ("Momo", NOON + MINUTE)
    assert app.timers == [10]


def test_quit_from_the_menu_ends_the_app_and_the_save_is_left_to_the_way_out(path):
    app = real(path)
    before = path.read_bytes()
    app.driver.choose("quit")
    assert app.layer.calls == ["end"] and path.read_bytes() == before


def test_the_menu_gets_the_key_and_the_clock_itself_and_then_the_rate_is_looked_at():
    driver, told, clock = driven()
    driver.choose("settings")
    assert told.calls == [("choose", "settings", clock), ("rate",), ("set_timer", 10)]
    assert clock.reads == 0


def test_what_the_system_hands_to_a_tick_a_screen_change_and_a_quit_is_ignored():
    driver, told, _ = driven()
    driver.tick("the timer")
    driver.screen_changed("a notification")
    driver.quit("an event")
    assert told.calls == [("tick", NOON), ("rate",), ("set_timer", 10), ("screen_changed",), ("quit", NOON)]


def test_the_entries_are_the_menus_each_time_they_are_read(path):
    driver, told, _ = driven()
    assert driver.entries is told.entries
    told.entries = ("other", "entries")
    assert driver.entries == ("other", "entries")
    assert real(path).driver.entries is ENTRIES and told.calls == []
