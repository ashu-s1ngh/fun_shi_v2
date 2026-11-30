import math
import random

import pytest

from deskcat.animation import LEFT, RIGHT
from deskcat.brain import WANDER, Brain
from deskcat.world import World

BOUNDS = (0, 1000, 500)
TALL = (0, 1000, 10_000)
# Falling from this height takes exactly one second.
ONE_SECOND_UP = World.GRAVITY / 2


def world(x=None, y=0.0, bounds=BOUNDS):
    return World(bounds, x, y)


def place(cat):
    return (cat.x, cat.y, cat.facing, cat.bounds)


def test_starts_in_the_middle_on_the_ground_facing_right():
    cat = World((100, 500, 300))
    assert (cat.x, cat.y, cat.facing, cat.on_ground) == (300, 0, RIGHT, True)
    assert (cat.bounds, cat.x_range) == ((100, 500, 300), (100, 500))


@pytest.mark.parametrize(
    ("start", "end"), [((-50, -5), (0, 0)), ((5000, 900), (1000, 500)), ((-1e300, 20), (0, 20))]
)
def test_a_start_position_outside_the_bounds_is_clamped(start, end):
    cat = world(*start)
    assert (cat.x, cat.y) == end


def test_a_world_one_point_wide_and_flat_is_fine():
    cat = World((40, 40, 0), y=30)
    assert (cat.x, cat.y) == (40, 0)
    assert cat.walk_toward(900, 1) is True and cat.x == 40


def test_walking_reaches_the_target_stops_there_and_reports_arrival():
    cat = world(x=100)
    assert cat.walk_toward(400, 2) is False
    assert cat.x == 100 + 2 * World.WALK_SPEED
    assert cat.walk_toward(400, 180 / World.WALK_SPEED) is True
    assert cat.walk_toward(400, 5) is True
    assert cat.x == 400


@pytest.mark.parametrize(("target", "a_second_later"), [(1000, 560), (0, 440)])
def test_the_cat_walks_60_points_a_second_in_one_tick_or_in_ten(target, a_second_later):
    once, tenths = world(x=500), world(x=500)
    assert once.walk_toward(target, 1) is False
    for _ in range(10):
        assert tenths.walk_toward(target, 0.1) is False
    assert once.x == tenths.x == a_second_later


@pytest.mark.parametrize("target", [134.5, 900, 0])
def test_walking_never_overshoots_in_one_big_step_or_many_small_ticks(target):
    big, small = world(x=500), world(x=500)
    assert big.walk_toward(target, 3600) is True and big.x == target
    ticks = 1
    while not small.walk_toward(target, 0.1):
        ticks += 1
        assert min(500, target) <= small.x <= max(500, target) and small.x != target
    assert small.x == target
    assert ticks == math.ceil(abs(target - 500) / (World.WALK_SPEED * 0.1))


@pytest.mark.parametrize(("target", "edge"), [(-1e9, 0), (1e9, 1000), (-1e300, 0), (1001, 1000)])
def test_a_target_outside_the_bounds_counts_as_the_nearest_edge(target, edge):
    cat, arrived = world(), False
    for _ in range(200):
        arrived = cat.walk_toward(target, 0.1)
        assert 0 <= cat.x <= 1000
    assert (cat.x, arrived) == (edge, True)


def test_facing_follows_the_direction_of_travel():
    cat = world(x=500)
    cat.walk_toward(100, 1)
    assert cat.facing == LEFT
    cat.walk_toward(900, 1)
    assert cat.facing == RIGHT


def test_facing_does_not_flip_when_the_cat_is_already_there():
    cat = world(x=0)
    cat.walk_toward(0, 1)
    cat.walk_toward(-500, 1)
    assert cat.facing == RIGHT
    cat.walk_toward(1000, 3600)
    cat.walk_toward(0, 3600)
    cat.walk_toward(0, 1)
    assert cat.facing == LEFT


def test_a_cat_in_the_air_does_not_walk():
    cat = world(x=500, y=100)
    assert cat.walk_toward(100, 1) is False
    assert cat.walk_toward(500, 1) is False
    assert place(cat) == (500, 100, RIGHT, BOUNDS)


@pytest.mark.parametrize(("pace", "a_second_later"), [(0.5, 530), (2.0, 620), (2, 620), (1.0, 560)])
def test_the_pace_multiplies_the_ground_covered_in_one_tick_or_in_ten(pace, a_second_later):
    once, tenths, back = world(x=500), world(x=500), world(x=500)
    assert once.walk_toward(1000, 1, pace) is False
    for _ in range(10):
        assert tenths.walk_toward(1000, 0.1, pace) is False
    assert once.x == tenths.x == a_second_later
    back.walk_toward(0, 1, pace=pace)
    assert back.x == 1000 - a_second_later


@pytest.mark.parametrize("pace", [0.5, 2.0, 1e300])
def test_at_any_pace_the_cat_never_passes_the_target_and_says_when_it_is_there(pace):
    big, small = world(x=500), world(x=500)
    assert big.walk_toward(134.5, 1e308, pace) is True and big.x == 134.5
    assert big.walk_toward(134.5, 1, pace) is True
    ticks = 1
    while not small.walk_toward(134.5, 0.1, pace):
        ticks += 1
        assert 134.5 < small.x < 500
    assert small.x == 134.5
    assert ticks == math.ceil(365.5 / (World.WALK_SPEED * pace * 0.1))


def test_a_pace_of_1_and_no_pace_are_the_same_walk():
    plain, paced = world(x=500), world(x=500)
    for target, seconds in ((900, 0.1), (900, 0.37), (0, 2.5), (134.5, 0.1), (134.5, 3600)):
        assert plain.walk_toward(target, seconds) is paced.walk_toward(target, seconds, 1.0)
        assert place(plain) == place(paced)


@pytest.mark.parametrize("pace", [0, 0.0, -0.5, math.nan, math.inf, -math.inf, 10**400, True, "1", None])
@pytest.mark.parametrize(("y", "seconds"), [(0, 1), (100, 1), (0, 0)])
def test_a_pace_that_is_not_a_number_above_0_is_refused_also_when_the_cat_does_not_walk(pace, y, seconds):
    cat = world(x=500, y=y)
    with pytest.raises(ValueError, match="^pace must be"):
        cat.walk_toward(900, seconds, pace)
    assert place(cat) == (500, y, RIGHT, BOUNDS)


def test_a_drop_lands_on_exactly_0_and_reports_the_landing_once():
    cat = world(y=300)
    heights, landings = [cat.y], []
    for _ in range(30):
        landings.append(cat.fall(0.1))
        heights.append(cat.y)
    assert landings.count(True) == 1 and landings[-1] is False
    assert heights == sorted(heights, reverse=True) and min(heights) == 0
    assert (cat.y, cat.on_ground) == (0.0, True)


@pytest.mark.parametrize("seconds", [10, 1e308, 10**400, math.inf])
def test_one_big_tick_lands_too_however_long_it_is(seconds):
    at_rest, moving = world(y=300), world(y=300)
    moving.fall(0.1)
    for cat in (at_rest, moving):
        assert cat.fall(seconds) is True
        assert cat.y == 0.0
        assert cat.fall(seconds) is False


def test_the_time_to_land_matches_the_formula():
    exact = world(y=ONE_SECOND_UP, bounds=TALL)
    assert [exact.fall(0.125) for _ in range(8)] == [False] * 7 + [True]
    tenths = world(y=ONE_SECOND_UP, bounds=TALL)
    assert [tenths.fall(0.1) for _ in range(11)].index(True) in (9, 10)


def test_many_small_ticks_fall_as_far_as_one_large_tick():
    large, small, tenths = (world(y=ONE_SECOND_UP, bounds=TALL) for _ in range(3))
    large.fall(0.5)
    for _ in range(4):
        small.fall(0.125)
    for _ in range(5):
        tenths.fall(0.1)
    assert large.y == small.y == ONE_SECOND_UP - World.GRAVITY / 8
    assert tenths.y == pytest.approx(large.y)


def test_move_to_clamps_and_keeps_facing():
    cat = world(x=500)
    cat.walk_toward(0, 1)
    cat.move_to(5000, 900)
    assert place(cat) == (1000, 500, LEFT, BOUNDS)
    cat.move_to(-5, -5)
    assert place(cat) == (0, 0, LEFT, BOUNDS)


def test_a_cat_moved_up_after_falling_fast_starts_its_new_fall_from_rest():
    moved, fresh = world(y=500), world(y=200)
    moved.fall(0.25)
    moved.move_to(moved.x, 200)
    assert moved.fall(0.125) is fresh.fall(0.125) is False
    assert moved.y == fresh.y


def test_set_bounds_reclamps_the_position_and_a_cat_left_in_the_air_falls():
    cat = world(x=900, y=400)
    cat.set_bounds((0, 600, 250))
    assert (cat.x, cat.y, cat.on_ground) == (600, 250, False)
    assert (cat.bounds, cat.x_range) == ((0, 600, 250), (0, 600))
    assert cat.fall(10) is True
    cat.set_bounds((700, 800, 0))
    assert (cat.x, cat.y) == (700, 0)
    assert cat.walk_toward(5000, 3600) is True and cat.x == 800


def test_x_range_is_what_the_brain_takes_as_its_bounds():
    cat, brain = World((50, 60, 0)), Brain(random.Random(0))
    while brain.state != WANDER:
        brain.tick(brain.remaining, 90, 12, cat.x_range)
    assert 50 <= brain.target_x <= 60


def walks(seed, width, count):
    """The brain and the world run together the way Cat._think joins them.
    For each walk: its length, its target, where it ended and whether it arrived."""
    cat, brain, done = World((0, width, 0)), Brain(random.Random(seed)), []
    while len(done) < count:
        target = brain.target_x
        brain.tick(0.1, 90, 12, cat.x_range)
        if target is not None and brain.target_x != target:
            done.append((length, target, cat.x, False))
        if brain.state == WANDER:
            if brain.target_x != target:
                length = abs(brain.target_x - cat.x)
            if cat.walk_toward(brain.target_x, 0.1):
                done.append((length, brain.target_x, cat.x, True))
                brain.arrived()
    return done


def test_on_wide_ground_every_walk_ends_on_the_brains_target_and_none_by_the_limit():
    assert Brain.WANDER_PACE < World.WALK_SPEED
    done = [walk for seed in range(10) for walk in walks(seed, 4000, 20)]
    assert len(done) == 200
    assert any(length > 1800 for length, *_ in done)
    assert [walk for walk in done if not walk[3] or walk[2] != walk[1]] == []


@pytest.mark.parametrize(
    "bounds",
    [
        (10, 5, 100),
        (0, 100, -1),
        (0, math.nan, 100),
        (0, 100, math.inf),
        (0, 10**400, 100),
        (0, "100", 50),
        (0, True, 50),
        (0, 100),
        (0, 100, 50, 7),
    ],
)
def test_bounds_that_make_no_sense_are_refused(bounds):
    with pytest.raises(ValueError):
        World(bounds)
    cat = world(x=900, y=400)
    with pytest.raises(ValueError):
        cat.set_bounds(bounds)
    assert place(cat) == (900, 400, RIGHT, BOUNDS)


@pytest.mark.parametrize("value", [math.nan, math.inf, -math.inf, 10**400, None, "5", True])
def test_a_position_or_target_that_is_not_a_finite_number_is_refused(value):
    cat = world(x=500, y=100)
    calls = [
        lambda: World(BOUNDS, 5, value),
        lambda: cat.move_to(value, 0),
        lambda: cat.move_to(0, value),
        lambda: cat.walk_toward(value, 1),
    ]
    for call in calls:
        with pytest.raises(ValueError):
            call()
    assert place(cat) == (500, 100, RIGHT, BOUNDS)


@pytest.mark.parametrize("seconds", [0, -1, -math.inf, math.nan])
def test_time_going_backwards_or_standing_still_changes_nothing(seconds):
    walker, faller, fresh = world(x=500), world(y=300), world(y=300)
    assert walker.walk_toward(100, seconds) is False
    assert walker.walk_toward(500, seconds) is False
    assert faller.fall(seconds) is False
    assert (place(walker), place(faller)) == (place(world(x=500)), place(fresh))
    faller.fall(0.125)
    fresh.fall(0.125)
    assert faller.y == fresh.y


@pytest.mark.parametrize("seconds", [1e308, 10**400, math.inf])
def test_an_absurdly_long_walk_ends_at_the_target(seconds):
    cat = world(x=500)
    assert cat.walk_toward(137.5, seconds) is True
    assert cat.x == 137.5
