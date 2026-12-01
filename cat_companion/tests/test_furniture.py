import math

import pytest

from deskcat.furniture import Piece

RANGE = (0, 1000)
NO_NUMBERS = [math.nan, math.inf, -math.inf, "300", None, True]


def piece(x=None, x_range=RANGE):
    """A bed: put away, or standing at x."""
    bed = Piece("bed", x_range)
    if x is not None:
        bed.place(x)
    return bed


def facts(bed):
    return (bed.name, bed.standing, bed.x)


def test_a_new_piece_is_put_away_with_no_place_and_keeps_the_name_it_was_given():
    bed = Piece("bed", (100, 500))
    assert bed.standing is False and bed.x is None
    assert bed.name == "bed" and Piece("post", RANGE).name == "post"


@pytest.mark.parametrize("x", [300, 300.0, 317.25])
def test_a_placed_piece_stands_at_the_place_and_its_x_is_a_float(x):
    bed = piece()
    assert bed.place(x) is None
    assert bed.standing is True and bed.x == x and type(bed.x) is float
    assert bed.name == "bed"


@pytest.mark.parametrize(
    ("x", "edge"), [(-50, 100.0), (99.5, 100.0), (500.5, 500.0), (5000, 500.0), (-1e300, 100.0), (1e300, 500.0)]
)
def test_a_place_outside_the_range_is_the_nearest_edge(x, edge):
    bed = piece(x, (100, 500))
    assert bed.standing is True and bed.x == edge and type(bed.x) is float


@pytest.mark.parametrize("x", [-900, 40, 900])
def test_a_range_one_point_wide_is_fine_and_the_piece_stands_at_that_point(x):
    bed = piece(x, (40, 40))
    assert bed.standing is True and bed.x == 40


def test_placing_a_standing_piece_again_moves_it_and_it_still_stands():
    bed = piece(300)
    bed.place(120)
    assert facts(bed) == ("bed", True, 120.0)
    bed.place(2000)
    assert facts(bed) == ("bed", True, 1000.0)


@pytest.mark.parametrize("stood", [None, 300], ids=["put away", "standing"])
@pytest.mark.parametrize("bad", [*NO_NUMBERS, 10**400], ids=repr)
def test_a_place_that_is_no_finite_number_is_refused_and_the_piece_is_as_it_was(stood, bad):
    bed = piece(stood)
    before = facts(bed)
    with pytest.raises(ValueError):
        bed.place(bad)
    assert facts(bed) == before and before[1] is (stood is not None)


@pytest.mark.parametrize(
    "x_range",
    [(500, 100), (math.nan, 500), (0, math.nan), (0, math.inf), (-math.inf, 0), (0, True), ("0", 500)]
    + [(500,), (0, 500, 300), (), "ab", "0 to 500", None, 500],
    ids=repr,
)
def test_a_range_that_makes_no_sense_is_refused(x_range):
    with pytest.raises(ValueError):
        Piece("bed", x_range)


@pytest.mark.parametrize(("word", "value"), [("name", "box"), ("standing", True), ("x", 300.0)])
@pytest.mark.parametrize("stood", [None, 300], ids=["put away", "standing"])
def test_name_standing_and_x_cannot_be_set_from_outside(stood, word, value):
    bed = piece(stood)
    before = facts(bed)
    with pytest.raises(AttributeError):
        setattr(bed, word, value)
    assert facts(bed) == before


def test_a_standing_piece_that_is_put_away_has_no_place_does_not_stand_and_keeps_its_name():
    bed = piece(300)
    bed.put_away()
    assert bed.x is None and bed.standing is False and bed.name == "bed"


@pytest.mark.parametrize("stood", [None, 300], ids=["never stood", "stood"])
def test_putting_away_a_piece_that_is_put_away_already_or_never_stood_changes_nothing_and_raises_nothing(stood):
    bed = piece(stood)
    if stood is not None:
        bed.put_away()
    before = facts(bed)
    # Looked at after each one: a call that stood the piece again would be
    # undone by the next.
    for _ in range(3):
        bed.put_away()
        assert facts(bed) == before == ("bed", False, None)


@pytest.mark.parametrize("stood", [None, 300], ids=["put away", "standing"])
def test_putting_away_gives_nothing_back(stood):
    assert piece(stood).put_away() is None


def test_a_piece_placed_after_it_was_put_away_stands_at_the_new_place_with_nothing_of_the_old_one():
    bed = piece(300)
    bed.put_away()
    bed.place(120)
    assert facts(bed) == ("bed", True, 120.0)


@pytest.mark.parametrize(("x", "edge"), [(-50, 100.0), (5000, 500.0)])
def test_the_range_is_kept_through_putting_away_and_a_place_outside_it_is_still_the_nearest_edge(x, edge):
    bed = piece(300, (100, 500))
    bed.put_away()
    bed.place(x)
    assert bed.standing is True and bed.x == edge
