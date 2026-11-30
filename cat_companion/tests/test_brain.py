import math
import random

import pytest

from deskcat.brain import IDLE, SLEEP, WANDER, Brain
from deskcat.personality import Personality

NOON, MIDNIGHT = 12, 0
BOUNDS = (0, 1000)
SEEDS = range(200)
MIDDLE = Personality(0.5, 0.5, 0.5)


def brain(seed=0, personality=None):
    """A cat and its generator, so a test can see whether a draw was made."""
    rng = random.Random(seed)
    return Brain(rng, personality), rng


def facts(cat):
    return (cat.state, cat.target_x, cat.remaining)


def after_idle(seed, energy, hour, bounds=BOUNDS, personality=None):
    """A cat whose first idle has just ended, so its next state was picked."""
    cat, _ = brain(seed, personality)
    cat.tick(cat.remaining, energy, hour, bounds)
    return cat


def picked(energy, hour):
    return {after_idle(seed, energy, hour).state for seed in SEEDS}


class Rigged(random.Random):
    """The worst luck there is: always takes the first or the last choice offered."""

    def __init__(self, index):
        super().__init__(0)
        self.index = index

    def choices(self, population, weights):
        return [population[self.index]]


def wandering(bounds=BOUNDS):
    cats = (after_idle(seed, 90, NOON, bounds) for seed in SEEDS)
    return next(cat for cat in cats if cat.state == WANDER)


def test_starts_idle_for_3_to_10_seconds_with_nowhere_to_go():
    for seed in SEEDS:
        cat, _ = brain(seed)
        assert (cat.state, cat.target_x) == (IDLE, None)
        assert 3 <= cat.remaining <= 10


@pytest.mark.parametrize("hour", [NOON, MIDNIGHT])
def test_a_worn_out_cat_always_sleeps_next(hour):
    assert picked(10, hour) == {SLEEP}


@pytest.mark.parametrize("hour", [7, NOON, 20.99])
def test_a_rested_cat_never_sleeps_by_day(hour):
    assert picked(90, hour) == {IDLE, WANDER}


@pytest.mark.parametrize("hour", [6.99, 21, MIDNIGHT])
def test_a_rested_cat_may_sleep_at_night(hour):
    assert picked(90, hour) == {IDLE, WANDER, SLEEP}


@pytest.mark.parametrize("index", [0, -1])
def test_no_luck_is_bad_enough_to_break_the_two_hard_rules(index):
    rested, tired, at_night = (Brain(Rigged(index)) for _ in range(3))
    rested.tick(rested.remaining, 90, NOON, BOUNDS)
    tired.tick(tired.remaining, 10, NOON, BOUNDS)
    at_night.tick(at_night.remaining, 90, MIDNIGHT, BOUNDS)
    assert rested.state != SLEEP and tired.state == SLEEP
    assert at_night.state == (IDLE, SLEEP)[index]


@pytest.mark.parametrize("energy", [20, 80])
def test_exactly_20_may_stay_awake_and_exactly_80_may_sleep(energy):
    assert picked(energy, NOON) == {IDLE, WANDER, SLEEP}


def test_the_edges_at_20_and_80_belong_to_the_rule_in_between():
    assert Brain.weights(20, NOON) == {IDLE: 2, WANDER: 2, SLEEP: 4}
    assert Brain.weights(80, NOON) == {IDLE: 2, WANDER: 2, SLEEP: 1}
    assert Brain.weights(80.01, NOON) == {IDLE: 2, WANDER: 2, SLEEP: 0}
    tired = Brain.weights(19.99, NOON)
    assert tired[IDLE] == tired[WANDER] == 0 < tired[SLEEP]


@pytest.mark.parametrize(
    ("hour", "sleep"), [(0, 1), (6.99, 1), (7, 0), (20.99, 0), (21, 1), (23.99, 1)]
)
def test_day_runs_from_7_up_to_but_not_including_21(hour, sleep):
    assert Brain.weights(90, hour)[SLEEP] == sleep


def test_the_sleep_weight_grows_as_energy_drops_and_doubles_at_night():
    energies = (80, 65, 50, 20)
    by_day = [Brain.weights(energy, NOON)[SLEEP] for energy in energies]
    by_night = [Brain.weights(energy, MIDNIGHT)[SLEEP] for energy in energies]
    assert by_day == [1, 1.75, 2.5, 4]
    assert by_night == [2, 3.5, 5, 8]


def test_energy_outside_0_to_100_is_read_as_the_nearest_end():
    for energy in (100, 150, 10**400):
        assert Brain.weights(energy, MIDNIGHT)[SLEEP] == 0
    assert Brain.weights(-5, NOON) == Brain.weights(0, NOON)


def test_no_personality_and_one_in_the_middle_give_the_weights_as_they_were():
    middle = Personality(0.5, 0.5, 0.5)
    for energy in (0, 19.99, 20, 50, 80, 80.01, 100):
        for hour in (0, 6.99, 7, NOON, 21):
            as_it_was = Brain.weights(energy, hour)
            assert Brain.weights(energy, hour, None) == as_it_was
            assert Brain.weights(energy, hour, middle) == as_it_was
    assert Brain.weights(50, NOON, middle) == {IDLE: 2, WANDER: 2, SLEEP: 2.5}


@pytest.mark.parametrize(("lazy", "times"), [(0.0, 0.5), (0.25, 0.75), (1.0, 1.5)])
def test_a_lazy_cat_is_pulled_harder_to_sleep_and_nothing_else_moves(lazy, times):
    cat = Personality(lazy=lazy, playful=0.5, shy=0.5)
    assert Brain.weights(50, NOON, cat) == {IDLE: 2, WANDER: 2, SLEEP: 2.5 * times}
    assert Brain.weights(50, MIDNIGHT, cat) == {IDLE: 2, WANDER: 2, SLEEP: 5 * times}


@pytest.mark.parametrize(("playful", "times"), [(0.0, 0.5), (0.25, 0.75), (1.0, 1.5)])
def test_a_playful_cat_is_pulled_harder_to_a_walk_and_nothing_else_moves(playful, times):
    cat = Personality(lazy=0.5, playful=playful, shy=0.5)
    assert Brain.weights(50, NOON, cat) == {IDLE: 2, WANDER: 2 * times, SLEEP: 2.5}
    assert Brain.weights(90, NOON, cat) == {IDLE: 2, WANDER: 2 * times, SLEEP: 0}


@pytest.mark.parametrize("shy", [0.0, 1.0])
def test_a_shy_cat_has_the_same_weights_for_now(shy):
    cat = Personality(lazy=0.5, playful=0.5, shy=shy)
    for energy, hour in ((10, NOON), (50, NOON), (50, MIDNIGHT), (90, NOON)):
        assert Brain.weights(energy, hour, cat) == Brain.weights(energy, hour)


@pytest.mark.parametrize("lazy", [0.0, 1.0])
@pytest.mark.parametrize("playful", [0.0, 1.0])
def test_the_two_rules_hold_for_every_personality(lazy, playful):
    cat = Personality(lazy=lazy, playful=playful, shy=0.5)
    for hour in (NOON, MIDNIGHT):
        assert Brain.weights(19.99, hour, cat) == {IDLE: 0, WANDER: 0, SLEEP: 1}
    rested_by_day = Brain.weights(80.01, NOON, cat)
    assert rested_by_day[SLEEP] == 0 < rested_by_day[WANDER]


@pytest.mark.parametrize("bounds", [(0, 1000), (-300.5, -20), (40, 40)])
def test_wander_targets_stay_inside_the_bounds_and_use_all_of_them(bounds):
    left, right = bounds
    cats = [after_idle(seed, 90, NOON, bounds) for seed in SEEDS]
    targets = [cat.target_x for cat in cats if cat.state == WANDER]
    assert len(targets) > 50
    assert all(left <= x <= right for x in targets)
    assert max(targets) - min(targets) >= 0.9 * (right - left)


def test_only_a_wandering_cat_has_a_target():
    for seed in SEEDS:
        cat = after_idle(seed, 50, NOON)
        assert (cat.target_x is None) == (cat.state != WANDER)


@pytest.mark.parametrize("bounds", [(10, 5), (math.nan, 5), (0, math.inf), (0,), None])
def test_bounds_that_are_not_a_left_to_right_range_are_refused(bounds):
    cat, rng = brain()
    before = (facts(cat), rng.getstate())
    with pytest.raises((ValueError, TypeError)):
        cat.tick(0.1, 50, NOON, bounds)
    assert (facts(cat), rng.getstate()) == before


def test_every_sleep_lasts_1_to_5_minutes():
    lengths = []
    for seed in SEEDS:
        asked, _ = brain(seed)
        asked.nap()
        lengths += [after_idle(seed, 10, NOON).remaining, asked.remaining]
    assert all(60 <= seconds <= 300 for seconds in lengths)
    assert min(lengths) < 70 and max(lengths) > 290


@pytest.mark.parametrize(
    ("energy", "then"), [(20, {IDLE, WANDER, SLEEP}), (90, {IDLE, WANDER})]
)
def test_a_worn_out_cat_takes_nap_after_nap_until_it_has_the_energy_to_get_up(
    energy, then
):
    seen = set()
    for seed in SEEDS:
        cat = after_idle(seed, 0, NOON)
        naps = [cat.remaining]
        for _ in range(3):
            cat.tick(cat.remaining, 0, NOON, BOUNDS)
            assert (cat.state, cat.target_x) == (SLEEP, None)
            naps.append(cat.remaining)
        assert all(60 <= seconds <= 300 for seconds in naps)
        assert len(set(naps)) == len(naps)
        cat.tick(cat.remaining, energy, NOON, BOUNDS)
        seen.add(cat.state)
    assert seen == then


def test_every_idle_lasts_3_to_10_seconds():
    cats = [after_idle(seed, 90, NOON) for seed in SEEDS]
    lengths = [cat.remaining for cat in cats if cat.state == IDLE]
    assert len(lengths) > 50
    assert all(3 <= seconds <= 10 for seconds in lengths)


def test_a_lazy_cat_stands_through_idle_after_idle_until_it_walks_off():
    four_or_more = 0
    for seed in SEEDS:
        cat, _ = brain(seed)
        idles = []
        while cat.state == IDLE and len(idles) < 100:
            idles.append(cat.remaining)
            cat.tick(cat.remaining, 90, NOON, BOUNDS)
        assert all(3 <= seconds <= 10 for seconds in idles)
        assert len(set(idles)) == len(idles)
        assert cat.state == WANDER and cat.target_x is not None
        four_or_more += len(idles) >= 4
    assert four_or_more >= 20


@pytest.mark.parametrize(
    ("bounds", "seconds"),
    [
        ((40, 40), 30),
        ((0, 600), 30),
        ((0, 900), 30),
        ((0, 1000), 1000 / 30),
        ((0, 4000), 4000 / 30),
        ((500, 4500), 4000 / 30),
        ((-3000, 1000), 4000 / 30),
        ((-4500, -500), 4000 / 30),
    ],
)
def test_a_walk_is_given_30_seconds_and_more_on_ground_wider_than_900(bounds, seconds):
    assert wandering(bounds).remaining == seconds


def test_a_wander_that_never_arrives_ends_by_itself_at_its_limit():
    cat = wandering()
    assert cat.remaining == 1000 / 30
    cat.tick(33, 10, NOON, BOUNDS)
    assert cat.state == WANDER and 0 < cat.remaining < 1
    cat.tick(1, 10, NOON, BOUNDS)
    assert (cat.state, cat.target_x) == (SLEEP, None)


@pytest.mark.parametrize("seconds", [10_000, 10**400, math.inf])
def test_a_long_tick_changes_state_once_and_drops_the_time_left_over(seconds):
    (cat, _), exact = brain(), after_idle(0, 10, NOON)
    cat.tick(seconds, 10, NOON, BOUNDS)
    assert facts(cat) == facts(exact)
    assert cat.state == SLEEP and cat.remaining >= 60


def test_arrived_ends_a_wander_at_once():
    cat = wandering()
    cat.arrived()
    assert (cat.state, cat.target_x) == (IDLE, None)
    assert 3 <= cat.remaining <= 10


def test_wake_ends_a_sleep_at_once():
    cat, _ = brain()
    cat.nap()
    cat.wake()
    assert (cat.state, cat.target_x) == (IDLE, None)
    assert 3 <= cat.remaining <= 10


def test_arrived_and_wake_do_nothing_in_the_wrong_state():
    idle, rng = brain()
    asleep, _ = brain()
    asleep.nap()
    walking = wandering()
    before = (facts(idle), facts(asleep), facts(walking), rng.getstate())
    idle.arrived()
    idle.wake()
    asleep.arrived()
    walking.wake()
    assert (facts(idle), facts(asleep), facts(walking), rng.getstate()) == before


def test_nap_starts_a_fresh_sleep_from_any_state():
    idle, _ = brain()
    asleep, _ = brain()
    asleep.nap()
    asleep.tick(59, 50, NOON, BOUNDS)
    left_over = asleep.remaining
    for cat in (idle, wandering(), asleep):
        cat.nap()
        assert (cat.state, cat.target_x) == (SLEEP, None)
        assert 60 <= cat.remaining <= 300
    assert left_over < 60 or asleep.remaining != left_over


@pytest.mark.parametrize("seconds", [-10, 0, math.nan, -math.inf])
def test_time_going_backwards_or_standing_still_changes_nothing(seconds):
    cat, rng = brain()
    cat.tick(1, 10, NOON, BOUNDS)
    before = (facts(cat), rng.getstate())
    cat.tick(seconds, 10, NOON, BOUNDS)
    assert (facts(cat), rng.getstate()) == before


@pytest.mark.parametrize("energy", [math.nan, math.inf, -math.inf, None, "50", True])
def test_an_energy_that_is_not_a_real_number_is_refused(energy):
    cat, _ = brain()
    with pytest.raises(ValueError):
        cat.tick(0.1, energy, NOON, BOUNDS)
    assert cat.state == IDLE


@pytest.mark.parametrize("hour", [-0.01, 24, 10**400, math.nan, math.inf, None, "12", True])
def test_an_hour_that_is_not_a_time_of_day_is_refused(hour):
    cat, _ = brain()
    with pytest.raises(ValueError):
        cat.tick(0.1, 50, hour, BOUNDS)
    assert cat.state == IDLE


def run(seed, personality=None):
    cat, _ = brain(seed, personality)
    seen = []
    for _ in range(3000):
        cat.tick(0.5, 50, NOON, BOUNDS)
        seen.append(facts(cat))
    return seen


def test_the_same_seed_gives_the_same_run_and_a_run_visits_every_state():
    assert run(3) == run(3) != run(4)
    assert {state for state, _, _ in run(3)} == {IDLE, WANDER, SLEEP}


def test_a_brain_keeps_the_personality_it_was_made_with():
    lazy = Personality(1.0, 0.5, 0.5)
    cat, _ = brain(0, lazy)
    assert cat.personality is lazy
    assert Brain(random.Random(0)).personality is None
    with pytest.raises(AttributeError):
        cat.personality = MIDDLE
    assert cat.personality is lazy


@pytest.mark.parametrize("wrong", [{"lazy": 0.5, "playful": 0.5, "shy": 0.5}, 0.5, "lazy", (0.5, 0.5, 0.5), Personality])
def test_a_personality_that_is_not_one_is_refused_before_anything_is_drawn(wrong):
    rng = random.Random(0)
    before = rng.getstate()
    with pytest.raises(ValueError, match="^personality must be"):
        Brain(rng, wrong)
    assert rng.getstate() == before


def test_without_a_personality_and_with_one_in_the_middle_a_run_is_as_it_was():
    as_it_was = run(3)
    # Written down from the brain as it was before it could have a personality.
    assert as_it_was[-1] == (SLEEP, None, 99.42799848112998)
    assert run(3, None) == as_it_was
    assert run(3, MIDDLE) == as_it_was


def test_tick_hands_the_brains_own_personality_to_weights(monkeypatch):
    heard = []
    real = Brain.weights

    def listening(energy, hour, personality=None):
        heard.append(personality)
        return real(energy, hour, personality)

    monkeypatch.setattr(Brain, "weights", staticmethod(listening))
    lazy = Personality(1.0, 0.0, 0.5)
    for personality in (lazy, None):
        cat, _ = brain(0, personality)
        cat.tick(0.1, 50, NOON, BOUNDS)
    assert len(heard) == 2 and heard[0] is lazy and heard[1] is None


def test_over_the_same_seeds_the_laziest_cat_sleeps_more_often_than_the_least_lazy():
    def sleeps(lazy):
        cat = Personality(lazy=lazy, playful=0.5, shy=0.5)
        return sum(after_idle(seed, 50, NOON, personality=cat).state == SLEEP for seed in SEEDS)

    assert sleeps(1.0) > sleeps(0.5) > sleeps(0.0) > 0
    assert sleeps(0.5) == sum(after_idle(seed, 50, NOON).state == SLEEP for seed in SEEDS)


def test_over_the_same_seeds_the_most_playful_cat_walks_more_often_than_the_least():
    def walks(playful):
        cat = Personality(lazy=0.5, playful=playful, shy=0.5)
        return sum(after_idle(seed, 50, NOON, personality=cat).state == WANDER for seed in SEEDS)

    assert walks(1.0) > walks(0.5) > walks(0.0) > 0
    assert walks(0.5) == sum(after_idle(seed, 50, NOON).state == WANDER for seed in SEEDS)
