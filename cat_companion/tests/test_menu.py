import random
from datetime import date, timedelta

import pytest

from deskcat import store
from deskcat.loop import Loop
from deskcat.menu import ENTRIES, Entry, Menu
from deskcat.sprites import ANIMATIONS
from deskcat.store import State

from .test_cat import WIN, WIN_TICKS
from .test_loop import NOON, TAMA, TICK, FakeWindow, Pointer, facts, pointed, rgba, run, shown, started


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


# "Laser dot" as the menu holds it: a switch that is off, and one that is on.
OFF, ON = Entry("laser", "Laser dot", True, False), Entry("laser", "Laser dot", True, True)
NO_REGISTRY = "no registry"


class Asked:
    """In place of a loop: answers the two words about a chase as it is told
    to, and keeps which of them it was asked."""

    cat = None

    def __init__(self, can, chases=False):
        self.can, self.chases, self.asked = can, chases, []

    @property
    def can_chase(self):
        self.asked.append("can_chase")
        return self.can

    @property
    def chasing(self):
        self.asked.append("chasing")
        return self.chases


def chaser(path, switch=None):
    """A menu on a running Tama whose loop was handed a pointer, so it can chase."""
    loop, window, _ = pointed(path, x=None)
    layer = Layer("Momo")
    return Menu(loop, layer.ask_name, layer.end, switch), loop, window, layer


def test_a_loop_that_can_chase_has_laser_dot_right_after_sleep_ticked_while_the_cat_chases_read_anew_each_time(path):
    menu, loop, _, _ = chaser(path)
    assert menu.entries == (*ENTRIES[:3], OFF, *ENTRIES[3:]) and menu.entries[2] == Entry("sleep", "Sleep")
    assert isinstance(menu.entries, tuple) and menu.entries[3].checked is False
    loop.chase(True)
    assert menu.entries[3] == ON and menu.entries[3].checked is True
    loop.chase(False)
    assert menu.entries[3].checked is False
    loop.chase(True)
    now = run(loop, NOON, 119, 5 * TICK)
    assert menu.entries[3].checked is True
    # Its minute is over, by itself, and nobody told the menu.
    run(loop, now, 1, 5 * TICK)
    assert menu.entries[3].checked is False and menu.entries[3].enabled is True
    assert len(ENTRIES) == 5 and all(entry.key != "laser" for entry in ENTRIES)


def test_a_loop_that_cannot_chase_has_the_menu_as_it_was_and_is_not_asked_whether_it_chases(path):
    still, layer = Asked(False, chases=True), Layer()
    assert Menu(still, layer.ask_name, layer.end).entries is ENTRIES
    login = Entry("login", "Start at login", True, False)
    assert Menu(still, layer.ask_name, layer.end, Switch()).entries == (*ENTRIES[:-1], login, ENTRIES[-1])
    for switch in (None, Switch(OSError(NO_REGISTRY), OSError(NO_REGISTRY))):
        with pytest.raises(ValueError, match="no entry 'laser'"):
            Menu(still, layer.ask_name, layer.end, switch).choose("laser", Clock())
    assert still.asked == ["can_chase"] * 4
    # The real one too, whose cat can be in a chase all the same.
    menu, loop, _, _ = opened(path)
    loop.cat.chase()
    assert loop.chasing and menu.entries is ENTRIES


@pytest.mark.parametrize(("answer", "plain"), [(None, False), (0, False), ("", False), (1, True), ("yes", True)])
def test_the_loop_is_asked_both_words_on_every_read_and_its_answer_comes_out_as_a_plain_tick(answer, plain):
    loop, layer = Asked(False, answer), Layer()
    menu = Menu(loop, layer.ask_name, layer.end)
    assert menu.entries is ENTRIES and loop.asked == ["can_chase"]
    loop.can = True
    assert menu.entries[3].checked is plain and loop.asked == ["can_chase", "can_chase", "chasing"]
    loop.chases = not plain
    assert menu.entries[3].checked is (not plain) and loop.asked[3:] == ["can_chase", "chasing"]
    loop.can = False
    assert menu.entries is ENTRIES and loop.asked[5:] == ["can_chase"]


def test_a_thing_in_place_of_the_loop_that_does_not_know_whether_it_can_chase_is_a_mistake_and_raises():
    class Wordless:
        cat = None

    layer = Layer()
    for switch in (None, Switch()):
        menu = Menu(Wordless(), layer.ask_name, layer.end, switch)
        with pytest.raises(AttributeError, match="can_chase"):
            menu.entries


def test_before_the_start_laser_dot_is_there_and_not_ticked(path):
    window, pointer, layer = FakeWindow(), Pointer(900.0), Layer()
    menu = Menu(Loop(window, path, random.Random(0), pointer), layer.ask_name, layer.end)
    assert menu.entries == (*ENTRIES[:3], OFF, *ENTRIES[3:]) and menu.entries[3].checked is False
    assert window.calls == [] and pointer.asked == 0 and not path.exists()


@pytest.mark.parametrize("starts", [True, False])
def test_with_a_switch_laser_dot_stands_after_sleep_and_start_at_login_before_quit_each_with_its_own_tick(path, starts):
    switch = Switch(starts)
    menu, loop, _, _ = chaser(path, switch)
    login = Entry("login", "Start at login", True, starts)
    assert menu.entries == (*ENTRIES[:3], OFF, ENTRIES[3], login, ENTRIES[4])
    assert (menu.entries[3].checked, menu.entries[-2].checked) == (False, starts)
    loop.chase(True)
    assert menu.entries == (*ENTRIES[:3], ON, ENTRIES[3], login, ENTRIES[4])
    assert (menu.entries[3].checked, menu.entries[-2].checked) == (True, starts)
    # And the switch still turns, beside the new entry.
    menu.choose("login", Clock(NOON + TICK))
    assert switch.turned == [not starts] and menu.entries[3].checked is True


@pytest.mark.parametrize("running", [True, False])
@pytest.mark.parametrize("with_switch", [True, False])
def test_choosing_laser_dot_tells_a_started_loop_the_other_way_once_and_the_menu_itself_shows_and_saves_nothing(
    path, running, with_switch
):
    store.save(path, TAMA, NOON)
    window, pointer, layer, clock = FakeWindow(), Pointer(900.0), Layer("Momo"), Clock(NOON + TICK)
    switch = Switch(OSError(NO_REGISTRY), OSError(NO_REGISTRY)) if with_switch else None
    loop = Loop(window, path, random.Random(0), pointer)
    if running:
        loop.start(NOON)
    menu, sent = Menu(loop, layer.ask_name, layer.end, switch), []
    loop.chase = sent.append
    before = (path.read_bytes(), list(window.calls))
    menu.choose("laser", clock)
    # Before the start the loop is not asked at all, as for Sleep and the name.
    assert sent == ([True] if running else []) and loop.chasing is False
    if running:
        # Asked at the choice how the cat stands: no read of the entries came in between.
        loop.cat.chase()
        menu.choose("laser", clock)
        assert sent == [True, False] and all(type(on) is bool for on in sent)
    # Showing the cat is the loop's own, which is not there: nothing came of the menu.
    assert (path.read_bytes(), window.calls) == before and pointer.asked == 0
    assert layer.calls == [] and clock.reads == 0 and (switch is None or switch.asked == [])


def test_beside_laser_dot_no_entry_but_its_own_asks_the_switch_and_quit_does_not_wait_on_it(path):
    switch = Switch(OSError(NO_REGISTRY), OSError(NO_REGISTRY))
    menu, loop, _, layer = chaser(path, switch)
    for key in ("feed", "play", "sleep", "laser", "settings", "quit"):
        menu.choose(key, Clock(NOON + TICK))
    assert layer.calls == [("ask", "Tama"), "end"] and switch.asked == []
    # The cat that Sleep put to sleep is up and in a chase.
    assert loop.chasing and not loop.cat.asleep and loop.name == "Momo"


def test_choosing_laser_dot_sends_the_cat_chasing_shown_at_once_and_ticked_at_the_next_read_and_again_stops_it(path):
    menu, loop, window, layer = chaser(path)
    saved, clock = path.read_bytes(), Clock(NOON + TICK)
    del window.calls[:]
    menu.choose("laser", clock)
    assert loop.chasing is True and menu.entries[3] == ON and menu.entries[3].checked is True
    # At once and once: by the loop, with no tick in between and nothing drawn by the menu.
    first = shown(loop)
    assert window.calls == first
    menu.choose("laser", clock)
    assert loop.chasing is False and menu.entries[3].checked is False
    assert window.calls == first + shown(loop)
    # A chase is not in the file, so nothing is saved and no time is asked for.
    assert path.read_bytes() == saved and clock.reads == 0 and layer.calls == []


def test_a_choice_wakes_a_sleeping_cat_into_the_chase_and_the_rate_is_the_awake_one_at_once(path):
    menu, loop, window, _ = chaser(path)
    menu.choose("sleep", Clock(NOON + TICK))
    assert loop.cat.asleep and loop.rate == 1
    menu.choose("laser", Clock(NOON + TICK))
    assert loop.chasing is True and not loop.cat.asleep and loop.rate == 10
    assert window.calls[-2:] == shown(loop) and window.calls[-2] != ("frame", rgba(ANIMATIONS["sleep"].frames[0]))


def test_after_a_chase_that_ended_by_itself_a_choice_starts_a_new_one_once_the_win_is_over(path):
    menu, loop, _, _ = chaser(path)
    menu.choose("laser", Clock(NOON + TICK))
    now = run(loop, NOON, 120, 5 * TICK)
    assert (loop.chasing, loop.cat.animation, menu.entries[3].checked) == (False, WIN, False)
    # A cat in its win is busy for all of it: it is told to chase and ignores it, and the entry says so.
    for _ in range(WIN_TICKS):
        assert loop.cat.animation == WIN
        menu.choose("laser", Clock(NOON + TICK))
        assert loop.chasing is False and menu.entries[3].checked is False
        now = run(loop, now, 1)
    menu.choose("laser", Clock(NOON + TICK))
    assert loop.chasing is True and menu.entries[3].checked is True


def test_a_held_cat_is_not_sent_and_is_shown_all_the_same_and_the_entry_stays_without_a_tick(path):
    menu, loop, window, _ = chaser(path)
    menu.choose("laser", Clock(NOON + TICK))
    loop.cat.pick_up()  # which ends the chase
    assert menu.entries[3].checked is False
    del window.calls[:]
    menu.choose("laser", Clock(NOON + TICK))
    assert loop.chasing is False and menu.entries[3].checked is False
    assert loop.cat.animation == "dragged" and window.calls == shown(loop)


def test_a_window_with_no_screen_raises_out_of_a_choice_of_laser_dot_and_the_chase_is_turned_over_all_the_same(path):
    def no_screen(x, y):
        raise OSError("no screen")

    menu, loop, window, _ = chaser(path)
    window.move_to = no_screen
    for chases in (True, False):
        with pytest.raises(OSError, match="^no screen$"):
            menu.choose("laser", Clock(NOON + TICK))
        assert loop.chasing is chases
