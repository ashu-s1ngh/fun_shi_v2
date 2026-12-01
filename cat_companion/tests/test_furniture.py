import math

import pytest

from deskcat.furniture import BESIDE, Piece
from deskcat.sprites import BED, PIECES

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


def test_a_new_piece_is_put_away_with_no_place_and_keeps_the_name_it_was_given(monkeypatch):
    monkeypatch.setitem(PIECES, "post", BED)
    bed = Piece("bed", (100, 500))
    assert bed.standing is False and bed.x is None
    assert bed.name == "bed" and Piece("post", RANGE).name == "post"


NO_PIECES = ["post", "box", "Bed", " bed", "", None, 3, ["bed"]]


@pytest.mark.parametrize("name", NO_PIECES, ids=repr)
def test_a_name_that_is_no_piece_is_refused_and_the_message_says_the_name(name):
    with pytest.raises(ValueError) as refused:
        Piece(name, RANGE)
    assert f"not {name!r}" in str(refused.value)


@pytest.mark.parametrize("name", NO_PIECES, ids=repr)
@pytest.mark.parametrize("x_range", [(500, 100), None, (0, math.nan)], ids=repr)
def test_a_bad_name_is_refused_before_a_bad_range_is(name, x_range):
    with pytest.raises(ValueError, match="^name must be"):
        Piece(name, x_range)


def test_the_bed_is_a_piece_and_is_taken():
    assert facts(Piece("bed", RANGE)) == ("bed", False, None)


def test_a_name_put_into_the_table_later_is_taken_and_refused_again_once_it_is_gone(monkeypatch):
    with pytest.raises(ValueError):
        Piece("post", RANGE)
    with monkeypatch.context() as table:
        table.setitem(PIECES, "post", BED)
        assert facts(Piece("post", RANGE)) == ("post", False, None)
    with pytest.raises(ValueError):
        Piece("post", RANGE)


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


def test_beside_is_one_cats_width_as_the_cat_is_drawn_today():
    assert BESIDE == 64.0 and type(BESIDE) is float


@pytest.mark.parametrize("cat", [0, 300, 300.0, 317.25, 900])
def test_a_piece_placed_beside_the_cat_stands_to_its_right_by_one_cats_width(cat):
    bed = piece()
    bed.place_beside(cat)
    assert facts(bed) == ("bed", True, cat + 64.0) and type(bed.x) is float


@pytest.mark.parametrize(
    ("cat", "x"),
    [(935.5, 999.5), (936, 1000.0), (936.0, 1000.0), (936.25, 872.25), (937, 873.0), (1000, 936.0)],
)
def test_right_up_to_the_right_edge_itself_and_left_of_the_cat_once_the_right_is_past_it(cat, x):
    bed = piece()
    bed.place_beside(cat)
    assert facts(bed) == ("bed", True, x)


@pytest.mark.parametrize(
    ("x_range", "cat", "x"),
    # Right is past the edge and left of the cat is outside too: the edge nearest to that.
    [((100, 120), 110, 100.0), ((100, 163), 100, 100.0), ((40, 40), 40, 40.0), ((0, 1000), 1e300, 1000.0)]
    # A cat left of the range: the right of it is inside, or is left of the left edge.
    + [((100, 500), 50, 114.0), ((100, 500), 0, 100.0), ((100, 500), -1e300, 100.0)],
)
def test_beside_a_cat_where_neither_side_is_in_the_range_is_the_nearest_edge(x_range, cat, x):
    bed = piece(x_range=x_range)
    bed.place_beside(cat)
    assert facts(bed) == ("bed", True, x)


@pytest.mark.parametrize(("cat", "x"), [(120, 184.0), (950, 886.0), (236, 300.0)])
def test_a_standing_piece_placed_beside_the_cat_is_moved_there(cat, x):
    bed = piece(300)
    bed.place_beside(cat)
    assert facts(bed) == ("bed", True, x)
    bed.put_away()
    bed.place_beside(cat)
    assert facts(bed) == ("bed", True, x)


@pytest.mark.parametrize("stood", [None, 300], ids=["put away", "standing"])
@pytest.mark.parametrize("bad", [*NO_NUMBERS, 10**400, False, [300]], ids=repr)
def test_beside_a_place_that_is_no_finite_number_is_refused_and_the_piece_is_as_it_was(stood, bad):
    bed = piece(stood)
    before = facts(bed)
    with pytest.raises(ValueError, match="^x must be a finite number"):
        bed.place_beside(bad)
    assert facts(bed) == before and before[1] is (stood is not None)


@pytest.mark.parametrize("stood", [None, 300], ids=["put away", "standing"])
@pytest.mark.parametrize("cat", [300, 990])
def test_placing_beside_gives_nothing_back(stood, cat):
    assert piece(stood).place_beside(cat) is None
