import random
from datetime import datetime

from deskcat.cat import Cat
from deskcat.hand import DRAG_AFTER, Hand
from deskcat.world import World

NOON = datetime(2026, 11, 28, 12, 0, 0)


class FakeCat:
    """Writes down what the hand does to it, and goes where it is put."""

    def __init__(self, x=100.0, y=0.0):
        self.x, self.y, self.calls = x, y, []

    def pick_up(self):
        self.calls.append("pick_up")

    def poke(self):
        self.calls.append("poke")

    def drag_to(self, x, y):
        self.calls.append(("drag_to", x, y))
        self.x, self.y = x, y

    def drop(self, x, y):
        self.calls.append(("drop", x, y))
        self.x, self.y = x, y


def real_cat():
    """Standing at x 100 on a ground 1000 wide, under 500 of air."""
    return Cat(World((0, 1000, 500), 100), random.Random(0))


def test_a_press_and_release_without_movement_is_a_click():
    cat = FakeCat()
    hand = Hand(cat)
    hand.press(110, 20)
    assert cat.calls == []
    hand.release(110, 20)
    assert cat.calls == ["poke"]


def test_a_movement_under_the_threshold_is_still_a_click():
    assert DRAG_AFTER == 4.0
    cat = FakeCat()
    hand = Hand(cat)
    hand.press(110, 20)
    hand.move(112, 23)  # 3.6 away
    hand.move(110, 16.1)
    hand.release(113.9, 20)
    assert cat.calls == ["poke"]


def test_crossing_the_threshold_picks_up_once_and_the_cat_follows_the_pointer():
    cat = FakeCat(x=100.0, y=0.0)
    hand = Hand(cat)
    hand.press(110, 20)
    hand.move(110, 24)  # exactly the threshold: held by its spot 10 right, 24 up
    assert cat.calls == ["pick_up", ("drag_to", 100.0, 0.0)]
    hand.move(300, 224)
    hand.move(50.5, 80)
    hand.release(60, 90)
    assert cat.calls[2:] == [("drag_to", 290.0, 200.0), ("drag_to", 40.5, 56.0), ("drop", 50.0, 66.0)]


def test_the_threshold_counts_from_the_press_and_not_from_the_last_move():
    cat = FakeCat()
    hand = Hand(cat)
    hand.press(0, 0)
    for step in (1, 2, 3):
        hand.move(step, 0)
    assert cat.calls == []
    hand.move(4, 0)
    assert cat.calls[0] == "pick_up"


def test_a_cat_that_walked_on_before_the_pick_up_does_not_jump():
    cat = FakeCat(x=100.0)
    hand = Hand(cat)
    hand.press(110, 20)
    cat.x = 130.0
    hand.move(120, 20)
    hand.move(125, 30)
    assert cat.calls == ["pick_up", ("drag_to", 130.0, 0.0), ("drag_to", 135.0, 10.0)]


def test_a_move_or_a_release_without_a_press_does_nothing():
    cat = FakeCat()
    hand = Hand(cat)
    hand.move(500, 500)
    hand.release(500, 500)
    hand.press(10, 10)
    hand.release(10, 10)
    hand.move(900, 900)  # the button is up again
    hand.release(900, 900)
    assert cat.calls == ["poke"]


def test_a_second_gesture_starts_clean():
    cat = FakeCat()
    hand = Hand(cat)
    hand.press(110, 20)
    hand.move(114, 20)
    hand.release(214, 20)
    assert (cat.x, cat.y) == (200.0, 0.0)
    del cat.calls[:]

    hand.press(215, 5)  # a click after a drag is a click
    hand.release(215, 5)
    hand.press(215, 5)  # and a drag after it holds the cat by the new spot
    hand.move(215, 10)
    hand.release(215, 110)
    assert cat.calls == ["poke", "pick_up", ("drag_to", 200.0, 0.0), ("drop", 200.0, 100.0)]


def test_a_second_press_restarts_a_click_but_never_a_drag():
    cat = FakeCat()
    hand = Hand(cat)
    hand.press(110, 20)
    hand.press(500, 20)  # no drag yet: counted from here now
    hand.move(502, 20)
    assert cat.calls == []
    hand.move(510, 20)
    hand.press(0, 0)  # the release before it was lost: the cat is still held
    hand.move(520, 20)
    hand.release(520, 20)
    assert cat.calls == ["pick_up", ("drag_to", 100.0, 0.0), ("drag_to", 110.0, 0.0), ("drop", 110.0, 0.0)]


def test_a_real_cat_is_carried_by_the_spot_it_was_taken_by_and_falls_when_let_go():
    cat = real_cat()
    hand = Hand(cat)
    hand.press(120, 30)
    hand.move(120, 34)
    assert cat.held and (cat.x, cat.y) == (100, 0)
    hand.move(420, 334)
    assert (cat.x, cat.y) == (400, 300)
    hand.move(5000, 5000)  # off the screen: the cat stops at the edge
    assert (cat.x, cat.y) == (1000, 500)
    hand.release(420, 334)  # and is still held by the same spot afterwards
    assert not cat.held and (cat.x, cat.y) == (400, 300)

    cat.tick(0.1, NOON)
    assert cat.animation == "fall" and 0 < cat.y < 300


def test_a_click_on_a_real_cat_sits_it_down_and_a_drop_on_the_ground_leaves_it_standing():
    cat = real_cat()
    hand = Hand(cat)
    hand.press(120, 30)
    hand.release(121, 31)
    assert cat.sitting and not cat.held

    hand.press(120, 30)
    hand.move(124, 30)
    assert cat.animation == "dragged"
    hand.release(224, 30)
    assert (cat.x, cat.y, cat.held, cat.sitting, cat.animation) == (200, 0, False, False, "idle")


def test_a_cat_that_something_else_put_down_is_neither_moved_nor_poked():
    cat = real_cat()
    hand = Hand(cat)
    hand.press(120, 30)
    hand.move(124, 30)
    hand.move(224, 30)
    cat.drop(cat.x, cat.y)
    hand.move(700, 400)
    hand.release(700, 400)
    assert (cat.x, cat.y, cat.held, cat.sitting) == (200, 0, False, False)
