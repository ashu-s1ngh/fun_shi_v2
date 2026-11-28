import math

import pytest

from deskcat.needs import Energy


def test_starts_rested_and_a_given_value_is_kept_inside_0_to_100():
    assert Energy().value == 100
    assert Energy(40).value == 40
    assert Energy(150).value == 100
    assert Energy(-5).value == 0
    assert Energy(10**400).value == 100


def test_a_value_set_later_is_checked_the_same_way():
    energy = Energy(40)
    energy.value = 150
    assert energy.value == 100
    with pytest.raises(ValueError):
        energy.value = math.nan
    assert energy.value == 100


@pytest.mark.parametrize("value", [math.nan, math.inf, -math.inf, None, "50", True])
def test_a_value_that_is_not_a_real_number_is_refused(value):
    with pytest.raises(ValueError):
        Energy(value)


def test_falls_while_awake_and_rises_while_asleep_at_fixed_rates_per_minute():
    energy = Energy(50)
    energy.tick(60, asleep=False)
    assert energy.value == 50 - Energy.FALL_PER_MINUTE == 48
    energy.tick(60, asleep=True)
    assert energy.value == 48 + Energy.RISE_PER_MINUTE == 58
    energy.tick(30, asleep=False)
    assert energy.value == 57


@pytest.mark.parametrize(("asleep", "end"), [(False, 0), (True, 100)])
def test_never_leaves_0_to_100(asleep, end):
    energy = Energy(50)
    for _ in range(1000):
        energy.tick(7, asleep=asleep)
        assert 0 <= energy.value <= 100
    assert energy.value == end
    for seconds in (math.inf, 1e308, 10**400):
        energy.tick(seconds, asleep=asleep)
        assert energy.value == end


def test_many_small_ticks_add_up_to_one_large_tick():
    energy = Energy(50)
    for _ in range(600):
        energy.tick(0.1, asleep=False)
    assert energy.value == pytest.approx(48)


def test_a_short_absence_raises_energy_by_the_rest_it_gave():
    energy = Energy(40)
    energy.catch_up(90)
    assert energy.value == 40 + 1.5 * Energy.RISE_PER_MINUTE == 55


def test_a_long_absence_gives_full_energy():
    energy = Energy(0)
    energy.catch_up(8 * 60 * 60)
    assert energy.value == 100


@pytest.mark.parametrize("seconds", [-3600, 0, math.nan])
def test_a_clock_that_moved_back_or_did_not_move_changes_nothing(seconds):
    energy = Energy(40)
    energy.catch_up(seconds)
    energy.tick(seconds, asleep=False)
    assert energy.value == 40
