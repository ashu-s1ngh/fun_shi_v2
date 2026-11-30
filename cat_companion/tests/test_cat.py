import math
import random
from datetime import datetime, timedelta

import pytest

from deskcat.brain import IDLE, SLEEP, WANDER, Brain
from deskcat.cat import Cat
from deskcat.needs import Energy
from deskcat.personality import Personality
from deskcat.sprites import ANIMATIONS, mirror
from deskcat.world import World

from .test_brain import twin_of

NOON = datetime(2026, 11, 28, 12, 0, 0)
BOUNDS = (0, 1000, 500)
BUSY = {"dragged", "fall", "land"}


class Rigged(random.Random):
    """Takes the wanted state whenever the brain offers it, and makes every
    other draw the same number: `luck` 0.5 is a 6.5 s idle, a target in the
    middle of the bounds and no sitting down."""

    def __init__(self, wants, luck=0.5):
        super().__init__(0)
        self.wants, self.luck = wants, luck

    def choices(self, population, weights):
        return [self.wants if self.wants in population else population[0]]

    def random(self):
        return self.luck


def cat(seed=0, x=None, y=0.0, energy=100.0, rng=None):
    return Cat(World(BOUNDS, x, y), rng or random.Random(seed), energy)


def walker(x, luck):
    """A cat on its way from x to 1000 * luck."""
    pet = cat(x=x, rng=Rigged(WANDER, luck))
    run_until(pet, "walk")
    return pet


def facts(pet):
    return (pet.animation, pet.frame, pet.x, pet.y, pet.energy, pet.asleep, pet.held, pet.sitting)


def run(pet, ticks, now=NOON):
    """What the cat showed after each tick."""
    seen = []
    for _ in range(ticks):
        pet.tick(0.1, now)
        seen.append(pet.animation)
    return seen


def run_until(pet, animation, now=NOON):
    seen = []
    while pet.animation != animation:
        seen += run(pet, 1, now)
        assert len(seen) < 5000, f"never showed {animation}"
    return seen


def hour(seed):
    pet, start, seen = cat(seed), datetime(2026, 11, 28, 9, 0, 0), []
    for tick in range(36_000):
        pet.tick(0.1, start + timedelta(seconds=tick / 10))
        seen.append(facts(pet))
    return seen


def test_starts_standing_idle_on_the_ground_and_free():
    pet = cat(x=300, energy=70)
    assert facts(pet) == ("idle", ANIMATIONS["idle"].frames[0], 300, 0, 70, False, False, False)


def test_a_simulated_hour_stays_on_screen_and_on_the_ground_and_includes_a_nap():
    seen = hour(0)
    assert all(0 <= x <= 1000 and y == 0 for _, _, x, y, *_ in seen)
    assert {name for name, *_ in seen} == {"idle", "sit", "walk", "sleep"} < set(ANIMATIONS)
    assert all(0 <= energy <= 100 for *_, energy, _, _, _ in seen)


def test_the_same_seed_gives_the_same_hour_twice():
    assert hour(1) == hour(1) != hour(2)


@pytest.mark.parametrize("seconds", [0, -1, math.nan])
def test_time_going_backwards_or_standing_still_changes_nothing(seconds):
    pet = walker(100, 0.9)
    for change in (lambda: None, pet.nap, pet.pick_up, lambda: pet.drop(300, 200)):
        change()
        before = facts(pet)
        pet.tick(seconds, NOON)
        assert facts(pet) == before


def test_picking_up_shows_dragged_and_nothing_else_moves():
    pet = walker(100, 0.9)
    pet.pick_up()
    pet.pick_up()
    assert run(pet, 600) == ["dragged"] * 600
    assert (pet.x, pet.y, pet.held) == (100 + World.WALK_SPEED * 0.1, 0, True)


def test_drag_to_moves_a_held_cat_inside_the_screen_and_is_ignored_otherwise():
    pet = cat(x=500)
    pet.drag_to(100, 300)
    assert (pet.x, pet.y) == (500, 0)
    pet.pick_up()
    pet.drag_to(100, 300)
    assert (pet.x, pet.y, pet.animation) == (100, 300, "dragged")
    pet.drag_to(-50, 9000)
    assert run(pet, 5) == ["dragged"] * 5
    assert (pet.x, pet.y) == (0, 500)


def test_a_drop_from_a_height_falls_shows_all_of_land_once_then_stands_idle():
    pet = cat()
    pet.pick_up()
    pet.drop(300, 200)
    assert (pet.animation, pet.held, pet.y) == ("fall", False, 200)
    names, frames, heights = [], [], []
    for _ in range(12):
        names += run(pet, 1)
        frames.append(pet.frame)
        heights.append(pet.y)
    falls = names.index("land")
    assert falls > 2 and names == ["fall"] * falls + ["land", "land"] + ["idle"] * (10 - falls)
    assert frames[falls : falls + 2] == list(ANIMATIONS["land"].frames)
    assert heights[:falls] == sorted(heights[:falls], reverse=True) and heights[falls - 1] > 0
    assert (pet.x, heights[falls:]) == (300, [0] * (12 - falls))


def test_a_drop_on_the_ground_stands_idle_at_once_and_a_free_cat_cannot_be_dropped():
    pet = cat(x=500)
    pet.drop(300, 200)
    assert (pet.animation, pet.x, pet.y) == ("idle", 500, 0)
    pet.pick_up()
    pet.drop(300, 0)
    assert (pet.animation, pet.x, pet.y, pet.held) == ("idle", 300, 0, False)
    assert run(pet, 20) == ["idle"] * 20


def test_a_cat_that_starts_in_the_air_falls_and_lands():
    pet = cat(y=200)
    assert pet.animation == "fall"
    assert set(run_until(pet, "idle")) == {"fall", "land", "idle"}


def test_a_cat_caught_while_landing_can_be_put_down_standing():
    pet = cat(y=200)
    run_until(pet, "land")
    pet.pick_up()
    assert pet.animation == "dragged"
    pet.drop(300, 0)
    assert run(pet, 20) == ["idle"] * 20


def test_picking_up_wakes_a_sleeping_cat_and_ends_a_walk():
    sleeper, stroller = cat(), walker(100, 0.9)
    sleeper.nap()
    for pet in (sleeper, stroller):
        pet.pick_up()
        pet.drop(300, 0)
        assert (pet.animation, pet.asleep) == ("idle", False)
        assert run(pet, 20) == ["idle"] * 20


def test_nap_puts_the_cat_to_sleep_and_poke_wakes_it_standing():
    pet = cat()
    pet.poke()
    pet.nap()
    assert (pet.animation, pet.asleep, pet.sitting) == ("sleep", True, False)
    assert run(pet, 599) == ["sleep"] * 599
    pet.poke()
    assert (pet.animation, pet.asleep, pet.sitting) == ("idle", False, False)


def test_poke_sits_an_idle_cat_down_and_stands_it_up_again():
    pet = cat()
    pet.poke()
    assert (pet.animation, pet.sitting) == ("sit", True)
    assert run(pet, 20) == ["sit"] * 20
    pet.poke()
    assert (pet.animation, pet.sitting) == ("idle", False)


def test_poke_stops_a_walking_cat_and_sits_it_down():
    pet = walker(100, 0.9)
    where = pet.x
    pet.poke()
    assert (pet.animation, pet.sitting) == ("sit", True)
    assert run(pet, 20) == ["sit"] * 20 and pet.x == where


@pytest.mark.parametrize("action", [Cat.nap, Cat.poke])
def test_nap_and_poke_are_ignored_while_held_falling_or_landing(action):
    pet = cat()
    pet.pick_up()
    phases = []
    while pet.animation in BUSY and len(phases) < 50:
        if len(phases) == 3:
            pet.drop(300, 200)
        phases.append(pet.animation)
        action(pet)
        assert (pet.animation, pet.asleep, pet.sitting) == (phases[-1], False, False)
        pet.tick(0.1, NOON)
    assert set(phases) == BUSY
    assert run(pet, 20) == ["idle"] * 20


def test_sitting_ends_when_the_cat_sleeps_is_picked_up_or_walks():
    napper, carried, stroller = cat(), cat(), cat(x=100, rng=Rigged(WANDER, 0.9))
    for pet in (napper, carried, stroller):
        pet.poke()
        assert pet.sitting
    napper.nap()
    carried.pick_up()
    run_until(stroller, "walk")
    assert not (napper.sitting or carried.sitting or stroller.sitting)
    napper.poke()
    carried.drop(300, 0)
    assert (napper.animation, carried.animation) == ("idle", "idle")


def test_the_walk_faces_the_way_it_goes_and_sleep_always_faces_right():
    walk, idle, sleep = (ANIMATIONS[name].frames for name in ("walk", "idle", "sleep"))
    assert walker(100, 0.9).frame == walk[0]
    pet = walker(900, 0.1)
    assert pet.frame == mirror(walk[0])
    pet.nap()
    assert pet.frame == sleep[0]
    run(pet, 10)
    assert pet.frame == sleep[1]
    pet.poke()
    assert pet.frame == mirror(idle[0])


@pytest.mark.parametrize(("luck", "after"), [(0.33, "sit"), (0.34, "idle")])
def test_a_walk_that_arrives_ends_on_that_tick_and_the_cat_may_sit_down(luck, after):
    pet = walker(500, luck)
    shown = []
    while pet.x != 1000 * luck and len(shown) < 200:
        shown += run(pet, 1)
    assert shown[:-1] == ["walk"] * (len(shown) - 1) and 20 < len(shown) < 200
    assert (shown[-1], pet.sitting) == (after, after == "sit")


def test_a_walk_that_runs_out_of_time_may_end_with_the_cat_sitting_too():
    rng = Rigged(WANDER, 0.1)
    pet = Cat(World((0, 5000, 0), 5000), rng)
    run_until(pet, "walk")
    rng.wants = IDLE
    x = pet.x
    pet.tick(200, NOON)
    assert (pet.animation, pet.sitting) == ("sit", True)
    assert pet.x == x > 500


def test_a_walk_too_short_to_see_may_end_with_the_cat_sitting_too():
    pet = Cat(World((40, 40, 0)), Rigged(WANDER, 0.1))
    assert set(run_until(pet, "sit")) == {"idle", "sit"}


def test_energy_rises_while_the_cat_sleeps_and_falls_otherwise():
    pet = cat(energy=50)
    pet.nap()
    assert run(pet, 300) == ["sleep"] * 300
    assert pet.energy == pytest.approx(50 + Energy.RISE_PER_MINUTE / 2)
    pet.poke()
    assert run(pet, 30) == ["idle"] * 30
    assert pet.energy == pytest.approx(55 - Energy.FALL_PER_MINUTE / 20)
    pet.pick_up()
    run(pet, 600)
    assert pet.energy == pytest.approx(54.9 - Energy.FALL_PER_MINUTE)


def test_the_brain_waits_while_the_cat_is_held_falling_or_landing():
    free = run_until(cat(x=100, rng=Rigged(WANDER)), "walk")
    assert free[:-1] == ["idle"] * (len(free) - 1) and len(free) in (65, 66)
    pet = cat(x=100, rng=Rigged(WANDER))
    pet.pick_up()
    held = run(pet, 600)
    pet.drop(300, 200)
    seen = held + run_until(pet, "walk")
    assert [name for name in seen if name not in BUSY] == free
    assert {name for name in seen if name in BUSY} == BUSY


@pytest.mark.parametrize(
    ("clock", "sleeps"),
    [((6, 59, 59), True), ((7, 0, 0), False), ((20, 59, 59), False), ((21, 0, 0), True), ((23, 59, 59), True)],
)
def test_the_time_of_day_reaches_the_brain(clock, sleeps):
    pet = cat(energy=90, rng=Rigged(SLEEP))
    seen = run(pet, 70, datetime(2026, 11, 28, *clock))
    assert ("sleep" in seen) == sleeps


def test_catch_up_rests_the_cat_and_set_bounds_brings_it_back_on_screen():
    pet = cat(x=900, y=400, energy=40)
    pet.catch_up(90)
    assert pet.energy == 40 + 1.5 * Energy.RISE_PER_MINUTE
    pet.set_bounds((0, 600, 0))
    assert (pet.x, pet.y, pet.animation) == (600, 0, "idle")


class Listening(Rigged):
    """Also writes down the weights the brain offers at each choice."""

    def __init__(self, wants):
        super().__init__(wants)
        self.offered = []

    def choices(self, population, weights):
        self.offered.append(dict(zip(population, weights)))
        return super().choices(population, weights)


def first_offer(*personality):
    """The weights at the first choice of a cat with 50 energy, by day."""
    rng = Listening(IDLE)
    run(Cat(World(BOUNDS), rng, 50, *personality), 70)
    assert len(rng.offered) == 1
    return rng.offered[0]


def test_the_cats_brain_draws_with_the_personality_the_cat_was_given():
    plain, lazy_and_playful = first_offer(), first_offer(Personality(lazy=1.0, playful=1.0, shy=0.5))
    assert plain[WANDER] == 2 and lazy_and_playful[WANDER] == 3
    assert lazy_and_playful[SLEEP] == 1.5 * plain[SLEEP] > 0
    assert first_offer(None) == first_offer(Personality(0.5, 0.5, 0.5)) == plain


def test_a_cat_says_which_personality_it_was_given_and_keeps_it():
    lazy = Personality(1.0, 0.5, 0.5)
    pet = Cat(World(BOUNDS), random.Random(0), personality=lazy)
    assert pet.personality is lazy
    assert cat().personality is None
    with pytest.raises(AttributeError):
        pet.personality = Personality(0.5, 0.5, 0.5)
    assert pet.personality is lazy


@pytest.mark.parametrize("wrong", [{"lazy": 0.5, "playful": 0.5, "shy": 0.5}, 0.5, "lazy"])
def test_a_personality_that_is_not_one_is_refused_when_the_cat_is_made(wrong):
    rng = random.Random(0)
    before = rng.getstate()
    with pytest.raises(ValueError, match="^personality must be"):
        Cat(World(BOUNDS), rng, 100.0, wrong)
    assert rng.getstate() == before


@pytest.mark.parametrize(
    "energy, pace",
    [(50, 1.0), (75, 1.0), (100, 1.0), (101, 1.0), (1e9, 1.0), (35, 0.8), (20, 0.6), (10, 0.6), (0, 0.6), (-1, 0.6)],
)
def test_the_pace_is_full_when_half_rested_slowest_when_tired_and_between_in_between(energy, pace):
    assert Cat.pace_at(energy) == pytest.approx(pace)
    assert (Cat.RESTED_PACE_FROM, Cat.SLOWEST_PACE) == (50.0, 0.6)


def test_the_pace_rises_evenly_from_tired_to_half_rested_and_never_falls():
    paces = [Cat.pace_at(energy) for energy in range(101)]
    rises = [after - before for before, after in zip(paces, paces[1:])]
    assert rises[20:50] == pytest.approx([0.4 / 30] * 30)
    assert rises[:20] == [0] * 20 and rises[50:] == [0] * 50


def test_the_slowest_walk_still_crosses_the_ground_in_its_time():
    assert all(Cat.pace_at(energy) * World.WALK_SPEED > Brain.WANDER_PACE for energy in range(101))


def test_the_slow_end_of_the_pace_is_where_the_brain_says_tired_is(monkeypatch):
    monkeypatch.setattr(Brain, "TIRED", 40.0)
    assert Cat.pace_at(40) == Cat.pace_at(30) == 0.6
    assert Cat.pace_at(45) == pytest.approx(0.8)
    assert Cat.pace_at(50) == 1.0


@pytest.mark.parametrize("wrong", [True, math.nan, math.inf, -math.inf, "50", None])
def test_an_energy_that_is_not_a_number_has_no_pace(wrong):
    with pytest.raises(ValueError, match="^energy must be a number"):
        Cat.pace_at(wrong)


def stroller(energy, x=0.0, luck=0.9):
    """A cat on its way from x to 1000 * luck that began with this energy and
    spent a little of it standing about first."""
    pet = cat(x=x, energy=energy, rng=Rigged(WANDER, luck))
    run_until(pet, "walk")
    return pet


def stride(pet):
    """How far one more tick takes a walking cat, as a share of the full walk."""
    x = pet.x
    assert run(pet, 1) == ["walk"]
    return (pet.x - x) / (World.WALK_SPEED * 0.1)


@pytest.mark.parametrize("energy", [100, 75, 51])
def test_a_cat_that_is_half_rested_or_more_walks_at_the_full_pace(energy):
    pet = stroller(energy)
    assert [stride(pet) for _ in range(20)] == pytest.approx([1.0] * 20) and pet.energy > 50


def test_a_cat_between_tired_and_half_rested_walks_at_the_pace_of_its_energy():
    pet = stroller(35.4)
    share = stride(pet)
    assert share == pytest.approx(Cat.pace_at(pet.energy)) and share == pytest.approx(0.8, abs=0.005)


def test_a_cat_that_is_tired_walks_at_the_slowest_pace():
    pet = stroller(20.5)
    first = stride(pet)
    while pet.energy > 20:
        stride(pet)
    assert first > 0.601 and [stride(pet) for _ in range(20)] == pytest.approx([0.6] * 20)


def test_a_cat_that_tires_on_its_way_slows_on_the_very_tick_it_does():
    pet = stroller(50.5)
    while pet.energy >= 50:
        before, share = pet.energy, stride(pet)
        assert share == pytest.approx(Cat.pace_at(pet.energy))
    assert before > 50 > pet.energy and share < 1.0
    later = [share] + [stride(pet) for _ in range(20)]
    assert later == sorted(set(later), reverse=True)


def test_a_tired_cat_still_crosses_all_of_the_ground_and_stops_on_its_target():
    pet = stroller(20.5, luck=1.0)
    xs = [pet.x]
    while pet.animation == "walk":
        run(pet, 1)
        xs.append(pet.x)
    assert xs == sorted(xs) and len(xs) > 1000 / (World.WALK_SPEED * 0.1)
    assert (xs[-1], pet.animation) == (1000, "idle") and pet.energy < 20


@pytest.mark.parametrize("energy", [100, 35.4, 20.4])
def test_a_cat_that_is_held_falling_or_asleep_is_not_walked_at_any_pace(energy):
    held, falling, asleep = (stroller(energy, x=100) for _ in range(3))
    held.pick_up()
    falling.pick_up()
    falling.drop(300, 400)
    asleep.nap()
    for pet, shows in ((held, "dragged"), (falling, "fall"), (asleep, "sleep")):
        x = pet.x
        assert run(pet, 3) == [shows] * 3 and pet.x == x


def a_cat(doing, energy=100.0):
    """A cat that shows this (idle, sit, walk or sleep) and its generator: a real one, so that a draw is seen."""
    for seed in range(50):
        rng = random.Random(seed)
        pet = cat(x=100, energy=energy, rng=rng)
        if doing == "sit":
            pet.poke()
        elif doing == "sleep":
            pet.nap()
        elif doing == "walk":
            run(pet, 110)
        if pet.animation == doing:
            return pet, rng
    raise AssertionError(f"no seed gives a cat that shows {doing}")


each_start = pytest.mark.parametrize("doing", ["idle", "sit", "walk", "sleep"])


@each_start
def test_a_cat_told_to_chase_is_up_awake_and_chasing_at_once_and_nothing_is_drawn(doing):
    pet, rng = a_cat(doing)
    before, where = rng.getstate(), (pet.x, pet.y, pet.energy, pet.held)
    assert not pet.chasing
    pet.chase()
    assert (pet.chasing, pet.sitting, pet.asleep, pet.animation) == (True, False, False, "idle")
    assert rng.getstate() == before and (pet.x, pet.y, pet.energy, pet.held) == where


def test_chase_is_ignored_while_held_falling_or_landing():
    rng = random.Random(0)
    pet = cat(rng=rng)
    pet.pick_up()
    phases = []
    while pet.animation in BUSY and len(phases) < 50:
        if len(phases) == 3:
            pet.drop(300, 200)
        phases.append(pet.animation)
        before = (facts(pet), rng.getstate())
        pet.chase()
        assert (facts(pet), rng.getstate()) == before and not pet.chasing
        pet.tick(0.1, NOON)
    assert set(phases) == BUSY
    assert run(pet, 20) == ["idle"] * 20 and not pet.chasing


def test_a_chase_asked_for_in_the_middle_of_one_still_ends_a_minute_after_the_first():
    pet, rng = a_cat("idle")
    pet.chase()
    pet.tick(30, NOON)
    before = (facts(pet), rng.getstate())
    pet.chase()
    assert (facts(pet), rng.getstate()) == before and pet.chasing
    pet.tick(29.5, NOON)
    assert pet.chasing
    pet.tick(0.5, NOON)
    assert not pet.chasing


@each_start
def test_a_chasing_cat_stands_where_it_is_for_its_minute_and_then_wins_and_sits_by_one_draw(doing):
    pet, rng = a_cat(doing)
    pet.chase()
    x, energy, twin = pet.x, pet.energy, twin_of(rng)
    for _ in range(119):
        pet.tick(0.5, NOON)
        assert (pet.chasing, pet.animation, pet.sitting, pet.x, pet.y) == (True, "idle", False, x, 0)
    assert rng.getstate() == twin.getstate()
    pet.tick(0.5, NOON)
    assert (pet.chasing, pet.animation, pet.sitting, pet.asleep, pet.x) == (False, WIN, False, False, x)
    # The idle's length and nothing else: no draw by weight, and none for sitting down.
    twin.uniform(*Brain.IDLE_SECONDS)
    assert rng.getstate() == twin.getstate()
    # As an awake cat's, for the whole minute, whatever it did before.
    assert pet.energy == pytest.approx(energy - Energy.FALL_PER_MINUTE)
    assert run(pet, WIN_TICKS + 27) == [WIN] * (WIN_TICKS - 1) + ["sit"] * 28


def test_a_tired_cat_chases_too_and_is_not_asleep_on_the_tick_its_minute_ends():
    pet, _ = a_cat("sleep", energy=5.0)
    pet.chase()
    assert set(run(pet, 590)) == {"idle"} and pet.chasing
    assert set(run(pet, 20)) == {"idle", WIN, "sit"} and not pet.chasing
    # It sits through the idle it won, and only then is it under the tired cat's rule again.
    assert set(run_until(pet, "sleep")[:-1]) == {"sit"} and pet.energy < Brain.TIRED


def test_stop_chase_ends_a_chase_at_once_and_the_cat_stands():
    pet, rng = a_cat("sleep")
    pet.chase()
    pet.tick(20, NOON)
    twin = twin_of(rng)
    pet.stop_chase()
    assert (pet.chasing, pet.animation, pet.sitting, pet.asleep) == (False, "idle", False, False)
    twin.uniform(*Brain.IDLE_SECONDS)
    assert rng.getstate() == twin.getstate()
    assert run(pet, 29) == ["idle"] * 29


@each_start
def test_stop_chase_changes_nothing_and_draws_nothing_when_the_cat_is_not_chasing(doing):
    pet, rng = a_cat(doing)
    before = (facts(pet), rng.getstate())
    pet.stop_chase()
    assert (facts(pet), rng.getstate()) == before and pet.animation == doing


def test_the_menus_sleep_ends_a_chase():
    pet, _ = a_cat("idle")
    pet.chase()
    pet.tick(20, NOON)
    pet.nap()
    assert (pet.chasing, pet.asleep, pet.animation) == (False, True, "sleep")
    assert run(pet, 590) == ["sleep"] * 590 and not pet.chasing


def test_picking_up_a_chasing_cat_ends_the_chase_by_one_draw_and_it_is_held():
    pet, rng = a_cat("idle")
    pet.chase()
    pet.tick(20, NOON)
    twin = twin_of(rng)
    pet.pick_up()
    assert (pet.chasing, pet.held, pet.sitting, pet.animation) == (False, True, False, "dragged")
    # The length of the idle it is put down in, and nothing else.
    twin.uniform(*Brain.IDLE_SECONDS)
    assert rng.getstate() == twin.getstate()
    pet.pick_up()
    assert rng.getstate() == twin.getstate() and pet.held


@pytest.mark.parametrize("height", [200, 0])
def test_a_chase_ended_by_a_pick_up_is_not_taken_up_again_when_the_cat_is_put_down(height):
    pet, _ = a_cat("idle")
    pet.chase()
    pet.tick(20, NOON)
    pet.pick_up()
    assert run(pet, 50) == ["dragged"] * 50 and not pet.chasing
    pet.drop(300, height)
    assert (pet.chasing, pet.held, pet.animation) == (False, False, "fall" if height else "idle")
    seen = run_until(pet, "idle") if height else []
    assert set(seen) == ({"fall", "land", "idle"} if height else set())
    assert (pet.chasing, pet.sitting, pet.x, pet.y) == (False, False, 300, 0)
    # Well past the 40 seconds its minute had left, whether the brain waited while it was held or not.
    for _ in range(200):
        pet.tick(0.5, NOON)
        assert not pet.chasing


@pytest.mark.parametrize(("doing", "draws"), [("idle", 0), ("sit", 0), ("walk", 1), ("sleep", 1)])
def test_a_cat_that_is_not_chasing_is_picked_up_with_the_draws_it_always_was(doing, draws):
    pet, rng = a_cat(doing)
    twin = twin_of(rng)
    pet.pick_up()
    # None for a cat that stood or sat; the idle a walk or a sleep ends in for the others.
    for _ in range(draws):
        twin.uniform(*Brain.IDLE_SECONDS)
    assert rng.getstate() == twin.getstate()
    assert (pet.held, pet.chasing, pet.sitting, pet.animation) == (True, False, False, "dragged")


def test_a_click_does_nothing_to_a_chasing_cat_and_its_minute_ends_when_it_would_have():
    pet, rng = a_cat("idle")
    pet.chase()
    before = rng.getstate()
    for _ in range(119):
        shown = facts(pet)
        pet.poke()
        assert facts(pet) == shown and (pet.chasing, pet.sitting, pet.animation) == (True, False, "idle")
        pet.tick(0.5, NOON)
    pet.poke()
    assert pet.chasing and rng.getstate() == before
    pet.tick(0.5, NOON)
    assert (pet.chasing, pet.sitting, pet.animation) == (False, False, WIN)


def test_a_click_stands_the_cat_up_and_sits_it_down_again_once_its_chase_has_ended_and_its_win_is_over():
    pet, _ = a_cat("idle")
    pet.chase()
    pet.poke()
    pet.tick(60, NOON)
    assert (pet.chasing, pet.sitting) == (False, False)
    pet.tick(WIN_TICKS / 10, NOON)
    pet.poke()
    assert (pet.animation, pet.sitting) == ("idle", False)
    pet.poke()
    assert (pet.animation, pet.sitting) == ("sit", True)


def chaser(x=500.0, energy=100.0, bounds=BOUNDS):
    """A cat in a chase that has just begun, standing at x and facing right, and its generator: a real one."""
    rng = random.Random(0)
    pet = Cat(World(bounds, x), rng, energy)
    pet.chase()
    return pet, rng


def faces(pet):
    """Which way the cat is drawn, whatever it shows: all the art faces right."""
    frames = ANIMATIONS[pet.animation].frames
    return "right" if pet.frame in frames else "left" if mirror(pet.frame) in frames else None


def chased(pet, pointer_x, ticks, seconds=0.1):
    """Where the cat was after each tick of a chase with the dot there."""
    xs = []
    for _ in range(ticks):
        pet.tick(seconds, NOON, pointer_x)
        xs.append(pet.x)
    return xs


@pytest.mark.parametrize(("pointer_x", "way", "side"), [(900, 1, "right"), (100, -1, "left")])
def test_a_rested_chasing_cat_runs_180_points_a_second_toward_the_pointer_and_faces_that_way(pointer_x, way, side):
    pet, _ = chaser(x=500)
    assert faces(pet) == "right"
    xs = [500] + chased(pet, pointer_x, 10)
    assert [after - before for before, after in zip(xs, xs[1:])] == pytest.approx([way * 18.0] * 10)
    assert pet.x == pytest.approx(500 + way * 180) and faces(pet) == side and pet.chasing
    assert (Cat.RUN_PACE, Cat.CHASE_REACH) == (3.0, 8.0)


@pytest.mark.parametrize("energy", [20.0, 5.0, 0.0])
def test_a_tired_cat_chases_too_at_the_slowest_pace_which_is_108_points_a_second(energy):
    pet, _ = chaser(x=100, energy=energy)
    assert chased(pet, 900, 2, seconds=0.5) == pytest.approx([154.0, 208.0]) and pet.chasing


def test_a_cat_between_tired_and_half_rested_chases_at_the_pace_of_its_energy():
    pet, _ = chaser(x=100, energy=35.4)
    for _ in range(5):
        x = pet.x
        pet.tick(0.1, NOON, 900)
        assert pet.x - x == pytest.approx(18.0 * Cat.pace_at(pet.energy))
    assert pet.x - x == pytest.approx(18.0 * 0.8, abs=0.1) and 20 < pet.energy < 50


def test_a_chasing_cat_arrives_at_the_pointer_and_never_passes_it():
    pet, _ = chaser(x=500)
    xs = chased(pet, 600, 30)
    assert xs[:5] == pytest.approx([518, 536, 554, 572, 590]) and xs[5:] == [600] * 25
    back, _ = chaser(x=500)
    assert chased(back, 400, 30)[5:] == [400] * 25
    # A step that ends within its reach of the pointer is the last: 2 short of it, the cat is at it.
    short, _ = chaser(x=500)
    assert chased(short, 480, 10) == pytest.approx([482] * 10) and faces(short) == "left"


def test_within_its_reach_of_the_pointer_a_chasing_cat_stands_and_does_not_turn():
    for pointer_x in (495, 500, 503.5, 492, 508):
        pet, _ = chaser(x=500)
        assert chased(pet, pointer_x, 20) == [500] * 20 and faces(pet) == "right"
    # Having run to the left, it does not turn for a pointer a little to its right either.
    pet, _ = chaser(x=500)
    assert chased(pet, 400, 10)[-1] == 400 and faces(pet) == "left"
    assert chased(pet, 408, 20) == [400] * 20 and faces(pet) == "left"


@pytest.mark.parametrize(("pointer_x", "side"), [(491.9, "left"), (508.1, "right"), (517.9, "right")])
def test_just_beyond_its_reach_a_chasing_cat_goes_to_the_pointer(pointer_x, side):
    pet, _ = chaser(x=500)
    assert chased(pet, pointer_x, 3) == [pointer_x] * 3 and faces(pet) == side


def test_with_no_pointer_a_chasing_cat_stands_and_no_time_moves_it_nowhere():
    pet, _ = chaser(x=500)
    assert chased(pet, None, 50) == [500] * 50 and pet.chasing
    for seconds in (0, -1, math.nan):
        pet.tick(seconds, NOON, 900)
    assert pet.x == 500
    assert chased(pet, 900, 1) == pytest.approx([518]) and chased(pet, None, 5) == [pet.x] * 5


@pytest.mark.parametrize(("pointer_x", "edge", "side"), [(5000, 1000, "right"), (-300, 0, "left"), (10**30, 1000, "right")])
def test_a_pointer_beyond_an_edge_takes_the_cat_to_that_edge_and_there_it_stands(pointer_x, edge, side):
    pet, _ = chaser(x=500)
    xs = chased(pet, pointer_x, 60)
    assert all(0 <= x <= 1000 for x in xs) and xs[30:] == [edge] * 30
    assert faces(pet) == side and pet.chasing


@pytest.mark.parametrize("x", [0, 500, 1000])
@pytest.mark.parametrize("wrong", [math.nan, math.inf, -math.inf, 10**400, "500", True, [500]])
def test_a_pointer_that_is_no_real_number_is_refused_in_a_chase_wherever_the_cat_stands(wrong, x):
    pet, rng = chaser(x=x)
    before = rng.getstate()
    with pytest.raises(ValueError, match="^pointer_x must be a finite number or None"):
        pet.tick(0.1, NOON, wrong)
    assert (pet.x, pet.chasing) == (x, True) and rng.getstate() == before


def not_chasing(doing):
    """A cat that is not chasing, by what it shows, and its generator; the same cat each time it is asked for."""
    pet, rng = a_cat("idle" if doing in ("dragged", "fall") else doing)
    if doing in ("dragged", "fall"):
        pet.pick_up()
    if doing == "fall":
        pet.drop(300, 400)
    assert pet.animation == doing and not pet.chasing
    return pet, rng


@pytest.mark.parametrize("pointer_x", [900, -50, math.nan, math.inf, "500"])
@pytest.mark.parametrize("doing", ["idle", "sit", "walk", "sleep", "dragged", "fall"])
def test_a_cat_that_is_not_chasing_does_not_look_at_the_pointer_at_all(doing, pointer_x):
    (pet, rng), (twin, twin_rng) = not_chasing(doing), not_chasing(doing)
    for _ in range(400):
        pet.tick(0.1, NOON, pointer_x)
        twin.tick(0.1, NOON)
        assert facts(pet) == facts(twin) and rng.getstate() == twin_rng.getstate()
    assert not pet.chasing


def test_on_the_tick_its_minute_ends_the_cat_does_not_run():
    pet, _ = chaser(x=100)
    assert chased(pet, None, 118, seconds=0.5) == [100] * 118
    assert chased(pet, 900, 1, seconds=0.5) == [190] and pet.chasing
    # A minute after the chase began. The brain is asked first, and the cat is no longer chasing.
    assert chased(pet, 900, 1, seconds=0.5) == [190] and not pet.chasing
    assert chased(pet, 900, 5) == [190] * 5


def test_running_draws_nothing_and_costs_what_standing_awake_costs_and_the_minute_is_a_minute():
    wide = (0, 20_000, 0)
    (runner, rng), (stander, standing_rng) = chaser(x=0, bounds=wide), chaser(x=0, bounds=wide)
    start = rng.getstate()
    for tick in range(1, 120):
        runner.tick(0.5, NOON, 20_000)
        stander.tick(0.5, NOON)
        assert runner.x == pytest.approx(90 * tick) and runner.chasing and stander.chasing
        assert runner.energy == stander.energy and rng.getstate() == start
    runner.tick(0.5, NOON, 20_000)
    stander.tick(0.5, NOON)
    assert runner.x == pytest.approx(90 * 119) and not runner.chasing and not stander.chasing
    assert runner.energy == stander.energy == pytest.approx(100 - Energy.FALL_PER_MINUTE)
    assert rng.getstate() == standing_rng.getstate() != start


def watched(pet, pointer_x, ticks):
    """What the cat showed after each tick with the dot there."""
    seen = []
    for _ in range(ticks):
        pet.tick(0.1, NOON, pointer_x)
        seen.append(pet.animation)
    return seen


def in_mid_run(x=500.0, pointer_x=900):
    """A chasing cat that ran in its last three ticks, and so shows the run."""
    pet, _ = chaser(x=x)
    assert watched(pet, pointer_x, 3) == ["run"] * 3 and pet.chasing
    return pet


@pytest.mark.parametrize(("pointer_x", "side"), [(900, "right"), (100, "left")])
def test_a_chasing_cat_shows_the_run_at_its_own_speed_on_a_tick_in_which_it_ran_facing_the_way_it_ran(pointer_x, side):
    pet, _ = chaser(x=500)
    assert pet.animation == "idle"
    frames = ANIMATIONS["run"].frames
    assert len(frames) == 6
    # Each of the six in turn, and round again.
    for tick in range(12):
        pet.tick(0.1, NOON, pointer_x)
        frame = frames[tick % 6]
        assert (pet.animation, pet.frame) == ("run", frame if side == "right" else mirror(frame))
        assert faces(pet) == side


@pytest.mark.parametrize(("x", "pointer_x"), [(500, 505), (500, 492), (1000, 5000), (0, -300), (500, None)])
def test_a_chasing_cat_shows_idle_on_a_tick_in_which_it_stood(x, pointer_x):
    pet, _ = chaser(x=x)
    assert watched(pet, pointer_x, 20) == ["idle"] * 20
    assert (pet.x, pet.chasing, pet.sitting) == (x, True, False)


def test_what_a_chasing_cat_shows_is_what_it_did_on_that_very_tick():
    pet, _ = chaser(x=500)
    # Five steps of 18, a last one of 10, and from then on it is there.
    assert watched(pet, 600, 8) == ["run"] * 6 + ["idle"] * 2 and pet.x == 600
    assert watched(pet, 300, 1) == ["run"] and faces(pet) == "left"
    assert watched(pet, None, 1) == ["idle"]
    assert watched(pet, 300, 1) == ["run"]
    assert watched(pet, pet.x + 5, 1) == ["idle"] and faces(pet) == "left"
    # Run to an edge with the dot beyond it, the cat stands there too, within its reach of the edge.
    assert watched(pet, -300, 60)[-20:] == ["idle"] * 20 and 0 <= pet.x <= Cat.CHASE_REACH


def test_a_cat_stopped_in_mid_run_shows_idle_at_once_and_a_new_chase_begins_standing():
    pet = in_mid_run()
    pet.stop_chase()
    assert (pet.animation, pet.frame, pet.chasing, pet.sitting) == ("idle", ANIMATIONS["idle"].frames[0], False, False)
    pet.chase()
    assert (pet.animation, pet.chasing) == ("idle", True)
    assert watched(pet, None, 3) == ["idle"] * 3
    assert watched(pet, 900, 1) == ["run"]


def test_a_cat_picked_up_in_mid_run_shows_dragged_then_falls_lands_and_stands_and_never_shows_the_run():
    pet = in_mid_run()
    pet.pick_up()
    assert pet.animation == "dragged" and watched(pet, 900, 5) == ["dragged"] * 5
    pet.drop(300, 200)
    # Short of the three seconds the idle it was put down in lasts at the least.
    seen = [pet.animation] + watched(pet, 900, 25)
    assert seen[0] == "fall" and set(seen) == {"fall", "land", "idle"} and seen[-10:] == ["idle"] * 10
    assert (pet.x, pet.chasing) == (300, False)


def test_a_cat_picked_up_in_mid_run_and_put_down_on_the_ground_stands_at_once():
    pet = in_mid_run()
    pet.pick_up()
    pet.drop(300, 0)
    assert (pet.animation, pet.x, pet.chasing) == ("idle", 300, False)
    assert watched(pet, 900, 25) == ["idle"] * 25


def test_the_minute_ending_right_after_a_tick_in_which_the_cat_ran_is_a_win_and_sits_it_down():
    pet, _ = chaser(x=0, bounds=(0, 20_000, 0))
    for _ in range(119):
        pet.tick(0.5, NOON, 20_000)
        assert pet.animation == "run" and pet.chasing
    pet.tick(0.5, NOON, 20_000)
    assert (pet.animation, pet.chasing, pet.sitting, pet.asleep) == (WIN, False, False, False)
    assert watched(pet, 20_000, WIN_TICKS + 23) == [WIN] * (WIN_TICKS - 1) + ["sit"] * 24


def test_the_menus_sleep_in_mid_run_shows_sleep_at_once():
    pet = in_mid_run()
    pet.nap()
    assert (pet.animation, pet.asleep, pet.chasing) == ("sleep", True, False)
    assert watched(pet, 900, 20) == ["sleep"] * 20


@pytest.mark.parametrize("how", [Cat.stop_chase, Cat.nap, Cat.pick_up])
def test_after_a_chase_that_ended_in_mid_run_the_cat_shows_what_it_would_with_no_pointer(how):
    pet, twin = in_mid_run(), in_mid_run()
    for each in (pet, twin):
        how(each)
    for _ in range(400):
        pet.tick(0.1, NOON, 900)
        twin.tick(0.1, NOON)
        assert facts(pet) == facts(twin) and pet.animation != "run"


def test_a_wandering_cat_shows_the_walk_and_never_the_run_also_after_a_chase_that_ended_in_mid_run():
    pet = cat(x=100, rng=Rigged(WANDER, 0.9))
    pet.chase()
    assert watched(pet, 900, 3) == ["run"] * 3
    pet.stop_chase()
    # The idle it was stopped in, then all of its walk to the right and the idle after, the dot there all the while.
    seen = watched(pet, 900, 250)
    assert set(seen) == {"idle", "walk"} and seen.count("walk") > 100 and not pet.chasing


# What a cat that won shows before it sits: the one place that says so. Its
# frames, and how many ticks of a tenth of a second the win lasts: one for
# each frame, at ten a second. On the last of them the cat already sits.
WIN = "pounce"
WIN_FRAMES = ANIMATIONS[WIN].frames
WIN_TICKS = len(WIN_FRAMES)


def winner(x=500.0, energy=100.0, rng=None):
    """A cat on the tick its chase's minute ended, where it stood all of it, and its generator."""
    rng = rng or random.Random(0)
    pet = Cat(World(BOUNDS, x), rng, energy)
    pet.chase()
    for _ in range(119):
        pet.tick(0.5, NOON)
    assert pet.chasing and pet.animation == "idle"
    pet.tick(0.5, NOON)
    assert not pet.chasing
    return pet, rng


@pytest.mark.parametrize("pointer_x", [None, 505, 900, -300, 10**30])
def test_on_the_tick_its_minute_ends_the_cat_wins_where_it_stands_wherever_the_pointer_is_by_one_draw(pointer_x):
    pet, rng = chaser(x=500)
    assert chased(pet, None, 119, seconds=0.5) == [500] * 119 and pet.chasing
    twin = twin_of(rng)
    pet.tick(0.5, NOON, pointer_x)
    assert (pet.animation, pet.frame, pet.x, pet.y) == (WIN, WIN_FRAMES[0], 500, 0)
    assert (pet.chasing, pet.sitting, pet.asleep, pet.held) == (False, False, False, False)
    # The idle's length, as before a win showed anything: nothing is drawn for the win.
    twin.uniform(*Brain.IDLE_SECONDS)
    assert rng.getstate() == twin.getstate()


def test_a_cat_that_never_got_to_the_dot_wins_where_it_is_facing_the_way_it_ran():
    pet, _ = chaser(x=20_000, bounds=(0, 20_000, 0))
    xs = chased(pet, 0, 120, seconds=0.5)
    assert xs[-2:] == pytest.approx([20_000 - 119 * 90] * 2) and xs[-1] == xs[-2]
    assert (pet.animation, faces(pet), pet.chasing, pet.sitting) == (WIN, "left", False, False)


def test_the_win_is_over_after_a_tenth_of_a_second_for_each_of_its_frames_and_the_cat_then_sits():
    pet, rng = winner()
    drawn = rng.getstate()
    assert (pet.animation, pet.frame) == (WIN, WIN_FRAMES[0])
    for frame in WIN_FRAMES[1:]:
        pet.tick(0.1, NOON, 900)
        assert (pet.animation, pet.frame, pet.sitting) == (WIN, frame, False)
    pet.tick(0.1, NOON, 900)
    assert (pet.animation, pet.frame, pet.sitting) == ("sit", ANIMATIONS["sit"].frames[0], True)
    # Short of the three seconds the idle it won lasts at the least; the dot is not looked at any more.
    assert watched(pet, 900, 25) == ["sit"] * 25
    assert (pet.x, pet.y, pet.chasing, pet.sitting) == (500, 0, False, True) and rng.getstate() == drawn
    at_once, _ = winner()
    at_once.tick(WIN_TICKS / 10, NOON)
    assert (at_once.animation, at_once.sitting) == ("sit", True)


@pytest.mark.parametrize("action", [Cat.poke, Cat.nap, Cat.chase])
def test_a_click_the_menus_sleep_and_chase_do_nothing_to_a_cat_in_its_win(action):
    pet, rng = winner()
    for _ in range(WIN_TICKS):
        before = (facts(pet), rng.getstate())
        action(pet)
        assert (facts(pet), rng.getstate()) == before and pet.animation == WIN and not pet.chasing
        pet.tick(0.1, NOON)
    assert (pet.animation, pet.sitting, pet.asleep, pet.chasing) == ("sit", True, False, False)
    assert run(pet, 20) == ["sit"] * 20


def test_the_idle_a_cat_won_begins_when_its_win_is_over():
    free = run_until(cat(x=100, rng=Rigged(WANDER)), "walk")
    pet, _ = winner(x=100, rng=Rigged(WANDER))
    # The ticks in which the win still shows, then as long as a cat that only stood, sitting where that one stands.
    assert run_until(pet, "walk") == [WIN] * (WIN_TICKS - 1) + ["sit" if name == "idle" else name for name in free]


def test_a_cat_picked_up_in_its_win_is_held_and_put_down_stands_with_nothing_more_of_the_win():
    pet, rng = winner()
    drawn = rng.getstate()
    pet.pick_up()
    assert (pet.animation, pet.held, pet.chasing, pet.sitting) == ("dragged", True, False, False)
    assert run(pet, 5) == ["dragged"] * 5
    pet.drop(300, 0)
    assert (pet.animation, pet.held, pet.x, pet.y) == ("idle", False, 300, 0)
    assert run(pet, 25) == ["idle"] * 25 and not pet.chasing and rng.getstate() == drawn


@pytest.mark.parametrize("how", [Cat.stop_chase, Cat.pick_up, Cat.nap])
def test_a_chase_ended_by_anything_but_its_minute_is_no_win_and_shows_neither_the_win_nor_a_land(how):
    pet, _ = chaser()
    pet.tick(59.5, NOON)
    how(pet)
    assert pet.animation not in (WIN, "land") and not pet.chasing
    if pet.held:
        pet.drop(500, 0)
    # Past the end its minute would have had, and well beyond.
    for _ in range(150):
        pet.tick(0.5, NOON)
        assert pet.animation not in (WIN, "land") and not pet.chasing


def test_a_tired_cat_wins_too_and_sleeps_when_the_idle_it_won_is_up():
    pet, rng = chaser(energy=5.0)
    chased(pet, None, 119, seconds=0.5)
    idle = twin_of(rng).uniform(*Brain.IDLE_SECONDS)
    pet.tick(0.5, NOON)
    assert (pet.animation, pet.chasing, pet.asleep) == (WIN, False, False) and pet.energy < Brain.TIRED
    seen = run_until(pet, "sleep")
    # The ticks in which the win still shows, then one for each tenth of a second of the idle, the last of which shows sleep.
    assert seen[:-1] == [WIN] * (WIN_TICKS - 1) + ["sit"] * (len(seen) - WIN_TICKS)
    assert len(seen) - (WIN_TICKS - 1) == pytest.approx(idle * 10, abs=1)


def sat_down(energy=100.0, rng=None):
    """A cat on the tick its win was over, which sits, and its generator."""
    pet, rng = winner(energy=energy, rng=rng)
    assert run(pet, WIN_TICKS) == [WIN] * (WIN_TICKS - 1) + ["sit"] and pet.sitting
    return pet, rng


@pytest.mark.parametrize("energy", [100.0, 5.0])
def test_a_cat_that_won_is_not_sitting_while_its_win_shows_and_sits_on_the_tick_it_is_over_and_nothing_is_drawn(energy):
    pet, rng = winner(energy=energy)
    drawn = rng.getstate()
    for _ in range(WIN_TICKS):
        assert (pet.animation, pet.sitting) == (WIN, False)
        pet.tick(0.1, NOON)
    assert (pet.animation, pet.frame) == ("sit", ANIMATIONS["sit"].frames[0])
    assert (pet.sitting, pet.asleep, pet.chasing, pet.held, pet.x, pet.y) == (True, False, False, False, 500, 0)
    # It goes on sitting: short of the three seconds the idle it won lasts at the least.
    assert run(pet, 27) == ["sit"] * 27 and pet.sitting and rng.getstate() == drawn


@pytest.mark.parametrize(("wants", "energy", "shows"), [(WANDER, 100.0, "walk"), (SLEEP, 5.0, "sleep")])
def test_a_cat_that_won_sits_through_the_idle_it_won_and_is_up_when_the_brain_draws_a_walk_or_sleep(wants, energy, shows):
    pet, _ = winner(x=100, energy=energy, rng=Rigged(wants))
    seen = run_until(pet, shows)
    # A rigged idle is 6.5 s: the ticks in which the win still shows, then a tick for each tenth of it, the last of which is up.
    assert seen[:-1] == [WIN] * (WIN_TICKS - 1) + ["sit"] * (len(seen) - WIN_TICKS)
    assert len(seen) - (WIN_TICKS - 1) in (65, 66)
    assert (pet.sitting, pet.asleep) == (False, shows == "sleep")


def test_a_click_stands_a_cat_up_that_sits_after_its_win_and_it_stays_up():
    pet, rng = sat_down()
    drawn = rng.getstate()
    pet.poke()
    assert (pet.animation, pet.sitting) == ("idle", False)
    assert run(pet, 20) == ["idle"] * 20 and not pet.sitting and rng.getstate() == drawn


def test_a_cat_taken_in_its_win_stands_when_put_down_and_does_not_sit_after_a_fall_later():
    pet, _ = winner()
    pet.pick_up()
    pet.drop(300, 0)
    assert run(pet, 25) == ["idle"] * 25 and not pet.sitting
    # Let go in the air and not taken again: the land of this fall is no win.
    pet.pick_up()
    pet.drag_to(300, 200)
    pet.drop(300, 200)
    seen = run_until(pet, "idle")
    assert set(seen) == {"fall", "land", "idle"} and not pet.sitting
    assert run(pet, 20) == ["idle"] * 20 and not pet.sitting


def test_the_land_of_a_fall_sits_no_cat_also_not_one_that_won_before():
    plain, (champion, _) = cat(x=500), sat_down()
    for pet in (plain, champion):
        pet.pick_up()
        assert not pet.sitting
        pet.drop(300, 200)
        seen = run_until(pet, "idle")
        assert seen[-3:] == ["land", "land", "idle"] and "sit" not in seen and not pet.sitting
        assert run(pet, 20) == ["idle"] * 20 and not pet.sitting


def test_a_new_chase_has_a_cat_that_sits_after_its_win_up_at_once_and_it_wins_and_sits_again():
    pet, rng = sat_down()
    drawn = rng.getstate()
    pet.chase()
    assert (pet.chasing, pet.sitting, pet.animation) == (True, False, "idle") and rng.getstate() == drawn
    for _ in range(119):
        pet.tick(0.5, NOON)
        assert (pet.chasing, pet.sitting, pet.animation) == (True, False, "idle")
    pet.tick(0.5, NOON)
    assert (pet.chasing, pet.sitting, pet.animation) == (False, False, WIN)
    assert run(pet, WIN_TICKS + 1) == [WIN] * (WIN_TICKS - 1) + ["sit"] * 2 and pet.sitting
