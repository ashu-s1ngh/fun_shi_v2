import pytest

from deskcat.sprites import (
    ANIMATIONS,
    CLEAR,
    DRAGGED,
    FALL,
    IDLE,
    LAND,
    ORANGE_TABBY,
    SIT,
    SIZE,
    SLEEP,
    WALK,
    _with_rows,
    mirror,
    to_rgba,
)

# Frame counts from spec section 3. "Fall and land" (4) is two entries: fall
# loops while the cat is in the air, land plays once.
V1_FRAME_COUNTS = {"idle": 4, "walk": 6, "sit": 2, "sleep": 4, "dragged": 2, "fall": 2, "land": 2}
# Frames a second, as chosen for the cat: idle, sit and dragged are slow on purpose.
V1_SPEEDS = {"idle": 2, "walk": 10, "sit": 1, "sleep": 1, "dragged": 5, "fall": 10, "land": 10}

FRAMES = [
    (f"{name} {number}", frame)
    for name, animation in ANIMATIONS.items()
    for number, frame in enumerate(animation.frames)
]
each_frame = pytest.mark.parametrize("frame", [f for _, f in FRAMES], ids=[n for n, _ in FRAMES])


@each_frame
def test_frame_is_32_by_32(frame):
    assert len(frame) == SIZE == 32
    assert {len(row) for row in frame} == {SIZE}


@each_frame
def test_every_character_is_in_the_palette(frame):
    assert set("".join(frame)) <= set(ORANGE_TABBY)


@each_frame
def test_mirroring_twice_gives_the_original(frame):
    assert mirror(frame) != frame
    assert mirror(mirror(frame)) == frame


@each_frame
def test_rgba_has_four_bytes_per_pixel_and_clear_pixels_are_clear(frame):
    rgba = to_rgba(frame, ORANGE_TABBY)
    assert len(rgba) == 32 * 32 * 4
    for position, char in enumerate("".join(frame)):
        assert (rgba[position * 4 + 3] == 0) == (char == CLEAR)


def test_rgba_runs_left_to_right_from_the_top_row():
    frame = ("k" + CLEAR * 31,) + (CLEAR * 32,) * 31
    rgba = to_rgba(frame, ORANGE_TABBY)
    assert rgba[:4] == bytes(ORANGE_TABBY["k"])
    assert to_rgba(mirror(frame), ORANGE_TABBY)[31 * 4 : 32 * 4] == rgba[:4]


def test_palette_colours_are_fully_opaque_or_fully_clear():
    assert ORANGE_TABBY[CLEAR][3] == 0
    for char, colour in ORANGE_TABBY.items():
        assert len(char) == 1 and len(colour) == 4
        assert all(0 <= part <= 255 for part in colour)
        assert colour[3] in (0, 255)


def test_table_holds_exactly_the_v1_animations_with_the_frame_counts_from_the_spec():
    assert {name: len(animation.frames) for name, animation in ANIMATIONS.items()} == V1_FRAME_COUNTS
    assert ANIMATIONS["idle"].frames is IDLE and ANIMATIONS["walk"].frames is WALK
    for animation in ANIMATIONS.values():
        assert len(set(animation.frames)) == len(animation.frames)
        assert animation.fps > 0
        # The app ticks 10 times a second; see the note above ANIMATIONS.
        assert 10 % animation.fps == 0


def test_each_animation_plays_at_the_speed_chosen_for_it():
    assert {name: animation.fps for name, animation in ANIMATIONS.items()} == V1_SPEEDS


def test_land_is_the_only_animation_that_plays_once():
    assert [name for name, animation in ANIMATIONS.items() if animation.loops is False] == ["land"]
    assert all(animation.loops is True for name, animation in ANIMATIONS.items() if name != "land")


def test_poses_on_the_ground_touch_the_bottom_row():
    for name in ("idle", "walk", "sit", "sleep"):
        for frame in ANIMATIONS[name].frames:
            assert set(frame[-1]) != {CLEAR}


def test_walk_moves_only_the_lower_legs():
    for frame in WALK:
        assert frame[:28] == IDLE[0][:28]
        assert frame[28:] != IDLE[0][28:]


def test_sitting_cat_moves_only_its_tail_and_keeps_its_eyes_open():
    assert SIT[0][:27] == SIT[1][:27]
    assert all("e" in "".join(frame) for frame in SIT)


def test_sleeping_cat_has_its_eyes_shut_breathes_and_grows_a_zzz():
    assert all("e" not in "".join(frame) for frame in SLEEP)
    # Row 18 left of the head is empty unless the back has risen into it.
    assert [set(frame[18][:15]) != {CLEAR} for frame in SLEEP] == [False, True, False, True]
    letters = [sum(len(row) - row.count(CLEAR) for row in frame[:17]) for frame in SLEEP]
    assert letters[0] == 0 and letters == sorted(set(letters))


def test_a_character_missing_from_the_palette_is_refused():
    frame = ("?" + CLEAR * 31,) + (CLEAR * 32,) * 31
    with pytest.raises(KeyError):
        to_rgba(frame, ORANGE_TABBY)


def test_falling_cat_is_off_the_ground_with_wide_eyes():
    for frame in FALL:
        assert set(frame[-1]) == {CLEAR}
        assert "".join(frame).count("e") > "".join(IDLE[0]).count("e")


def test_landing_cat_squashes_down_then_rises_towards_standing():
    def top(frame):
        return next(number for number, row in enumerate(frame) if set(row) != {CLEAR})

    assert top(LAND[0]) > top(LAND[1]) > top(IDLE[0])
    assert "e" not in "".join(LAND[0]) and "e" in "".join(LAND[1])
    assert all(set(frame[-1]) != {CLEAR} for frame in LAND)


def test_idle_moves_only_the_tail_tip_and_the_eyes_and_blinks_once():
    for frame in IDLE[1:]:
        changed = {number for number in range(SIZE) if frame[number] != IDLE[0][number]}
        assert changed and changed <= {9, 10, 11, 12}
    assert ["e" in "".join(frame) for frame in IDLE] == [True, True, False, True]


def test_dragged_cat_is_held_at_the_top_with_eyes_open_and_swings_only_its_lower_legs_and_tail():
    assert DRAGGED[0][:27] == DRAGGED[1][:27]
    for frame in DRAGGED:
        assert set(frame[1]) != {CLEAR}
        assert "e" in "".join(frame) and "w" in "".join(frame)


def test_replacing_a_row_that_is_not_in_the_frame_is_refused():
    assert _with_rows(IDLE[0], {31: CLEAR * SIZE})[31] == CLEAR * SIZE
    for number in (-1, 32, 99):
        with pytest.raises(ValueError):
            _with_rows(IDLE[0], {number: CLEAR * SIZE})
