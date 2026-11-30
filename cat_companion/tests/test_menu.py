import random
from datetime import date, timedelta

import pytest

from deskcat import store
from deskcat.loop import Loop
from deskcat.menu import ENTRIES, Entry, Menu
from deskcat.sprites import ANIMATIONS
from deskcat.store import State

from .test_loop import NOON, TAMA, TICK, FakeWindow, facts, rgba, shown, started


MINUTE = timedelta(minutes=1)


class Clock:
    """The time a test says it is, and how often it was asked for."""

    def __init__(self, now=NOON):
        self.now, self.reads = now, 0

    def __call__(self):
        self.reads += 1
        return self.now


class Layer:
    """The two things only a window layer can do, recorded. `answer` is what
    the user types when asked for a name; None is a cancel. With a `clock`,
    the user takes a minute over it."""

    typing = MINUTE

    def __init__(self, answer=None, clock=None):
        self.answer = answer
        self.clock = clock
        self.calls = []

    def ask_name(self, current):
        self.calls.append(("ask", current))
        if self.clock is not None:
            self.clock.now += self.typing
        return self.answer

    def end(self):
        self.calls.append("end")


@pytest.fixture
def path(tmp_path):
    return tmp_path / "data" / "state.json"


def opened(path, answer=None):
    """A menu on a running Tama, with everything around it."""
    loop, window = started(path, TAMA)
    layer = Layer(answer)
    return Menu(loop, layer.ask_name, layer.end), loop, window, layer


def everything(path, loop, window):
    return (path.read_bytes(), list(window.calls), facts(loop), loop.name, loop.rate)


def test_the_entries_are_the_specs_in_order_with_feed_and_play_greyed_out(path):
    assert ENTRIES == (
        Entry("feed", "Feed", False),
        Entry("play", "Play", False),
        Entry("sleep", "Sleep", True),
        Entry("settings", "Name...", True),
        Entry("quit", "Quit", True),
    )
    assert opened(path)[0].entries is ENTRIES


def test_sleep_naps_the_cat_and_shows_it_at_once(path):
    menu, loop, window, layer = opened(path)
    del window.calls[:]
    menu.choose("sleep", Clock(NOON + TICK))
    assert loop.cat.asleep and loop.rate == 1
    assert window.calls == [("frame", rgba(ANIMATIONS["sleep"].frames[0])), ("move", 300, 0)]
    assert layer.calls == [] and loop.cat.energy == 40


def test_sleep_is_ignored_by_a_held_cat_which_is_still_shown(path):
    menu, loop, window, _ = opened(path)
    loop.cat.pick_up()
    menu.choose("sleep", Clock(NOON + TICK))
    assert loop.cat.animation == "dragged" and window.calls[-2:] == shown(loop)


def test_a_window_with_no_screen_is_the_window_layers_to_catch(path):
    def no_screen(x, y):
        raise OSError("no screen")

    menu, loop, window, _ = opened(path)
    window.move_to = no_screen
    with pytest.raises(OSError, match="no screen"):
        menu.choose("sleep", Clock(NOON + TICK))
    assert loop.cat.asleep


def test_settings_asks_with_the_name_it_has_and_keeps_and_saves_the_one_typed(path):
    menu, loop, window, layer = opened(path, "  Momo \n")
    menu.choose("settings", Clock(NOON + TICK))
    assert layer.calls == [("ask", "Tama")] and loop.name == "Momo"
    assert store.load(path, NOON) == State("Momo", 40.0, 300.0, 0.0, date(2026, 1, 2), NOON + TICK, loop.cat.personality)
    assert len(window.calls) == 4


def test_a_new_name_is_saved_with_the_time_it_was_typed_at_not_the_time_the_menu_opened(path):
    menu, loop, window, layer = opened(path, "Momo")
    layer.clock = clock = Clock(NOON + TICK)
    menu.choose("settings", clock)
    assert layer.calls == [("ask", "Tama")]
    assert store.load(path, NOON).saved_at == NOON + TICK + MINUTE
    assert clock.reads == 1


@pytest.mark.parametrize("answer", [None, "", "  \n", "x" * 41])
def test_a_cancel_or_a_name_the_rule_refuses_changes_nothing(path, answer):
    menu, loop, window, layer = opened(path, answer)
    before, rename, offered = everything(path, loop, window), loop.rename, []

    def watched(name, now):
        offered.append(name)
        return rename(name, now)

    loop.rename = watched
    clock = Clock(NOON + TICK)
    menu.choose("settings", clock)
    # The time is asked for a save and for nothing else.
    assert clock.reads == (0 if answer is None else 1)
    assert layer.calls == [("ask", "Tama")]
    assert everything(path, loop, window) == before
    # A cancel is not a name: the loop is not even asked.
    assert offered == ([] if answer is None else [answer])


def test_quit_ends_the_app_once_and_does_nothing_else(path):
    menu, loop, window, layer = opened(path)
    before = everything(path, loop, window)
    menu.choose("quit", Clock(NOON + TICK))
    assert layer.calls == ["end"]
    assert everything(path, loop, window) == before


@pytest.mark.parametrize("key", ["feed", "play"])
def test_an_entry_that_is_greyed_out_does_nothing(path, key):
    menu, loop, window, layer = opened(path, "Momo")
    before = everything(path, loop, window)
    menu.choose(key, Clock(NOON + TICK))
    assert layer.calls == [] and everything(path, loop, window) == before


@pytest.mark.parametrize("key", ["sleep", "settings", "quit"])
def test_greyed_out_is_what_stops_an_entry_and_not_that_feed_and_play_do_nothing_yet(path, key):
    class AllGrey(Menu):
        entries = tuple(entry._replace(enabled=False) for entry in ENTRIES)

    loop, window = started(path, TAMA)
    layer = Layer("Momo")
    before = everything(path, loop, window)
    AllGrey(loop, layer.ask_name, layer.end).choose(key, Clock(NOON + TICK))
    assert layer.calls == [] and everything(path, loop, window) == before


@pytest.mark.parametrize("key", ["nap", "Sleep", "", None, 2])
def test_a_key_that_no_entry_has_is_a_mistake_and_raises(path, key):
    menu, loop, window, layer = opened(path, "Momo")
    before = everything(path, loop, window)
    with pytest.raises(ValueError, match="no entry"):
        menu.choose(key, Clock(NOON + TICK))
    assert layer.calls == [] and everything(path, loop, window) == before


def test_before_the_loop_has_started_only_quit_does_anything(path):
    window, layer = FakeWindow(), Layer("Momo")
    menu = Menu(Loop(window, path, random.Random(0)), layer.ask_name, layer.end)
    for entry in ENTRIES:
        menu.choose(entry.key, Clock())
    assert layer.calls == ["end"] and window.calls == [] and not path.exists()
