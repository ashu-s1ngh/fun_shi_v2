import json
import math
import random

import pytest

from deskcat.personality import Personality

TRAITS = ("lazy", "playful", "shy")
MIDDLE = {"lazy": 0.5, "playful": 0.5, "shy": 0.5}
BAD_VALUES = [-0.01, 1.01, -1, 2, math.nan, math.inf, -math.inf, True, False, "0.5", None]


def test_the_traits_are_kept_as_given_and_both_ends_of_the_range_are_allowed():
    cat = Personality(lazy=0.0, playful=0.25, shy=1.0)
    assert (cat.lazy, cat.playful, cat.shy) == (0.0, 0.25, 1.0)
    assert Personality(0, 1, 1) == Personality(0.0, 1.0, 1.0)


def test_the_same_seed_gives_the_same_cat_and_two_seeds_differ():
    assert Personality.roll(random.Random(7)) == Personality.roll(random.Random(7))
    assert Personality.roll(random.Random(7)) != Personality.roll(random.Random(8))


def test_a_roll_draws_three_numbers_in_the_order_lazy_playful_shy():
    rng = random.Random(7)
    drawn = [rng.random() for _ in range(4)]
    rng = random.Random(7)
    cat = Personality.roll(rng)
    assert [cat.lazy, cat.playful, cat.shy] == drawn[:3]
    assert rng.random() == drawn[3]


def test_every_rolled_trait_is_inside_0_to_1():
    rng = random.Random(1)
    for _ in range(200):
        assert all(0.0 <= value <= 1.0 for value in Personality.roll(rng).to_dict().values())


@pytest.mark.parametrize("trait", TRAITS)
@pytest.mark.parametrize("value", BAD_VALUES)
def test_a_bad_value_is_refused_for_each_trait_and_the_trait_is_named(trait, value):
    with pytest.raises(ValueError, match=f"^{trait} must be"):
        Personality(**{**MIDDLE, trait: value})


def test_to_dict_gives_the_three_traits_by_name():
    assert Personality(0.31, 0.8, 0.5).to_dict() == {"lazy": 0.31, "playful": 0.8, "shy": 0.5}


def test_a_cat_comes_back_equal_from_its_dict_also_through_json():
    cat = Personality.roll(random.Random(3))
    assert Personality.from_dict(cat.to_dict()) == cat
    assert Personality.from_dict(json.loads(json.dumps(cat.to_dict()))) == cat


def test_from_dict_ignores_other_keys():
    assert Personality.from_dict({**MIDDLE, "brave": 2, "name": "Mochi"}) == Personality(**MIDDLE)


@pytest.mark.parametrize("trait", TRAITS)
def test_from_dict_gives_none_when_a_trait_is_missing(trait):
    found = dict(MIDDLE)
    del found[trait]
    assert Personality.from_dict(found) is None


@pytest.mark.parametrize("trait", TRAITS)
@pytest.mark.parametrize("value", [*BAD_VALUES, [0.5], {"value": 0.5}])
def test_from_dict_gives_none_for_one_bad_number_and_keeps_no_half_cat(trait, value):
    assert Personality.from_dict({**MIDDLE, trait: value}) is None


@pytest.mark.parametrize("found", [None, [0.5, 0.5, 0.5], list(MIDDLE.items()), "lazy", 0.5, True, {}])
def test_from_dict_gives_none_for_anything_that_is_not_a_dict_of_the_three(found):
    assert Personality.from_dict(found) is None


def test_a_cat_cannot_be_changed_after_it_is_made():
    cat = Personality(**MIDDLE)
    for trait in TRAITS:
        with pytest.raises(AttributeError):
            setattr(cat, trait, 0.9)
        with pytest.raises(AttributeError):
            delattr(cat, trait)
    assert cat == Personality(**MIDDLE)
