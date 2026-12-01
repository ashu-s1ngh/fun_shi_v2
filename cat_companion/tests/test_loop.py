import json
import random
import sys
from dataclasses import replace
from datetime import date, datetime, timedelta
from types import SimpleNamespace

import pytest

from deskcat import store
from deskcat.brain import IDLE, SLEEP, WANDER
from deskcat.cat import Cat
from deskcat.loop import ASLEEP_RATE, AWAKE_RATE, LONGEST_TICK, SAVE_SECONDS, Loop
from deskcat.needs import Energy
from deskcat.personality import Personality
from deskcat.sprites import ANIMATIONS, BED, ORANGE_TABBY, PIECES, to_rgba
from deskcat.store import State
from deskcat.world import World

from .test_cat import WIN, WIN_FRAMES, WIN_TICKS, Rigged

NOON = datetime(2026, 11, 28, 12, 0, 0)
LATER = NOON + timedelta(hours=3)
TICK = timedelta(milliseconds=100)
MINUTE = timedelta(minutes=1)
HOUR = timedelta(hours=1)
BOUNDS = (0, 1000, 500)
# How far a walking cat gets in one ordinary tick.
STEP = World.WALK_SPEED * 0.1
TAMA = State("Tama", 40.0, 300.0, 0.0, date(2026, 1, 2))


class FakeWindow:
    """Records what the loop asks of it. `screen` is what bounds() gives, or
    the error it raises."""

    def __init__(self, screen=BOUNDS):
        self.screen = screen
        self.calls = []

    def bounds(self):
        self.calls.append("bounds")
        if isinstance(self.screen, Exception):
            raise self.screen
        return self.screen

    def show(self):
        self.calls.append("show")

    def show_frame(self, rgba):
        self.calls.append(("frame", rgba))

    def move_to(self, x, y):
        self.calls.append(("move", x, y))


@pytest.fixture
def path(tmp_path):
    return tmp_path / "data" / "state.json"


def rgba(frame):
    return to_rgba(frame, ORANGE_TABBY)


def shown(loop):
    """What the window is asked for when the cat is pushed to it."""
    return [("frame", rgba(loop.cat.frame)), ("move", loop.cat.x, loop.cat.y)]


def facts(loop):
    pet = loop.cat
    return (pet.animation, pet.frame, pet.x, pet.y, pet.energy)


def started(path, saved=None, rng=None, now=NOON):
    """A running loop and its window. `saved` is stored at `now`, so no time was spent away."""
    if saved is not None:
        store.save(path, saved, now)
    window = FakeWindow()
    loop = Loop(window, path, rng or random.Random(0))
    loop.start(now)
    return loop, window


def run(loop, now, ticks, step=TICK):
    """Tick `ticks` times, `step` apart; the time of the last tick."""
    for _ in range(ticks):
        now += step
        loop.tick(now)
    return now


def walker(path):
    """Tama on the way from 300 to 900, and the time of the last tick."""
    loop, window = started(path, TAMA, Rigged(WANDER, 0.9))
    now = NOON
    while loop.cat.animation != "walk":
        now = run(loop, now, 1)
        assert now < NOON + MINUTE, "never walked"
    return loop, window, now


def test_start_restores_the_saved_cat_and_counts_the_time_away_as_rest(path):
    store.save(path, State("Tama", 40.0, 300.0, 20.0), NOON - 3 * MINUTE)
    loop, _ = started(path)
    assert (loop.cat.x, loop.cat.y, loop.cat.animation) == (300, 20, "fall")
    assert loop.cat.energy == 40 + 3 * Energy.RISE_PER_MINUTE


def test_start_shows_the_window_once_and_only_after_the_first_frame_and_position(path):
    loop, window = started(path, TAMA)
    assert window.calls == ["bounds", ("frame", rgba(ANIMATIONS["idle"].frames[0])), ("move", 300, 0), "show"]
    assert (loop.save_error, loop.screen_error) == (None, None)


def test_a_first_run_is_a_rested_cat_in_the_middle_and_writes_nothing_yet(path):
    loop, _ = started(path)
    assert (loop.cat.x, loop.cat.y, loop.cat.energy) == (500, 0, 100)
    assert not path.exists()


@pytest.mark.parametrize(
    ("content", "cat"),
    [
        (b"{", (500, 0, 100)),
        ({"x": 1e308, "y": 1e308, "energy": "lots"}, (1000, 500, 100)),
        ({"x": -1e308, "y": -5, "energy": -3, "saved_at": "yesterday"}, (0, 0, 0)),
        # Saved in the future: a clock that was set back while the cat was away.
        ({"x": 5000, "energy": 40, "saved_at": "2030-01-01T00:00:00"}, (1000, 0, 40)),
    ],
)
def test_nothing_in_the_file_stops_a_start_and_the_cat_is_always_on_the_screen(path, content, cat):
    path.parent.mkdir()
    path.write_bytes(content if isinstance(content, bytes) else json.dumps(content).encode())
    loop, window = started(path)
    assert (loop.cat.x, loop.cat.y, loop.cat.energy) == cat
    assert window.calls[-1] == "show"


def test_a_start_that_cannot_read_the_screen_raises_and_can_be_tried_again(path):
    window = FakeWindow(OSError("no screen"))
    loop = Loop(window, path, random.Random(0))
    with pytest.raises(OSError, match="no screen"):
        loop.start(NOON)
    assert (loop.cat, window.calls) == (None, ["bounds"])
    window.screen = BOUNDS
    loop.start(NOON)
    assert window.calls[-1] == "show" and loop.cat.x == 500


def test_one_tick_moves_the_window_and_updates_the_frame(path):
    loop, window, now = walker(path)
    x, frame = loop.cat.x, loop.cat.frame
    del window.calls[:]
    loop.tick(now + TICK)
    assert window.calls == shown(loop)
    assert loop.cat.x == pytest.approx(x + STEP * Cat.pace_at(loop.cat.energy)) and loop.cat.frame != frame


@pytest.mark.parametrize(("ticks", "step"), [(300, TICK), (30, 10 * TICK)])
def test_time_passes_by_the_clock_however_often_the_timer_ticks(path, ticks, step):
    loop, _ = started(path, TAMA, Rigged(IDLE))
    run(loop, NOON, ticks, step)
    assert loop.cat.energy == pytest.approx(40 - Energy.FALL_PER_MINUTE / 2)


def test_the_time_of_day_reaches_the_cat(path, tmp_path):
    # A cat this rested is never offered sleep by day; at night it is.
    rested = State(energy=90.0)
    day, _ = started(path, rested, Rigged(SLEEP))
    run(day, NOON, 1200)
    night, _ = started(tmp_path / "night.json", rested, Rigged(SLEEP), NOON + 11 * HOUR)
    run(night, NOON + 11 * HOUR, 100)
    assert (day.cat.asleep, night.cat.asleep) == (False, True)


def test_the_rate_is_ten_awake_and_one_asleep_and_follows_a_wake_up_at_once(path):
    loop = Loop(FakeWindow(), path, random.Random(0))
    assert (loop.rate, AWAKE_RATE, ASLEEP_RATE) == (10, 10, 1)
    loop.start(NOON)
    assert loop.rate == 10
    loop.cat.nap()
    assert loop.rate == 1
    loop.cat.poke()
    assert loop.rate == 10
    loop.cat.nap()
    loop.tick(NOON + 10 * TICK)
    assert loop.rate == 1
    loop.cat.pick_up()
    assert loop.rate == 10


def test_refresh_pushes_frame_and_position_without_time_passing(path):
    loop, window = started(path, TAMA)
    loop.cat.pick_up()
    loop.cat.drag_to(400, 200)
    del window.calls[:]
    loop.refresh()
    assert window.calls == [("frame", rgba(ANIMATIONS["dragged"].frames[0])), ("move", 400, 200)]
    assert loop.cat.energy == 40
    # The next tick still counts from the last one, not from the refresh.
    loop.tick(NOON + 10 * TICK)
    assert loop.cat.energy == pytest.approx(40 - Energy.FALL_PER_MINUTE / 60)


@pytest.mark.parametrize(("ticks", "step"), [(600, TICK), (60, 10 * TICK)])
def test_a_save_happens_after_a_minute_by_the_clock_and_not_before(path, ticks, step):
    loop, _ = started(path, rng=Rigged(IDLE))
    now = run(loop, NOON, ticks - 1, step)
    assert not path.exists() and SAVE_SECONDS == 60
    now = run(loop, now, 1, step)
    rolled = loop.cat.personality
    assert store.load(path, now) == State("Mochi", loop.cat.energy, 500, 0, NOON.date(), NOON + MINUTE, rolled)
    now = run(loop, now, ticks - 1, step)
    assert store.load(path, now).saved_at == NOON + MINUTE
    now = run(loop, now, 1, step)
    assert store.load(path, now) == State("Mochi", loop.cat.energy, 500, 0, NOON.date(), NOON + 2 * MINUTE, rolled)


def test_quit_saves_and_the_file_reloads_to_the_same_cat(path):
    loop, _, now = walker(path)
    now = run(loop, now, 50)
    loop.quit(now)
    pet = loop.cat
    assert (pet.x, pet.energy) != (300, 40) and loop.save_error is None
    # The name and the first-run date are the ones that were loaded.
    assert store.load(path, LATER) == State("Tama", pet.energy, pet.x, pet.y, date(2026, 1, 2), now, pet.personality)
    again, window = started(path, now=now)
    assert (again.cat.x, again.cat.y, again.cat.energy) == (pet.x, pet.y, pet.energy)
    assert window.calls[2] == ("move", pet.x, pet.y)


def test_a_failed_save_does_not_stop_the_cat_and_is_tried_again_a_minute_later(path, monkeypatch):
    tries = []

    def disk_full(*args):
        tries.append(args)
        raise OSError("disk full")

    loop, window = started(path)
    with monkeypatch.context() as patch:
        patch.setattr(store, "save", disk_full)
        now = run(loop, NOON, 610)
        assert len(tries) == 1 and str(loop.save_error) == "disk full"
        now = run(loop, now, 600)
        assert len(tries) == 2
    # Start pushed four calls; every tick since then pushed a frame and a position.
    assert len(window.calls) == 4 + 2 * 1210 and window.calls[-2:] == shown(loop)
    assert not path.exists()
    now = run(loop, now, 600)
    assert loop.save_error is None and store.load(path, now).saved_at == NOON + 3 * MINUTE


def test_a_quit_that_cannot_save_does_not_raise_and_keeps_the_error(tmp_path):
    (tmp_path / "data").write_text("a file where the folder should be")
    loop, _ = started(tmp_path / "data" / "state.json")
    loop.quit(LATER)
    assert isinstance(loop.save_error, OSError)
    assert (tmp_path / "data").read_text() == "a file where the folder should be"


def test_a_screen_change_passes_the_new_bounds_on_and_brings_the_cat_back_on_screen(path):
    # This cat only ever walks to the far right.
    loop, window = started(path, State(x=900.0), Rigged(WANDER, 1.0))
    window.screen = (0, 600, 300)
    loop.screen_changed()
    assert loop.cat.x == 600 and loop.screen_error is None
    assert window.calls[-3:] == ["bounds", ("frame", rgba(loop.cat.frame)), ("move", 600, 0)]
    # The new edges are also where it walks from now on.
    window.screen = (0, 700, 300)
    loop.screen_changed()
    assert loop.cat.x == 600
    run(loop, NOON, 300)
    assert loop.cat.x == 700


@pytest.mark.parametrize("broken", [OSError("no screen"), (600, 0, 300), (0, float("nan"), 300)])
def test_a_screen_that_cannot_be_read_leaves_the_cat_running_inside_the_old_one(path, broken):
    loop, window = started(path, State(x=900.0))
    window.screen = broken
    loop.screen_changed()
    assert isinstance(loop.screen_error, (OSError, ValueError))
    assert loop.cat.x == 900 and window.calls[-1] == "bounds"
    loop.tick(NOON + TICK)
    assert window.calls[-2:] == shown(loop)
    window.screen = (0, 600, 300)
    loop.screen_changed()
    assert (loop.cat.x, loop.screen_error) == (600, None)


def test_a_gap_of_hours_counts_as_rest_and_then_as_one_ordinary_tick(path):
    loop, window, now = walker(path)
    x = loop.cat.x
    loop.tick(now + 3 * HOUR)
    assert loop.cat.x == pytest.approx(x + STEP)
    assert loop.cat.energy == pytest.approx(100 - Energy.FALL_PER_MINUTE * 0.1 / 60)
    assert window.calls[-2:] == shown(loop)
    # Long past the minute, so that tick saved as well.
    assert store.load(path, LATER).saved_at == now + 3 * HOUR


def test_a_gap_of_two_seconds_is_still_one_step_and_anything_longer_is_time_away(path):
    loop, _, now = walker(path)
    x, energy = loop.cat.x, loop.cat.energy
    now += timedelta(seconds=LONGEST_TICK)
    loop.tick(now)
    assert LONGEST_TICK == 2
    assert loop.cat.x == pytest.approx(x + World.WALK_SPEED * 2 * Cat.pace_at(loop.cat.energy))
    assert loop.cat.energy < energy
    x, energy = loop.cat.x, loop.cat.energy
    loop.tick(now + timedelta(seconds=LONGEST_TICK, milliseconds=1))
    assert loop.cat.x == pytest.approx(x + STEP * Cat.pace_at(loop.cat.energy)) and loop.cat.energy > energy


def test_a_long_gap_while_asleep_is_rest_and_one_slow_tick(path):
    loop, _ = started(path, TAMA)
    loop.cat.nap()
    loop.tick(NOON + MINUTE)
    assert loop.cat.asleep
    assert loop.cat.energy == pytest.approx(40 + Energy.RISE_PER_MINUTE * 61 / 60)


def test_a_clock_that_stands_still_or_goes_back_moves_nothing_and_the_cat_carries_on_from_there(path):
    loop, window, now = walker(path)
    before = facts(loop)
    loop.tick(now)
    loop.tick(now - HOUR)
    assert facts(loop) == before and window.calls[-2:] == shown(loop)
    loop.tick(now - HOUR + TICK)
    assert loop.cat.x == pytest.approx(before[2] + STEP * Cat.pace_at(loop.cat.energy))


def test_after_the_clock_goes_back_the_next_save_is_a_minute_on_and_not_an_hour(path):
    loop, _ = started(path)
    early = NOON - HOUR
    loop.tick(early)
    now = run(loop, early, 599)
    assert not path.exists()
    now = run(loop, now, 1)
    assert store.load(path, now).saved_at == early + MINUTE


def test_the_name_is_the_one_in_the_file_and_mochi_on_a_first_run(path, tmp_path):
    loop = Loop(FakeWindow(), path, random.Random(0))
    assert loop.name is None
    loop.start(NOON)
    assert loop.name == "Mochi"
    assert started(tmp_path / "tama.json", TAMA)[0].name == "Tama"


def test_a_new_name_is_kept_and_saved_at_once_and_survives_a_restart(path):
    loop, window, now = walker(path)
    calls = len(window.calls)
    assert loop.rename("  Momo \n", now) is True
    pet = loop.cat
    assert loop.name == "Momo" and loop.save_error is None and len(window.calls) == calls
    # The whole cat as it is now, not only the name.
    assert store.load(path, LATER) == State("Momo", pet.energy, pet.x, pet.y, date(2026, 1, 2), now, pet.personality)
    loop.quit(now + TICK)
    assert started(path, now=LATER)[0].name == "Momo"


def test_a_save_for_a_new_name_counts_as_the_save_of_that_minute(path):
    loop, _ = started(path, TAMA, Rigged(IDLE))
    now = run(loop, NOON, 300)
    loop.rename("Momo", now)
    now = run(loop, now, 599)
    assert store.load(path, now).saved_at == NOON + MINUTE / 2
    now = run(loop, now, 1)
    assert store.load(path, now).saved_at == NOON + MINUTE * 3 / 2


@pytest.mark.parametrize("refused", ["", " \t\n", "x" * 41, "\x00", None, 7, b"Momo"])
def test_a_name_the_rule_refuses_changes_nothing(path, refused):
    loop, window = started(path, TAMA)
    before = path.read_bytes()
    assert loop.rename(refused, LATER) is False
    assert loop.name == "Tama" and path.read_bytes() == before and len(window.calls) == 4


def test_a_new_name_that_cannot_be_saved_does_not_raise_and_goes_in_with_the_next_save(path, monkeypatch):
    def disk_full(*args):
        raise OSError("disk full")

    loop, _ = started(path, TAMA)
    with monkeypatch.context() as patch:
        patch.setattr(store, "save", disk_full)
        assert loop.rename("Momo", NOON + TICK) is True
    assert loop.name == "Momo" and str(loop.save_error) == "disk full"
    assert store.load(path, NOON).name == "Tama"
    now = run(loop, NOON + TICK, 600)
    assert loop.save_error is None and store.load(path, now).name == "Momo"


def test_a_new_name_before_start_or_after_quit_does_nothing(path):
    # A cat that has its traits, so that start and quit leave the file as it was.
    store.save(path, LAZY_TAMA, NOON)
    before = path.read_bytes()
    loop = Loop(FakeWindow(), path, random.Random(0))
    assert loop.rename("Momo", NOON) is False
    assert loop.name is None and path.read_bytes() == before
    loop.start(NOON)
    loop.quit(NOON)
    assert loop.rename("Momo", LATER) is False
    assert loop.name == "Tama" and path.read_bytes() == before


def test_before_start_every_call_does_nothing_and_a_quit_never_writes_the_file(path):
    store.save(path, TAMA, NOON)
    before = path.read_bytes()
    window = FakeWindow()
    loop = Loop(window, path, random.Random(0))
    loop.tick(LATER)
    loop.refresh()
    loop.screen_changed()
    loop.quit(LATER)
    assert (loop.cat, loop.rate, window.calls) == (None, 10, [])
    assert path.read_bytes() == before
    loop.start(NOON)
    assert (loop.cat.x, loop.cat.energy) == (300, 40)


def test_a_second_start_and_every_call_after_quit_do_nothing(path):
    loop, window = started(path, TAMA)
    pet = loop.cat
    loop.start(LATER)
    assert loop.cat is pet and len(window.calls) == 4
    loop.quit(NOON + TICK)
    saved, calls = path.read_bytes(), list(window.calls)
    assert store.load(path, LATER).saved_at == NOON + TICK
    loop.tick(LATER)
    loop.refresh()
    loop.screen_changed()
    loop.quit(LATER)
    loop.start(LATER)
    assert (path.read_bytes(), window.calls) == (saved, calls)
    assert loop.cat is pet and pet.energy == 40


TRAITS = {"lazy": 0.31, "playful": 0.8, "shy": 0.5}
LAZY_TAMA = replace(TAMA, personality=Personality(**TRAITS))


def in_file(path):
    """When the file was last written, and the traits in it (None when it has none)."""
    record = json.loads(path.read_text())
    return datetime.fromisoformat(record["saved_at"]), record.get("traits")


def test_a_file_with_traits_gives_a_cat_with_exactly_those(path):
    loop, _ = started(path, LAZY_TAMA)
    assert loop.cat.personality == Personality(lazy=0.31, playful=0.8, shy=0.5)
    assert (loop.name, loop.cat.x, loop.cat.energy) == ("Tama", 300, 40)


def test_a_file_without_traits_and_no_file_give_a_cat_that_is_rolled_a_personality(path, tmp_path):
    loop, _ = started(path, TAMA)
    first_run, _ = started(tmp_path / "new.json")
    assert isinstance(loop.cat.personality, Personality) and first_run.cat.personality == loop.cat.personality
    # Nothing is saved by the start itself.
    assert in_file(path) == (NOON, None) and not (tmp_path / "new.json").exists()
    loop.quit(LATER)
    first_run.quit(LATER)
    assert in_file(path) == in_file(tmp_path / "new.json") == (LATER, loop.cat.personality.to_dict())


def test_the_traits_stay_in_the_file_through_every_save_and_the_next_start_has_the_same_cat(path):
    loop, _ = started(path, LAZY_TAMA)
    by_the_clock = run(loop, NOON, 600)
    assert in_file(path) == (by_the_clock, TRAITS)
    assert loop.rename("Momo", by_the_clock + TICK) is True
    assert in_file(path) == (by_the_clock + TICK, TRAITS)
    loop.quit(LATER)
    assert in_file(path) == (LATER, TRAITS) and loop.save_error is None
    again, _ = started(path, now=LATER)
    assert again.cat.personality == loop.cat.personality == Personality(**TRAITS)
    assert again.name == "Momo"


@pytest.mark.parametrize(
    "bad",
    [
        [0.31, 0.8, 0.5],
        "lazy",
        None,
        {"lazy": 0.31, "playful": 0.8},
        {**TRAITS, "shy": 1.5},
        {**TRAITS, "lazy": float("nan")},
    ],
)
def test_bad_traits_in_the_file_are_rolled_over_whole_and_stop_nothing(path, tmp_path, bad):
    path.parent.mkdir()
    path.write_text(json.dumps({"name": "Tama", "energy": 40, "x": 300, "y": 0, "traits": bad}))
    loop, window = started(path)
    # The cat a first run rolls with this seed: nothing of the bad traits is kept.
    rolled = started(tmp_path / "new.json")[0].cat.personality
    assert isinstance(rolled, Personality) and loop.cat.personality == rolled
    assert (loop.name, loop.cat.x, loop.cat.energy) == ("Tama", 300, 40) and window.calls[-1] == "show"
    run(loop, NOON, 10)
    loop.quit(LATER)
    assert loop.save_error is None and store.load(path, LATER).name == "Tama"
    assert in_file(path) == (LATER, rolled.to_dict())


def test_the_same_seed_rolls_the_same_cat_and_another_seed_another(tmp_path):
    def rolled(seed, file):
        return started(tmp_path / file, rng=random.Random(seed))[0].cat.personality

    assert rolled(1, "a.json") == rolled(1, "b.json") != rolled(2, "c.json")


def test_a_rolled_cat_is_in_the_file_after_the_next_save_and_is_not_rolled_again(path):
    loop, _ = started(path)
    rolled = loop.cat.personality
    assert not path.exists()
    by_the_clock = run(loop, NOON, 600)
    assert in_file(path) == (by_the_clock, rolled.to_dict())
    # Another seed, so a second roll would be seen.
    again, _ = started(path, rng=random.Random(1), now=by_the_clock)
    assert again.cat.personality == rolled


def test_a_file_with_traits_is_never_rolled_over(path):
    store.save(path, LAZY_TAMA, NOON)
    for seed in range(5):
        loop, _ = started(path, rng=random.Random(seed))
        loop.quit(LATER)
        assert loop.cat.personality == Personality(**TRAITS) and in_file(path) == (LATER, TRAITS)


def test_the_roll_does_not_move_the_loops_generator(path, tmp_path):
    with_traits, rolled, only_a_cat = (random.Random(0) for _ in range(3))
    started(path, LAZY_TAMA, with_traits)
    started(tmp_path / "new.json", rng=rolled)
    # All that a start draws is what making the cat draws, as before there were traits.
    Cat(World(BOUNDS), only_a_cat)
    assert rolled.getstate() == with_traits.getstate() == only_a_cat.getstate() != random.Random(0).getstate()


def test_the_traits_are_not_the_numbers_the_loops_generator_gives_next(path):
    loop, _ = started(path)
    fresh = random.Random(0)
    numbers = {fresh.random() for _ in range(10)}
    assert not numbers & set(loop.cat.personality.to_dict().values())


class Pointer:
    """Something to call that says the dot is at `x`, and counts how often it was asked."""

    def __init__(self, x=None):
        self.x, self.asked = x, 0

    def __call__(self):
        self.asked += 1
        return self.x


def pointed(path, saved=TAMA, rng=None, x=900.0):
    """A running loop that was handed a pointer, its window and the pointer. No time was spent away."""
    store.save(path, saved, NOON)
    window, pointer = FakeWindow(), Pointer(x)
    loop = Loop(window, path, rng or random.Random(0), pointer)
    loop.start(NOON)
    return loop, window, pointer


RESTED_TAMA = replace(TAMA, energy=100.0)


@pytest.mark.parametrize(
    ("pointer", "can"),
    [((), False), ((None,), False), ((Pointer(),), True), ((Pointer(900.0),), True), ((lambda: None,), True)],
)
def test_a_loop_can_chase_when_it_was_handed_a_pointer_whether_it_runs_or_not(path, pointer, can):
    window = FakeWindow()
    loop = Loop(window, path, random.Random(0), *pointer)
    assert loop.can_chase is can and window.calls == []
    loop.start(NOON)
    assert loop.can_chase is can
    now = run(loop, NOON, 5)
    assert loop.can_chase is can
    loop.quit(now)
    assert loop.can_chase is can
    with pytest.raises(AttributeError):
        loop.can_chase = not can
    assert Loop(FakeWindow(), path, random.Random(0), pointer=Pointer()).can_chase is True


def test_a_loop_made_with_three_things_is_one_made_with_none_for_a_pointer(path, tmp_path):
    plain, window = started(path, TAMA)
    store.save(tmp_path / "none.json", TAMA, NOON)
    none_window = FakeWindow()
    none = Loop(none_window, tmp_path / "none.json", random.Random(0), None)
    none.start(NOON)
    for loop in (plain, none):
        run(loop, NOON, 100)
    assert window.calls == none_window.calls and facts(plain) == facts(none) and plain.rate == none.rate
    assert (plain.can_chase, plain.chasing, plain.name) == (none.can_chase, none.chasing, none.name) == (False, False, "Tama")


@pytest.mark.parametrize("wrong", [300, 300.0, "pointer", True, (300.0,), [Pointer()]])
def test_a_pointer_that_is_nothing_to_call_is_refused_when_the_loop_is_made(path, wrong):
    window, rng = FakeWindow(), random.Random(0)
    before = rng.getstate()
    with pytest.raises(ValueError, match="^pointer must be something to call or None"):
        Loop(window, path, rng, wrong)
    assert window.calls == [] and rng.getstate() == before and not path.exists()


def test_chasing_is_the_cats_own_asked_each_time_and_false_before_start_and_after_quit(path):
    store.save(path, TAMA, NOON)
    loop = Loop(FakeWindow(), path, random.Random(0), Pointer())
    assert loop.chasing is False
    loop.start(NOON)
    assert loop.chasing is False
    now = run(loop, NOON, 5)
    assert loop.chasing is False
    # Between two ticks, as the menu does it: the answer is there at once.
    loop.cat.chase()
    assert loop.chasing is True
    now = run(loop, now, 5)
    assert loop.chasing is True
    loop.cat.stop_chase()
    assert loop.chasing is False
    loop.cat.chase()
    now = run(loop, now, 119, 5 * TICK)
    assert loop.chasing is True
    # Its minute is over, by itself: the cat shows its win, busy for all of it, and then sits.
    now = run(loop, now, 1, 5 * TICK)
    assert (loop.chasing, loop.cat.animation) == (False, WIN)
    now = run(loop, now, WIN_TICKS)
    loop.cat.chase()
    assert loop.chasing is True
    loop.quit(now)
    assert loop.chasing is False and loop.cat.chasing
    with pytest.raises(AttributeError):
        loop.chasing = True


def test_a_loop_without_a_pointer_says_too_when_its_cat_is_in_a_chase(path):
    loop, _ = started(path, TAMA)
    loop.cat.chase()
    assert (loop.can_chase, loop.chasing) == (False, True)


def test_the_pointer_is_never_called_by_a_loop_whose_cat_does_not_chase(path):
    window, pointer = FakeWindow(), Pointer(900.0)
    loop = Loop(window, path, random.Random(0), pointer)
    for call in (lambda: loop.tick(NOON), loop.refresh, loop.screen_changed, lambda: loop.rename("Momo", NOON)):
        call()
    assert (loop.can_chase, loop.chasing, pointer.asked) == (True, False, 0)
    loop.start(NOON)
    # Two minutes of ticks, a gap of hours and a clock that went back among them.
    now = run(loop, NOON, 1200)
    loop.tick(now + 3 * HOUR)
    loop.tick(now)
    loop.refresh()
    loop.screen_changed()
    assert loop.rename("Momo", now) is True
    assert (loop.can_chase, loop.chasing, pointer.asked) == (True, False, 0)
    loop.quit(now + TICK)
    loop.tick(LATER)
    assert (loop.can_chase, loop.chasing, pointer.asked) == (True, False, 0)


def test_the_pointer_is_called_once_in_each_tick_while_the_cat_chases_and_the_cat_runs_to_where_it_says(path):
    loop, window, pointer = pointed(path, RESTED_TAMA, x=900.0)
    loop.cat.chase()
    now = NOON
    for tick in range(1, 51):
        now = run(loop, now, 1)
        # 18 points a tick, and 6 short of the dot the cat is at it: it stands.
        ran = tick <= 33
        assert (loop.chasing, loop.cat.animation, pointer.asked) == (True, "run" if ran else "idle", tick)
        assert loop.cat.x == pytest.approx(300 + 18 * min(tick, 33)) and window.calls[-2:] == shown(loop)
    assert abs(900 - loop.cat.x) <= Cat.CHASE_REACH
    loop.refresh()
    loop.screen_changed()
    loop.quit(now)
    assert pointer.asked == 50


def test_a_loop_with_a_pointer_shows_and_saves_exactly_what_one_without_does(path, tmp_path):
    rng, plain_rng = random.Random(3), random.Random(3)
    loop, window, pointer = pointed(path, rng=rng)
    plain, plain_window = started(tmp_path / "plain.json", TAMA, plain_rng)
    # Past the save of the first minute and of the second.
    for each in (loop, plain):
        now = run(each, NOON, 1250)
        assert each.rename("Momo", now) is True
        each.quit(now + TICK)
    assert window.calls == plain_window.calls and len(window.calls) == 4 + 2 * 1250
    assert path.read_bytes() == (tmp_path / "plain.json").read_bytes() and in_file(path)[0] == now + TICK
    assert facts(loop) == facts(plain) and rng.getstate() == plain_rng.getstate() and pointer.asked == 0


IDLE_FRAME = ("frame", rgba(ANIMATIONS["idle"].frames[0]))
each_on = pytest.mark.parametrize("on", [True, 1, "on"])
each_off = pytest.mark.parametrize("off", [False, 0, None, ""])
each_way = pytest.mark.parametrize("on", [True, False])


def doing(path, what):
    """Tama in a running loop with a pointer, doing this (None for standing), shown, and nothing asked of the window since."""
    loop, window, pointer = pointed(path)
    if what is not None:
        what(loop.cat)
        loop.refresh()
    del window.calls[:]
    return loop, window, pointer


@each_on
@pytest.mark.parametrize(("what", "showed"), [(None, "idle"), (Cat.poke, "sit"), (Cat.nap, "sleep")])
def test_chase_on_sends_the_cat_chasing_and_shows_it_at_once(path, what, showed, on):
    loop, window, pointer = doing(path, what)
    assert (loop.cat.animation, loop.chasing, loop.rate) == (showed, False, 1 if showed == "sleep" else 10)
    assert loop.chase(on) is None
    assert (loop.chasing, loop.cat.chasing, loop.cat.sitting, loop.cat.asleep) == (True, True, False, False)
    # Before any tick: up and standing, in what the window was handed. Who called asks the rate again.
    assert window.calls == [IDLE_FRAME, ("move", 300, 0)] == shown(loop)
    assert (loop.rate, pointer.asked) == (10, 0)


@each_off
def test_chase_off_stops_the_cat_and_shows_it_at_once(path, off):
    loop, window, pointer = doing(path, None)
    loop.chase(True)
    now = run(loop, NOON, 50)
    del window.calls[:]
    assert loop.chase(off) is None
    assert (loop.chasing, loop.cat.chasing, loop.cat.animation) == (False, False, "idle")
    assert window.calls == shown(loop) and pointer.asked == 50
    # Stopped for good, and no win: past the end its minute would have had.
    run(loop, now, 150, 5 * TICK)
    won = [("frame", rgba(first)) for first in (WIN_FRAMES[0], ANIMATIONS["land"].frames[0])]
    assert not loop.chasing and all(call not in won for call in window.calls)


def test_chase_on_for_a_cat_that_chases_does_not_begin_its_minute_again_and_shows_it_all_the_same(path):
    loop, window, pointer = doing(path, None)
    loop.chase(True)
    now = run(loop, NOON, 60, 5 * TICK)
    del window.calls[:]
    loop.chase(True)
    assert loop.chasing and window.calls == shown(loop)
    now = run(loop, now, 59, 5 * TICK)
    assert loop.chasing
    run(loop, now, 1, 5 * TICK)
    assert (loop.chasing, loop.cat.animation, pointer.asked) == (False, WIN, 120)


@each_off
@pytest.mark.parametrize(("what", "shows"), [(None, "idle"), (Cat.poke, "sit"), (Cat.nap, "sleep")])
def test_chase_off_for_a_cat_that_does_not_chase_changes_nothing_and_shows_it_all_the_same(path, what, shows, off):
    rng = random.Random(0)
    loop, window, pointer = pointed(path, rng=rng)
    if what is not None:
        what(loop.cat)
    del window.calls[:]
    before = (facts(loop), loop.cat.sitting, loop.rate, rng.getstate())
    assert loop.chase(off) is None
    assert (facts(loop), loop.cat.sitting, loop.rate, rng.getstate()) == before
    assert (loop.cat.animation, loop.chasing, pointer.asked) == (shows, False, 0)
    assert window.calls == shown(loop)


@each_way
def test_chase_before_start_does_nothing_and_draws_nothing(path, on):
    store.save(path, TAMA, NOON)
    before = path.read_bytes()
    window, pointer, rng = FakeWindow(), Pointer(900.0), random.Random(0)
    drawn = rng.getstate()
    loop = Loop(window, path, rng, pointer)
    assert loop.chase(on) is None
    assert (loop.cat, loop.chasing, window.calls, pointer.asked) == (None, False, [], 0)
    assert rng.getstate() == drawn and path.read_bytes() == before
    loop.start(NOON)
    assert (loop.chasing, loop.cat.animation) == (False, "idle")


@each_way
def test_chase_after_quit_does_nothing_and_draws_nothing(path, on):
    rng = random.Random(0)
    loop, window, pointer = pointed(path, rng=rng)
    # Told the other way round first, so that doing as told would be seen.
    loop.chase(not on)
    loop.quit(NOON + TICK)
    del window.calls[:]
    before = (facts(loop), rng.getstate(), path.read_bytes())
    assert loop.chase(on) is None
    assert (facts(loop), rng.getstate(), path.read_bytes()) == before
    assert (loop.cat.chasing, loop.chasing, window.calls, pointer.asked) == (not on, False, [], 0)


@each_way
def test_chase_on_a_loop_without_a_pointer_does_nothing_and_draws_nothing(path, on):
    rng = random.Random(0)
    loop, window = started(path, TAMA, rng)
    if not on:
        # The loop is the door and not a lock: told directly, this cat chases, and is not stopped through the loop.
        loop.cat.chase()
    del window.calls[:]
    before = (facts(loop), rng.getstate())
    assert loop.chase(on) is None
    assert (facts(loop), rng.getstate()) == before
    assert (loop.cat.chasing, loop.chasing, window.calls) == (not on, not on, [])


def test_chase_on_does_not_send_a_cat_that_is_held_and_shows_it_all_the_same(path):
    loop, window, pointer = doing(path, Cat.pick_up)
    loop.cat.drag_to(400, 200)
    assert loop.chase(True) is None
    assert (loop.chasing, loop.cat.held, loop.cat.animation) == (False, True, "dragged")
    assert window.calls == [("frame", rgba(ANIMATIONS["dragged"].frames[0])), ("move", 400, 200)]
    # Put down on the ground it stands, and can be sent.
    loop.cat.drop(400, 0)
    loop.chase(True)
    assert (loop.chasing, pointer.asked) == (True, 0)


class GoneWindow(FakeWindow):
    """A window that cannot be moved once its screen is `gone`."""

    gone = False

    def move_to(self, x, y):
        if self.gone:
            raise OSError("no screen")
        super().move_to(x, y)


@each_way
def test_a_window_that_cannot_be_drawn_to_raises_out_of_chase_as_it_does_out_of_refresh(path, on):
    store.save(path, TAMA, NOON)
    window, pointer = GoneWindow(), Pointer(900.0)
    loop = Loop(window, path, random.Random(0), pointer)
    loop.start(NOON)
    loop.chase(not on)
    window.gone = True
    with pytest.raises(OSError, match="no screen"):
        loop.refresh()
    with pytest.raises(OSError, match="no screen"):
        loop.chase(on)
    # The cat was told first, as with the menu's Sleep, and the loop runs on.
    assert (loop.chasing, pointer.asked) == (on, 0)
    window.gone = False
    loop.tick(NOON + TICK)
    assert window.calls[-2:] == shown(loop) and loop.chasing is on


def chasing(path, x=900.0, saved=RESTED_TAMA):
    """A rested Tama at 300 that was just sent chasing through its loop, the window, the pointer and the time."""
    loop, window, pointer = pointed(path, saved, x=x)
    loop.chase(True)
    assert loop.chasing and pointer.asked == 0
    return loop, window, pointer, NOON


def test_the_pointer_is_asked_in_a_tick_and_nowhere_else_and_never_in_a_tick_without_a_chase(path):
    # Pointer takes nothing when it is called: called with anything, it would raise.
    loop, window, pointer, now = chasing(path)
    now = run(loop, now, 3)
    assert pointer.asked == 3
    loop.refresh()
    loop.screen_changed()
    loop.chase(True)
    assert loop.rename("Momo", now) is True and (loop.chasing, pointer.asked) == (True, 3)
    now = run(loop, now, 1)
    assert pointer.asked == 4
    loop.chase(False)
    now = run(loop, now, 20)
    assert (loop.chasing, pointer.asked) == (False, 4)
    loop.chase(True)
    assert pointer.asked == 4
    now = run(loop, now, 1)
    assert pointer.asked == 5
    loop.quit(now + TICK)
    loop.tick(LATER)
    assert (loop.cat.chasing, loop.chasing, pointer.asked) == (True, False, 5)


def test_none_from_the_pointer_leaves_a_chasing_cat_standing(path):
    loop, window, pointer, now = chasing(path, x=None)
    for tick in range(1, 21):
        now = run(loop, now, 1)
        assert (loop.chasing, loop.cat.animation, loop.cat.x, pointer.asked) == (True, "idle", 300, tick)


def test_a_pointer_that_moves_is_followed_and_what_it_says_reaches_the_cat_as_it_is(path):
    loop, window, pointer, now = chasing(path)
    now = run(loop, now, 5)
    assert loop.cat.x == pytest.approx(390)
    pointer.x = 100.0
    now = run(loop, now, 2)
    assert loop.cat.x == pytest.approx(354) and loop.cat.animation == "run"
    pointer.x = None
    now = run(loop, now, 3)
    assert loop.cat.x == pytest.approx(354) and loop.cat.animation == "idle"
    # Not rounded and not brought anywhere on the way: the cat stops on the very number.
    pointer.x = 366.25
    now = run(loop, now, 3)
    assert (loop.cat.x, loop.cat.animation) == (366.25, "idle")
    # Beyond the edge of the ground it is the cat that knows where the ground ends: 20 steps, and it is at the edge.
    pointer.x = -5000
    run(loop, now, 40)
    assert (loop.cat.x, loop.chasing, pointer.asked) == (pytest.approx(6.25), True, 53)


def test_the_pointer_is_asked_on_the_tick_the_minute_ends_and_not_after_it(path):
    loop, window, pointer, now = chasing(path)
    now = run(loop, now, 119, 5 * TICK)
    assert (loop.chasing, pointer.asked) == (True, 119)
    now = run(loop, now, 1, 5 * TICK)
    assert (loop.chasing, loop.cat.animation, pointer.asked) == (False, WIN, 120)
    # Through the win, the sit and whatever the cat does next.
    run(loop, now, 300)
    assert (loop.chasing, pointer.asked) == (False, 120)


def test_after_a_long_gap_the_pointer_is_asked_once_and_the_cat_runs_one_ordinary_step(path):
    loop, window, pointer, now = chasing(path)
    now = run(loop, now, 2)
    loop.tick(now + 3 * HOUR)
    assert (loop.chasing, pointer.asked) == (True, 3) and loop.cat.x == pytest.approx(300 + 3 * 18)
    loop.tick(now + 3 * HOUR + timedelta(seconds=LONGEST_TICK, milliseconds=1))
    assert pointer.asked == 4 and loop.cat.x == pytest.approx(300 + 4 * 18)


def test_a_loop_without_a_pointer_whose_cat_chases_asks_nothing_and_the_cat_stands(path):
    loop, window = started(path, RESTED_TAMA)
    loop.cat.chase()
    now = NOON
    for _ in range(20):
        now = run(loop, now, 1)
        assert (loop.chasing, loop.cat.animation, loop.cat.x) == (True, "idle", 300)
        assert window.calls[-2:] == shown(loop)


class Faulty(Pointer):
    """A pointer that raises what it was given for an x, when that is an error."""

    def __call__(self):
        x = super().__call__()
        if isinstance(x, Exception):
            raise x
        return x


def test_an_error_out_of_the_pointer_comes_out_of_the_tick_and_the_loop_runs_on(path):
    store.save(path, RESTED_TAMA, NOON)
    window, pointer = FakeWindow(), Faulty(RuntimeError("no dot"))
    loop = Loop(window, path, random.Random(0), pointer)
    loop.start(NOON)
    # Not asked, so nothing is raised, until the cat chases.
    now = run(loop, NOON, 3)
    loop.chase(True)
    assert pointer.asked == 0
    with pytest.raises(RuntimeError, match="no dot"):
        loop.tick(now + TICK)
    assert (loop.chasing, loop.cat.x, pointer.asked) == (True, 300, 1)
    pointer.x = 900.0
    loop.tick(now + 2 * TICK)
    assert (loop.cat.x, pointer.asked) == (pytest.approx(318), 2) and window.calls[-2:] == shown(loop)


@pytest.fixture
def handed(monkeypatch):
    """What each tick of a cat was handed for a pointer, by a cat that listens and then ticks as ever."""
    heard, tick = [], Cat.tick

    def listening(pet, seconds, now, pointer_x=None):
        heard.append(pointer_x)
        tick(pet, seconds, now, pointer_x)

    monkeypatch.setattr(Cat, "tick", listening)
    return heard


BIG = sys.float_info.max
BAD = ["900", b"900", (900.0, 0.0), [900.0], {"x": 900.0}, True, False, float("nan"), float("inf"), -float("inf")]
BAD += [10**400, -(10**400), 900 + 0j, object(), Pointer(900.0)]
each_bad = pytest.mark.parametrize("bad", BAD, ids=[f"{type(bad).__name__}{place}" for place, bad in enumerate(BAD)])


@each_bad
def test_an_answer_that_is_no_real_number_counts_as_none_and_the_next_tick_asks_again(path, tmp_path, handed, bad):
    loop, window, pointer, now = chasing(path, x=bad)
    no_dot, *_ = chasing(tmp_path / "none.json", x=None)
    for tick in range(1, 6):
        now = run(loop, now, 1)
        run(no_dot, now - TICK, 1)
        # Nothing was raised, the cat stands where it was and shows what one with no dot shows.
        assert facts(loop) == facts(no_dot) and window.calls[-2:] == shown(loop)
        assert (loop.chasing, loop.cat.animation, loop.cat.x, pointer.asked) == (True, "idle", 300, tick)
    assert handed == [None] * 10
    pointer.x = 900.0
    run(loop, now, 1)
    assert (loop.cat.animation, pointer.asked, handed[-1]) == ("run", 6, 900.0) and loop.cat.x == pytest.approx(318)


@pytest.mark.parametrize(
    ("good", "way"),
    [(900, 1), (900.0, 1), (0, -1), (0.0, -1), (-5, -1), (-300.5, -1), (BIG, 1), (-BIG, -1), (10**30, 1), (305.5, 0), (300, 0)],
)
def test_an_answer_that_is_a_real_number_reaches_the_cat_as_it_is_and_the_cat_runs(path, handed, good, way):
    loop, window, pointer, now = chasing(path, x=good)
    run(loop, now, 1)
    # The very thing the pointer said: not made a float, not rounded, not brought inside the ground.
    assert len(handed) == 1 and handed[0] is good
    assert loop.cat.x == pytest.approx(300 + way * 18) and loop.cat.animation == ("run" if way else "idle")


def test_none_from_the_pointer_stays_none(path, handed):
    loop, window, pointer, now = chasing(path, x=None)
    run(loop, now, 3)
    assert handed == [None] * 3 and pointer.asked == 3


def test_a_bad_answer_is_forgotten_at_once_and_so_is_a_good_one(path, handed):
    loop, window, pointer, now = chasing(path)
    xs = []
    for answer in (900.0, "lost", 900.0, float("nan"), None, 100.0, True, 100.0):
        pointer.x = answer
        now = run(loop, now, 1)
        xs.append(loop.cat.x)
    # It stands on each tick with no real number, and not on the way to the last one it was told.
    assert xs == pytest.approx([318, 318, 336, 336, 336, 318, 318, 300])
    assert handed == [900.0, None, 900.0, None, None, 100.0, None, 100.0] and pointer.asked == 8


@pytest.mark.parametrize("error", [ValueError("lost"), TypeError("lost"), OverflowError("lost"), OSError("lost")])
def test_an_error_out_of_the_pointer_still_comes_out_of_the_tick_whatever_it_is(path, handed, error):
    store.save(path, RESTED_TAMA, NOON)
    loop = Loop(FakeWindow(), path, random.Random(0), Faulty(error))
    loop.start(NOON)
    loop.chase(True)
    with pytest.raises(type(error), match="lost"):
        loop.tick(NOON + TICK)
    # Raised before the cat was reached: it was not ticked at all.
    assert handed == [] and (loop.chasing, loop.cat.x) == (True, 300)


def test_a_pointer_with_a_bad_answer_is_not_asked_in_a_tick_without_a_chase(path, handed):
    loop, window, pointer = pointed(path, RESTED_TAMA, x="lost")
    now = run(loop, NOON, 20)
    assert pointer.asked == 0
    loop.chase(True)
    now = run(loop, now, 1)
    loop.chase(False)
    run(loop, now, 20)
    assert pointer.asked == 1 and handed == [None] * 41


def test_a_bad_answer_through_all_of_the_minute_raises_nothing_and_the_cat_wins_where_it_stood(path):
    loop, window, pointer, now = chasing(path, x=float("nan"))
    now = run(loop, now, 119, 5 * TICK)
    assert (loop.chasing, loop.cat.x, pointer.asked) == (True, 300, 119)
    run(loop, now, 1, 5 * TICK)
    assert (loop.chasing, loop.cat.animation, loop.cat.x, pointer.asked) == (False, WIN, 300, 120)


class FakePieces:
    """The screen's side of the furniture. Writes down every call of show()
    and hide(), and the name of anything else it is asked for."""

    def __init__(self):
        self.calls = []

    def show(self, name, rgba, x):
        self.calls.append(("show", name, rgba, x))

    def hide(self, name):
        self.calls.append(("hide", name))

    def __getattr__(self, word):
        self.calls.append(("asked for", word))
        raise AttributeError(word)


def nothing(*_):
    return None


@pytest.mark.parametrize(
    ("pieces", "can"),
    [({}, False), ({"pieces": None}, False), ({"pieces": FakePieces()}, True)]
    + [({"pieces": SimpleNamespace(show=nothing, hide=nothing)}, True), ({"pointer": Pointer()}, False)],
    ids=["none", "None", "pieces", "two functions", "a pointer only"],
)
def test_a_loop_can_furnish_when_it_was_handed_pieces_whether_it_runs_or_not(path, pieces, can):
    window = FakeWindow()
    loop = Loop(window, path, random.Random(0), **pieces)
    assert loop.can_furnish is can and window.calls == []
    loop.start(NOON)
    assert loop.can_furnish is can
    now = run(loop, NOON, 5)
    assert loop.can_furnish is can
    loop.quit(now)
    assert loop.can_furnish is can
    with pytest.raises(AttributeError):
        loop.can_furnish = not can
    assert loop.can_furnish is can
    # The fifth thing by its place: after the pointer.
    assert Loop(FakeWindow(), path, random.Random(0), None, FakePieces()).can_furnish is True


@pytest.mark.parametrize(
    "wrong",
    [SimpleNamespace(hide=nothing), SimpleNamespace(show=nothing), SimpleNamespace(show="show", hide=nothing)]
    + [SimpleNamespace(show=nothing, hide=3), SimpleNamespace(), 3, 0, "pieces", "", True, [FakePieces()], nothing],
    ids=["no show", "no hide", "show is a text", "hide is a number", "neither", "3", "0", "a text", "no text"]
    + ["True", "a list", "a function"],
)
def test_pieces_without_a_show_and_a_hide_to_call_are_refused_when_the_loop_is_made(path, wrong):
    window, rng = FakeWindow(), random.Random(0)
    before = rng.getstate()
    with pytest.raises(ValueError, match=r"^pieces must have show\(\) and hide\(\) or be None") as refused:
        Loop(window, path, rng, pieces=wrong)
    assert str(refused.value).endswith(repr(wrong))
    assert window.calls == [] and rng.getstate() == before and not path.exists()


def test_the_pieces_are_asked_nothing_through_a_start_ticks_a_chase_a_new_name_and_a_quit(path):
    store.save(path, RESTED_TAMA, NOON)
    window, pieces = FakeWindow(), FakePieces()
    loop = Loop(window, path, random.Random(0), Pointer(900.0), pieces)
    for call in (lambda: loop.tick(NOON), loop.refresh, loop.screen_changed, lambda: loop.rename("Momo", NOON)):
        call()
    assert pieces.calls == []
    loop.start(NOON)
    now = run(loop, NOON, 1200)
    loop.chase(True)
    now = run(loop, now, 20)
    loop.chase(False)
    loop.refresh()
    loop.screen_changed()
    assert loop.rename("Momo", now) is True
    loop.quit(now)
    assert loop.can_furnish is True and pieces.calls == [] and len(window.calls) > 1200


def test_a_loop_with_pieces_does_what_one_without_them_does(path, tmp_path):
    loops = []
    for name, pieces in (("plain.json", {}), ("pieces.json", {"pieces": FakePieces()})):
        store.save(tmp_path / name, RESTED_TAMA, NOON)
        window = FakeWindow()
        loop = Loop(window, tmp_path / name, random.Random(0), Pointer(900.0), **pieces)
        loop.start(NOON)
        now = run(loop, NOON, 100)
        loop.chase(True)
        now = run(loop, now, 20)
        seen = (facts(loop), loop.rate, loop.can_chase, loop.chasing, loop.name)
        loop.quit(now)
        loops.append((window.calls, seen, (tmp_path / name).read_bytes()))
    assert loops[0] == loops[1] and loops[0][1][2:] == (True, True, "Tama")
    assert len(loops[0][0]) > 100


class StandIn:
    """In Piece's place in the loop: writes down how each one was made, and
    says it stands when the class is told so."""

    made = []
    stands = False
    beside = []
    away = []

    def __init__(self, name, x_range):
        self.name = name
        self.made.append((name, x_range))

    @property
    def standing(self):
        return self.stands

    def place_beside(self, x):
        """Writes down the name and the place, and this one stands from now on."""
        self.beside.append((self.name, x))
        self.stands = True

    def put_away(self):
        """Writes down the name, and this one does not stand from now on."""
        self.away.append(self.name)
        self.stands = False


@pytest.fixture
def stand_in(monkeypatch):
    monkeypatch.setattr(StandIn, "made", [])
    monkeypatch.setattr(StandIn, "stands", False)
    monkeypatch.setattr(StandIn, "beside", [])
    monkeypatch.setattr(StandIn, "away", [])
    monkeypatch.setattr("deskcat.loop.Piece", StandIn)
    return StandIn


def furnished(path, pieces=True, screen=BOUNDS):
    """A loop that has not started, its window and the screen's pieces it was
    handed: None for a loop without."""
    store.save(path, TAMA, NOON)
    window, pieces = FakeWindow(screen), FakePieces() if pieces else None
    return Loop(window, path, random.Random(0), pieces=pieces), window, pieces


def life(loop):
    """Takes the loop through all it can be, and says where it is."""
    yield "before the start"
    loop.start(NOON)
    yield "started"
    now = run(loop, NOON, 5)
    yield "running"
    loop.quit(now)
    yield "after the quit"


WITH_AND_WITHOUT = pytest.mark.parametrize("pieces", [True, False], ids=["with pieces", "without"])


@WITH_AND_WITHOUT
def test_the_bed_does_not_stand_before_the_start_running_or_after_the_quit(path, pieces):
    loop, _, pieces = furnished(path, pieces)
    for where in life(loop):
        assert loop.standing("bed") is False, where
    assert where == "after the quit" and (pieces is None or pieces.calls == [])


@WITH_AND_WITHOUT
@pytest.mark.parametrize("name", ["post", "Bed", "", None, 3, ["bed"]], ids=repr)
def test_standing_refuses_a_name_that_is_no_piece_whatever_the_loop_is_doing_and_says_the_name(path, pieces, name):
    loop, _, pieces = furnished(path, pieces)
    for where in life(loop):
        with pytest.raises(ValueError) as refused:
            loop.standing(name)
        assert f"not {name!r}" in str(refused.value), where
    assert where == "after the quit" and (pieces is None or pieces.calls == [])


@pytest.mark.parametrize(("screen", "x_range"), [(BOUNDS, (0, 1000)), ((100, 700, 300), (100, 700))])
def test_a_piece_is_made_for_each_name_in_the_table_with_the_worlds_x_range_at_the_start_and_only_then(
    path, stand_in, monkeypatch, screen, x_range
):
    monkeypatch.setitem(PIECES, "post", BED)
    loop, _, pieces = furnished(path, screen=screen)
    assert stand_in.made == [] and loop.standing("post") is False
    loop.start(NOON)
    made = [("bed", x_range), ("post", x_range)]
    assert stand_in.made == made
    now = run(loop, NOON, 5)
    loop.start(now)
    assert stand_in.made == made and loop.standing("post") is False
    loop.quit(now)
    loop.start(now)
    assert stand_in.made == made and pieces.calls == []


def test_a_loop_without_pieces_makes_no_piece_and_says_none_stands(path, stand_in):
    stand_in.stands = True
    loop, _, _ = furnished(path, pieces=False)
    for where in life(loop):
        assert loop.standing("bed") is False and stand_in.made == [], where
    assert where == "after the quit"


def test_a_start_that_cannot_read_the_screen_makes_no_piece_and_the_next_one_makes_them_once(path, stand_in):
    loop, window, _ = furnished(path, screen=OSError("no screen"))
    with pytest.raises(OSError, match="no screen"):
        loop.start(NOON)
    assert stand_in.made == []
    window.screen = BOUNDS
    loop.start(NOON)
    assert stand_in.made == [("bed", (0, 1000))]


def test_standing_is_read_from_the_piece_each_time_while_the_loop_runs_and_is_false_after_the_quit(path, stand_in):
    loop, _, pieces = furnished(path)
    stand_in.stands = True
    assert loop.standing("bed") is False
    loop.start(NOON)
    assert loop.standing("bed") is True
    now = run(loop, NOON, 5)
    assert loop.standing("bed") is True
    stand_in.stands = False
    assert loop.standing("bed") is False
    # A real yes or no, whatever the piece gives.
    stand_in.stands = "yes"
    assert loop.standing("bed") is True
    loop.quit(now)
    assert loop.standing("bed") is False and pieces.calls == []


def test_a_bed_furnished_on_a_running_loop_with_pieces_stands_and_nothing_is_given_back(path):
    loop, _, pieces = furnished(path)
    loop.start(NOON)
    assert loop.standing("bed") is False
    assert loop.furnish("bed", True) is None
    assert loop.standing("bed") is True
    run(loop, NOON, 5)
    assert loop.standing("bed") is True and pieces.calls == []


def test_the_piece_is_placed_beside_the_cat_where_it_is_at_that_moment_once_and_not_again_while_it_stands(
    path, stand_in
):
    store.save(path, TAMA, NOON)
    loop = Loop(FakeWindow(), path, Rigged(WANDER, 0.9), pieces=FakePieces())
    loop.start(NOON)
    now = NOON
    while loop.cat.x < 400:
        now = run(loop, now, 1)
        assert now < NOON + MINUTE, "never walked"
    assert stand_in.beside == []
    there = loop.cat.x
    loop.furnish("bed", True)
    assert stand_in.beside == [("bed", there)] and 400 <= there < 900
    loop.furnish("bed", True)
    run(loop, now, 20)
    assert loop.cat.x > there
    loop.furnish("bed", True)
    assert stand_in.beside == [("bed", there)]


def lifted(pet):
    pet.pick_up()
    pet.drag_to(700, 200)


@pytest.mark.parametrize("what", [None, Cat.nap, Cat.chase, Cat.poke, lifted], ids=["idle", "nap", "chase", "poke", "held"])
def test_the_piece_is_placed_whatever_the_cat_is_doing_and_the_cat_is_not_touched(path, stand_in, what):
    store.save(path, RESTED_TAMA, NOON)
    loop = Loop(FakeWindow(), path, random.Random(0), Pointer(900.0), FakePieces())
    loop.start(NOON)
    if what is not None:
        what(loop.cat)
    pet = loop.cat
    before = (facts(loop), pet.asleep, pet.chasing, pet.held, pet.sitting, loop.rate)
    loop.furnish("bed", True)
    assert stand_in.beside == [("bed", 700 if what is lifted else 300)]
    assert (facts(loop), pet.asleep, pet.chasing, pet.held, pet.sitting, loop.rate) == before and loop.cat is pet


def test_furnishing_before_the_start_or_after_the_quit_does_nothing_and_raises_nothing(path, stand_in):
    loop, window, pieces = furnished(path)
    assert loop.furnish("bed", True) is None
    assert (stand_in.beside, stand_in.made, window.calls, loop.cat) == ([], [], [], None)
    loop.start(NOON)
    now = run(loop, NOON, 5)
    assert stand_in.beside == [] and loop.standing("bed") is False
    loop.quit(now)
    seen = list(window.calls)
    assert loop.furnish("bed", True) is None
    assert stand_in.beside == [] and window.calls == seen and pieces.calls == []


@pytest.mark.parametrize("real", [True, False], ids=["the real piece", "the stand-in"])
def test_furnishing_a_loop_without_pieces_does_nothing_raises_nothing_and_nothing_stands(path, request, real):
    stand_in = None if real else request.getfixturevalue("stand_in")
    loop, _, _ = furnished(path, pieces=False)
    for where in life(loop):
        assert loop.furnish("bed", True) is None, where
        assert loop.standing("bed") is False, where
        assert real or (stand_in.made, stand_in.beside) == ([], []), where
    assert where == "after the quit"


def test_a_name_the_table_got_after_the_start_is_furnished_with_nothing_and_raises_nothing(path, monkeypatch):
    loop, _, _ = furnished(path)
    loop.start(NOON)
    monkeypatch.setitem(PIECES, "post", BED)
    assert loop.furnish("post", True) is None
    assert (loop.standing("post"), loop.standing("bed")) == (False, False)


@WITH_AND_WITHOUT
@pytest.mark.parametrize("name", ["post", "Bed", "", None, 3, ["bed"]], ids=repr)
def test_furnish_refuses_a_name_that_is_no_piece_whatever_the_loop_is_doing_and_says_the_name(path, pieces, name):
    loop, _, pieces = furnished(path, pieces)
    for where in life(loop):
        with pytest.raises(ValueError) as refused:
            loop.furnish(name, True)
        assert f"not {name!r}" in str(refused.value), where
        assert loop.standing("bed") is False, where
    assert where == "after the quit" and (pieces is None or pieces.calls == [])


def test_furnishing_asks_nothing_of_the_window_or_the_screens_pieces_draws_no_number_and_writes_no_file(path):
    window, pieces, rng = FakeWindow(), FakePieces(), random.Random(0)
    loop = Loop(window, path, rng, pieces=pieces)
    loop.start(NOON)
    now = run(loop, NOON, 5)
    seen, drawn = list(window.calls), rng.getstate()
    loop.furnish("bed", True)
    loop.furnish("bed", True)
    assert loop.standing("bed") is True
    assert (window.calls, pieces.calls, rng.getstate()) == (seen, [], drawn)
    # A first run: nothing was saved yet, and the furnishing is no reason to.
    assert not path.exists() and loop.save_error is None
    run(loop, now, 5)
    assert not path.exists()


def test_a_furnished_loop_and_one_that_is_not_have_the_same_cat_window_and_file_after_the_same_ticks(tmp_path):
    loops = []
    for name, furnish in (("plain.json", False), ("furnished.json", True)):
        store.save(tmp_path / name, RESTED_TAMA, NOON)
        window, pieces = FakeWindow(), FakePieces()
        loop = Loop(window, tmp_path / name, random.Random(0), Pointer(900.0), pieces)
        loop.start(NOON)
        now = run(loop, NOON, 300)
        if furnish:
            loop.furnish("bed", True)
        assert loop.standing("bed") is furnish
        now = run(loop, now, 300)
        loop.chase(True)
        now = run(loop, now, 20)
        seen = (facts(loop), loop.rate, loop.chasing, loop.name)
        loop.quit(now)
        loops.append((window.calls, seen, pieces.calls, (tmp_path / name).read_bytes()))
    assert loops[0] == loops[1] and loops[0][2] == [] and len(loops[0][0]) > 600


def strolling(path):
    """A running loop with pieces whose cat walks from 300 to 900, and the time: the cat is past 400."""
    store.save(path, TAMA, NOON)
    loop = Loop(FakeWindow(), path, Rigged(WANDER, 0.9), pieces=FakePieces())
    loop.start(NOON)
    now = NOON
    while loop.cat.x < 400:
        now = run(loop, now, 1)
        assert now < NOON + MINUTE, "never walked"
    return loop, now


def test_a_furnished_bed_that_is_taken_away_does_not_stand_and_stands_again_when_it_is_put_out_again(path):
    loop, now = strolling(path)
    loop.furnish("bed", True)
    assert loop.standing("bed") is True
    assert loop.furnish("bed", False) is None
    assert loop.standing("bed") is False
    there = loop.cat.x
    run(loop, now, 20)
    assert loop.standing("bed") is False and loop.cat.x > there
    loop.furnish("bed", True)
    assert loop.standing("bed") is True


def test_a_standing_piece_is_put_away_once_and_one_that_does_not_stand_is_not_asked_at_all(path, stand_in):
    loop, now = strolling(path)
    loop.furnish("bed", False)
    assert (stand_in.away, stand_in.beside) == ([], [])
    loop.furnish("bed", True)
    loop.furnish("bed", False)
    assert stand_in.away == ["bed"]
    loop.furnish("bed", False)
    run(loop, now, 5)
    loop.furnish("bed", False)
    assert stand_in.away == ["bed"] and len(stand_in.beside) == 1


def test_a_piece_put_out_again_is_placed_beside_the_cat_where_it_is_at_that_later_moment(path, stand_in):
    loop, now = strolling(path)
    first = loop.cat.x
    loop.furnish("bed", True)
    run(loop, now, 20)
    loop.furnish("bed", False)
    later = loop.cat.x
    loop.furnish("bed", True)
    assert stand_in.beside == [("bed", first), ("bed", later)] and first < later
    assert stand_in.away == ["bed"]


@pytest.mark.parametrize("what", [None, Cat.nap, Cat.chase, Cat.poke, lifted], ids=["idle", "nap", "chase", "poke", "held"])
def test_the_piece_is_put_away_whatever_the_cat_is_doing_and_the_cat_is_not_touched(path, stand_in, what):
    store.save(path, RESTED_TAMA, NOON)
    loop = Loop(FakeWindow(), path, random.Random(0), Pointer(900.0), FakePieces())
    loop.start(NOON)
    loop.furnish("bed", True)
    if what is not None:
        what(loop.cat)
    pet = loop.cat
    before = (facts(loop), pet.asleep, pet.chasing, pet.held, pet.sitting, loop.rate)
    loop.furnish("bed", False)
    assert stand_in.away == ["bed"] and loop.standing("bed") is False
    assert (facts(loop), pet.asleep, pet.chasing, pet.held, pet.sitting, loop.rate) == before and loop.cat is pet


def test_taking_away_before_the_start_or_after_the_quit_does_nothing_and_raises_nothing(path, stand_in):
    loop, window, pieces = furnished(path)
    assert loop.furnish("bed", False) is None
    assert (stand_in.away, stand_in.made, window.calls, loop.cat) == ([], [], [], None)
    loop.start(NOON)
    loop.furnish("bed", True)
    now = run(loop, NOON, 5)
    loop.quit(now)
    seen = list(window.calls)
    # It stood when the loop was quit, and is not put away after it.
    assert loop.furnish("bed", False) is None
    assert stand_in.away == [] and window.calls == seen and pieces.calls == []


@pytest.mark.parametrize("real", [True, False], ids=["the real piece", "the stand-in"])
def test_taking_away_from_a_loop_without_pieces_does_nothing_and_raises_nothing(path, request, real):
    stand_in = None if real else request.getfixturevalue("stand_in")
    loop, _, _ = furnished(path, pieces=False)
    for where in life(loop):
        assert loop.furnish("bed", False) is None, where
        assert loop.standing("bed") is False, where
        assert real or (stand_in.made, stand_in.beside, stand_in.away) == ([], [], []), where
    assert where == "after the quit"


@WITH_AND_WITHOUT
@pytest.mark.parametrize("name", ["post", "Bed", "", None, 3, ["bed"]], ids=repr)
def test_taking_away_refuses_a_name_that_is_no_piece_whatever_the_loop_is_doing_and_says_the_name(path, pieces, name):
    loop, _, pieces = furnished(path, pieces)
    for where in life(loop):
        with pytest.raises(ValueError) as refused:
            loop.furnish(name, False)
        assert f"not {name!r}" in str(refused.value), where
    assert where == "after the quit" and (pieces is None or pieces.calls == [])


def test_taking_away_asks_nothing_of_the_window_or_the_screens_pieces_draws_no_number_and_writes_no_file(path):
    window, pieces, rng = FakeWindow(), FakePieces(), random.Random(0)
    loop = Loop(window, path, rng, pieces=pieces)
    loop.start(NOON)
    now = run(loop, NOON, 5)
    loop.furnish("bed", True)
    seen, drawn = list(window.calls), rng.getstate()
    loop.furnish("bed", False)
    loop.furnish("bed", False)
    assert loop.standing("bed") is False
    assert (window.calls, pieces.calls, rng.getstate()) == (seen, [], drawn)
    # A first run: nothing was saved yet, and the taking away is no reason to.
    assert not path.exists() and loop.save_error is None
    run(loop, now, 5)
    assert not path.exists()


def test_a_loop_that_furnishes_and_takes_away_and_one_that_does_neither_have_the_same_cat_window_and_file(tmp_path):
    loops = []
    for name, furnish in (("plain.json", False), ("furnished.json", True)):
        store.save(tmp_path / name, RESTED_TAMA, NOON)
        window, pieces = FakeWindow(), FakePieces()
        loop = Loop(window, tmp_path / name, random.Random(0), Pointer(900.0), pieces)
        loop.start(NOON)
        now = run(loop, NOON, 300)
        if furnish:
            loop.furnish("bed", True)
        now = run(loop, now, 300)
        if furnish:
            loop.furnish("bed", False)
        assert loop.standing("bed") is False
        now = run(loop, now, 300)
        loop.chase(True)
        now = run(loop, now, 20)
        seen = (facts(loop), loop.rate, loop.chasing, loop.name)
        loop.quit(now)
        loops.append((window.calls, seen, pieces.calls, (tmp_path / name).read_bytes()))
    assert loops[0] == loops[1] and loops[0][2] == [] and len(loops[0][0]) > 900
