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


@pytest.mark.parametrize("entry", [Entry("a", "A"), Entry("a", "A", True), Entry("a", "A", enabled=False)])
def test_an_entry_made_as_before_has_no_tick(entry):
    assert entry.checked is None and len(entry) == 4


def test_a_switch_keeps_how_it_stands_and_on_off_and_no_tick_are_three_things():
    on, off, plain = Entry("a", "A", checked=True), Entry("a", "A", checked=False), Entry("a", "A")
    assert (on.checked, off.checked, plain.checked) == (True, False, None)
    assert off.checked is not None and off != plain and on != off
    assert on.enabled and off.enabled


def test_the_tick_is_the_fourth_value_so_entries_made_by_place_mean_what_they_meant():
    assert Entry._fields == ("key", "title", "enabled", "checked")
    grey = Entry("a", "A", False)
    assert grey.enabled is False and grey.checked is None
    assert Entry("a", "A", True, False) == Entry("a", "A", enabled=True, checked=False)


def test_no_entry_of_the_menu_has_a_tick_yet(path):
    for entry in ENTRIES + tuple(opened(path)[0].entries):
        assert entry.checked is None


@pytest.mark.parametrize("checked", [True, False])
def test_a_switch_that_cannot_be_reached_still_shows_how_it_stands(checked):
    entry = Entry("a", "A", enabled=False, checked=checked)
    assert entry.enabled is False and entry.checked is checked


class Switch:
    """What a window layer hands in for "Start at login": the two answers it
    gives, or the error it raises instead, and what it was asked. A turn
    moves it unless it is `stuck`, and gives back `gives` or raises it;
    `turned` holds the ways it was asked to turn."""

    def __init__(self, starts=False, available=True, gives=None, stuck=False):
        self.stands, self.reachable, self.gives, self.stuck = starts, available, gives, stuck
        self.asked, self.turned = [], []

    def starts(self):
        self.asked.append("starts")
        if isinstance(self.stands, Exception):
            raise self.stands
        return self.stands

    def available(self):
        self.asked.append("available")
        if isinstance(self.reachable, Exception):
            raise self.reachable
        return self.reachable

    def set(self, on):
        self.asked.append("set")
        self.turned.append(on)
        if isinstance(self.gives, Exception):
            raise self.gives
        if not self.stuck:
            self.stands = on
        return self.gives


def switched(path, switch):
    """A menu on a running Tama that was handed this switch."""
    loop, window = started(path, TAMA)
    layer = Layer("Momo")
    return Menu(loop, layer.ask_name, layer.end, switch), loop, window, layer


def test_a_menu_without_a_switch_holds_the_entries_themselves(path):
    loop, _ = started(path, TAMA)
    layer = Layer()
    for menu in (Menu(loop, layer.ask_name, layer.end), Menu(loop, layer.ask_name, layer.end, login=None)):
        assert menu.entries is ENTRIES
    assert len(ENTRIES) == 5 and all(entry.key != "login" for entry in ENTRIES)


def test_a_menu_with_a_switch_holds_start_at_login_before_quit_and_the_rest_as_it_was(path):
    entries = switched(path, Switch())[0].entries
    *others, login, last = entries
    assert tuple(others) == ENTRIES[:-1] and last == ENTRIES[-1] == Entry("quit", "Quit")
    assert isinstance(login, Entry) and login[:2] == ("login", "Start at login")
    assert isinstance(entries, tuple) and len(entries) == len(ENTRIES) + 1


@pytest.mark.parametrize("available", [True, False])
@pytest.mark.parametrize("starts", [True, False])
def test_the_tick_follows_how_the_switch_stands_and_the_grey_whether_it_can_be_turned(path, starts, available):
    login = switched(path, Switch(starts, available))[0].entries[-2]
    assert login.checked is starts and login.enabled is available


def test_the_switch_is_asked_again_on_every_read_and_nothing_is_remembered(path):
    switch = Switch(starts=False, available=True)
    menu = switched(path, switch)[0]
    assert menu.entries[-2][2:] == (True, False)
    assert sorted(switch.asked) == ["available", "starts"]
    switch.stands, switch.reachable = True, False
    assert menu.entries[-2][2:] == (False, True)
    assert sorted(switch.asked) == ["available", "available", "starts", "starts"]


@pytest.mark.parametrize(("answer", "plain"), [(None, False), (0, False), ("", False), (1, True), ("yes", True)])
def test_any_answer_of_the_switch_comes_out_as_plain_true_or_false(path, answer, plain):
    login = switched(path, Switch(answer, answer))[0].entries[-2]
    assert login.checked is plain and login.enabled is plain


@pytest.mark.parametrize("asked", ["starts", "available"])
def test_an_error_from_the_switch_comes_out_of_the_entries(path, asked):
    menu = switched(path, Switch(**{asked: OSError("no registry")}))[0]
    with pytest.raises(OSError, match="^no registry$"):
        menu.entries


@pytest.mark.parametrize("available", [True, False])
@pytest.mark.parametrize("starts", [True, False])
def test_choosing_start_at_login_asks_for_the_other_way_once_unless_greyed_out_and_does_nothing_else(
    path, starts, available
):
    switch = Switch(starts, available)
    menu, loop, window, layer = switched(path, switch)
    before, clock = everything(path, loop, window), Clock(NOON + TICK)
    menu.choose("login", clock)
    assert layer.calls == [] and clock.reads == 0 and everything(path, loop, window) == before
    assert switch.turned == ([not starts] if available else [])
    assert all(on is (not starts) for on in switch.turned)
    assert sorted(switch.asked) == (["available", "set", "starts"] if available else ["available", "starts"])


def test_a_menu_without_a_switch_has_no_start_at_login_to_choose(path):
    menu, loop, window, layer = opened(path, "Momo")
    before = everything(path, loop, window)
    with pytest.raises(ValueError, match="no entry 'login'"):
        menu.choose("login", Clock(NOON + TICK))
    assert layer.calls == [] and everything(path, loop, window) == before


def test_a_switch_that_raises_stops_neither_sleep_nor_the_name_nor_quit(path):
    switch = Switch(OSError("no registry"), OSError("no registry"))
    menu, loop, window, layer = switched(path, switch)
    menu.choose("sleep", Clock(NOON + TICK))
    assert loop.cat.asleep and window.calls[-2:] == shown(loop)
    menu.choose("settings", Clock(NOON + TICK))
    assert layer.calls == [("ask", "Tama")] and loop.name == "Momo"
    menu.choose("quit", Clock(NOON + TICK))
    assert layer.calls == [("ask", "Tama"), "end"] and switch.asked == []


@pytest.mark.parametrize("key", [entry.key for entry in ENTRIES])
def test_no_entry_but_its_own_asks_the_switch_anything(path, key):
    switch = Switch()
    switched(path, switch)[0].choose(key, Clock(NOON + TICK))
    assert switch.asked == []


@pytest.mark.parametrize("answer", [True, OSError("no registry")])
@pytest.mark.parametrize("key", ["feed", "play"])
def test_feed_and_play_stay_greyed_out_beside_a_switch_whatever_it_answers(path, key, answer):
    switch = Switch(answer, answer)
    menu, loop, window, layer = switched(path, switch)
    before = everything(path, loop, window)
    menu.choose(key, Clock(NOON + TICK))
    assert layer.calls == [] and switch.asked == [] and everything(path, loop, window) == before


@pytest.mark.parametrize("key", ["nap", "Login", "", None])
def test_a_key_that_no_entry_has_raises_beside_a_switch_too_and_does_not_ask_it(path, key):
    switch = Switch(OSError("no registry"), OSError("no registry"))
    menu, loop, window, layer = switched(path, switch)
    before = everything(path, loop, window)
    with pytest.raises(ValueError, match="no entry"):
        menu.choose(key, Clock(NOON + TICK))
    assert layer.calls == [] and switch.asked == [] and everything(path, loop, window) == before


@pytest.mark.parametrize("asked", ["starts", "available"])
def test_choosing_start_at_login_still_asks_the_switch_and_its_error_comes_out(path, asked):
    switch = Switch(**{asked: OSError("no registry")})
    menu, loop, window, layer = switched(path, switch)
    before = everything(path, loop, window)
    with pytest.raises(OSError, match="^no registry$"):
        menu.choose("login", Clock(NOON + TICK))
    assert asked in switch.asked and layer.calls == [] and everything(path, loop, window) == before


@pytest.mark.parametrize("gives", [True, False, None])
def test_what_the_switch_gives_back_for_a_turn_changes_nothing(path, gives):
    switch = Switch(gives=gives)
    menu, loop, window, layer = switched(path, switch)
    before = everything(path, loop, window)
    menu.choose("login", Clock(NOON + TICK))
    assert switch.turned == [True] and layer.calls == [] and everything(path, loop, window) == before


def test_an_error_from_a_turn_of_the_switch_comes_out_and_nothing_else_has_changed(path):
    switch = Switch(gives=OSError("no registry"))
    menu, loop, window, layer = switched(path, switch)
    before, clock = everything(path, loop, window), Clock(NOON + TICK)
    with pytest.raises(OSError, match="^no registry$"):
        menu.choose("login", clock)
    assert switch.turned == [True] and layer.calls == [] and clock.reads == 0
    assert everything(path, loop, window) == before


def test_before_the_loop_has_started_the_switch_turns_and_only_quit_does_anything_else(path):
    window, layer, switch = FakeWindow(), Layer("Momo"), Switch()
    menu = Menu(Loop(window, path, random.Random(0)), layer.ask_name, layer.end, switch)
    for key in ("feed", "play", "sleep", "settings", "login"):
        menu.choose(key, Clock())
    assert switch.turned == [True] and layer.calls == [] and window.calls == [] and not path.exists()
    menu.choose("quit", Clock())
    assert switch.turned == [True] and layer.calls == ["end"] and window.calls == [] and not path.exists()


@pytest.mark.parametrize(("stuck", "ticked", "turns"), [(False, True, [True, False]), (True, False, [True, True])])
def test_after_a_turn_the_next_read_asks_the_switch_again_and_shows_what_it_says(path, stuck, ticked, turns):
    switch = Switch(stuck=stuck)
    menu = switched(path, switch)[0]
    menu.choose("login", Clock(NOON + TICK))
    del switch.asked[:]
    assert menu.entries[-2].checked is ticked and sorted(switch.asked) == ["available", "starts"]
    menu.choose("login", Clock(NOON + TICK))
    assert switch.turned == turns
