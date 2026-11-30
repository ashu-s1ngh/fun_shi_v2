import json
import random
from dataclasses import replace
from datetime import date, datetime, timedelta

import pytest

from deskcat import store
from deskcat.brain import IDLE, SLEEP, WANDER
from deskcat.cat import Cat
from deskcat.loop import ASLEEP_RATE, AWAKE_RATE, LONGEST_TICK, SAVE_SECONDS, Loop
from deskcat.needs import Energy
from deskcat.personality import Personality
from deskcat.sprites import ANIMATIONS, ORANGE_TABBY, to_rgba
from deskcat.store import State
from deskcat.world import World

from .test_cat import Rigged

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
