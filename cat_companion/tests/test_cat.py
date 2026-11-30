import math
import random
from datetime import datetime, timedelta

import pytest

from deskcat.brain import IDLE, SLEEP, WANDER
from deskcat.cat import Cat
from deskcat.needs import Energy
from deskcat.personality import Personality
from deskcat.sprites import ANIMATIONS, mirror
from deskcat.world import World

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
