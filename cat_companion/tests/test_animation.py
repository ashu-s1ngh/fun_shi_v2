import math

import pytest

from deskcat.animation import LEFT, RIGHT, Player
from deskcat.sprites import ANIMATIONS, Animation, mirror

# One-row stand-ins for frames, so the tests do not depend on the art.
A, B, C, X, Y = ("a.",), ("b.",), ("c.",), ("x.",), ("y.",)
TABLE = {
    "loop": Animation((A, B, C), fps=2, loops=True),
    "once": Animation((X, Y), fps=4, loops=False),
    "fast": Animation((A, B, C), fps=8, loops=True),
}


def player(name="loop"):
    return Player(name, TABLE)


def test_starts_on_the_first_idle_frame_facing_right():
    cat = Player()
    assert (cat.name, cat.facing, cat.finished) == ("idle", RIGHT, False)
    assert cat.frame is ANIMATIONS["idle"].frames[0]


def test_looping_animation_wraps_and_never_finishes():
    cat = player()
    seen = []
    for _ in range(7):
        seen.append(cat.frame)
        cat.advance(0.5)
        assert not cat.finished
    assert seen == [A, B, C, A, B, C, A]


def test_play_once_animation_stops_on_its_last_frame_and_reports_finished():
    cat = player("once")
    assert (cat.frame, cat.finished) == (X, False)
    cat.advance(0.25)
    assert (cat.frame, cat.finished) == (Y, False)
    cat.advance(0.25)
    assert (cat.frame, cat.finished) == (Y, True)
    cat.advance(100)
    assert (cat.frame, cat.finished) == (Y, True)


@pytest.mark.parametrize(("seconds", "frame"), [(0.49, A), (0.5, B), (1.75, A), (2.0, B), (301.0, C)])
def test_one_large_time_step_lands_on_the_right_frame(seconds, frame):
    cat = player()
    cat.advance(seconds)
    assert cat.frame == frame


def test_ten_ticks_of_a_tenth_of_a_second_count_as_one_second():
    cat = player()
    for _ in range(10):
        cat.advance(0.1)
    assert cat.frame == C


@pytest.mark.parametrize("seconds", [-10, 0, math.nan, -math.inf])
def test_time_going_backwards_or_standing_still_changes_nothing(seconds):
    cat = player()
    cat.advance(0.5)
    cat.advance(seconds)
    assert cat.frame == B


@pytest.mark.parametrize("seconds", [1e308, 10**400, math.inf])
def test_an_absurdly_long_time_still_gives_a_frame(seconds):
    cat = player()
    cat.advance(seconds)
    assert cat.frame in (A, B, C) and not cat.finished
    cat.play("once")
    cat.advance(seconds)
    assert (cat.frame, cat.finished) == (Y, True)


def test_small_ticks_stay_in_step_over_a_long_run():
    cat = player("fast")
    for tick in range(1, 50_001):
        cat.advance(0.1)
        assert cat.frame == (A, B, C)[tick * 8 // 10 % 3], tick


def test_playing_the_current_animation_does_not_restart_it_but_another_starts_at_its_first_frame():
    cat = player()
    cat.advance(0.5)
    cat.play("loop")
    assert cat.frame == B
    cat.play("once")
    assert (cat.name, cat.frame) == ("once", X)
    cat.play("loop")
    assert cat.frame == A


@pytest.mark.parametrize("name", ["moonwalk", None])
def test_unknown_animation_is_refused_and_the_current_one_keeps_playing(name):
    cat = player()
    cat.advance(0.5)
    with pytest.raises(KeyError):
        cat.play(name)
    assert (cat.name, cat.frame) == ("loop", B)
    with pytest.raises(KeyError):
        Player(name, TABLE)


@pytest.mark.parametrize("broken", [Animation((), 2, True), Animation((A,), 0, True), Animation((A,), -2, False)])
def test_an_animation_with_no_frames_or_no_speed_is_refused(broken):
    table = {**TABLE, "broken": broken}
    with pytest.raises(ValueError):
        Player("broken", table)
    cat = Player("loop", table)
    cat.advance(0.5)
    with pytest.raises(ValueError):
        cat.play("broken")
    assert (cat.name, cat.frame) == ("loop", B)


def test_facing_left_gives_the_mirrored_frame_and_other_sides_are_refused():
    cat = player()
    cat.facing = LEFT
    assert cat.frame == mirror(A) == (".a",)
    cat.facing = RIGHT
    assert cat.frame == A
    with pytest.raises(ValueError):
        cat.facing = "up"
    assert cat.facing == RIGHT


def test_every_animation_in_the_real_table_can_be_played_to_its_end():
    cat = Player()
    for name, animation in ANIMATIONS.items():
        cat.play(name)
        assert cat.frame is animation.frames[0]
        cat.advance(len(animation.frames) / animation.fps)
        assert cat.finished is (not animation.loops)
        assert cat.frame is animation.frames[0 if animation.loops else -1]
