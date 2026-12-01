import pytest

from deskcat.animation import Player
from deskcat.sprites import (
    ANIMATIONS,
    BED,
    CLEAR,
    DRAGGED,
    FALL,
    FURNITURE,
    IDLE,
    LAND,
    ORANGE_TABBY,
    PIECES,
    POUNCE,
    RUN,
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
# What came after v1, kept apart from the v1 lines above. Spec section 3 has
# Run with 6 frames and Pounce with 5; their speeds are the ones chosen for the
# cat that chases the dot and wins it.
LATER_FRAME_COUNTS = {"run": 6, "pounce": 5}
LATER_SPEEDS = {"run": 10, "pounce": 10}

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


def test_table_holds_exactly_the_v1_animations_and_the_later_ones_with_the_frame_counts_from_the_spec():
    counts = {name: len(animation.frames) for name, animation in ANIMATIONS.items()}
    assert counts == {**V1_FRAME_COUNTS, **LATER_FRAME_COUNTS}
    assert len(V1_FRAME_COUNTS) == 7 and not set(V1_FRAME_COUNTS) & set(LATER_FRAME_COUNTS)
    assert ANIMATIONS["idle"].frames is IDLE and ANIMATIONS["walk"].frames is WALK
    for animation in ANIMATIONS.values():
        assert len(set(animation.frames)) == len(animation.frames)
        assert animation.fps > 0
        # The app ticks 10 times a second; see the note above ANIMATIONS.
        assert 10 % animation.fps == 0


def test_each_animation_of_v1_and_each_later_one_plays_at_the_speed_chosen_for_it():
    assert {name: animation.fps for name, animation in ANIMATIONS.items()} == {**V1_SPEEDS, **LATER_SPEEDS}
    assert set(V1_SPEEDS) == set(V1_FRAME_COUNTS) and set(LATER_SPEEDS) == set(LATER_FRAME_COUNTS)


def test_land_and_pounce_are_the_only_animations_that_play_once_and_every_other_one_loops():
    assert [name for name, animation in ANIMATIONS.items() if animation.loops is False] == ["land", "pounce"]
    assert all(animation.loops is True for name, animation in ANIMATIONS.items() if name not in ("land", "pounce"))


def test_poses_on_the_ground_touch_the_bottom_row():
    for name in ("idle", "walk", "sit", "sleep"):
        for frame in ANIMATIONS[name].frames:
            assert set(frame[-1]) != {CLEAR}


def test_walk_moves_only_the_lower_legs():
    for frame in WALK:
        assert frame[:28] == IDLE[0][:28]
        assert frame[28:] != IDLE[0][28:]


def test_the_run_is_six_frames_each_unlike_the_others_and_unlike_the_walk_and_the_standing_cat():
    assert len(RUN) == 6 and len(set(RUN)) == 6
    assert not set(RUN) & {*WALK, IDLE[0]}


def test_the_run_moves_only_the_legs_below_the_bellys_line_and_draws_them_with_the_walks_letters():
    for frame in RUN:
        assert frame[:27] == IDLE[0][:27] and frame[27:] != IDLE[0][27:]
        legs = "".join(frame[27:])
        # Outline, fur and paws, and four paws of two as the walk has them: no new colour.
        assert set(legs) <= set("kow" + CLEAR) and legs.count("w") == 8


def test_the_run_has_no_foot_on_the_ground_while_it_is_stretched_out_and_one_in_every_other_frame():
    assert [set(frame[-1]) != {CLEAR} for frame in RUN] == [True, True, False, True, True, True]


def reach(frames):
    """The leftmost and the rightmost column that the lower legs of these frames are drawn on."""
    columns = [x for frame in frames for row in frame[28:] for x, char in enumerate(row) if char != CLEAR]
    return min(columns), max(columns)


def test_the_run_reaches_further_back_and_further_forward_in_one_frame_than_any_walk_frame_does():
    (back, forward), (far_back, far_forward) = reach(WALK), reach([RUN[2]])
    assert far_back < back and far_forward > forward
    # By three columns each way, and the stretched frame is the one that reaches furthest.
    assert (back, forward) == (4, 27) and (far_back, far_forward) == (1, 30) == reach(RUN)


def test_every_leg_of_the_run_is_closed_by_its_outline_and_joins_the_belly():
    def beside(x, y):
        return [(a, b) for a, b in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)) if 0 <= a < SIZE and b < SIZE]

    for frame in RUN:
        drawn = {(x, y) for y in range(26, SIZE) for x in range(SIZE) if frame[y][x] != CLEAR}
        for x, y in drawn:
            # Below the belly's line fur and paw never lie next to nothing, nor at the frame's edge.
            closed = len(beside(x, y)) == 4 and set(beside(x, y)) <= drawn
            assert y == 26 or frame[y][x] == "k" or closed
        # From the belly's line, row 26, every leg is reached: nothing hangs loose.
        reached = todo = {(x, y) for x, y in drawn if y == 26}
        while todo:
            todo = {place for x, y in todo for place in beside(x, y)} & drawn - reached
            reached = reached | todo
        assert reached == drawn


def test_the_run_stands_in_the_table_right_after_the_walk_with_its_own_six_frames_and_goes_round():
    run = ANIMATIONS["run"]
    assert run.frames is RUN and run.loops is True and run.fps == 10
    assert list(ANIMATIONS)[:3] == ["idle", "walk", "run"]
    # Under its own name and no other.
    for name, animation in ANIMATIONS.items():
        assert name == "run" or not set(animation.frames) & set(RUN)


def test_a_player_shows_each_of_the_six_run_frames_for_one_tick_and_goes_round_to_the_first_again():
    player, seen = Player("run"), []
    for _ in range(13):
        seen.append(player.frame)
        player.advance(0.1)
    assert seen == [*RUN, *RUN, RUN[0]] and len(set(seen)) == 6
    assert player.name == "run" and not player.finished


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


def top(frame):
    """The number of the first row of this frame that is not all clear."""
    return next(number for number, row in enumerate(frame) if set(row) != {CLEAR})


def test_the_pounce_is_five_frames_each_unlike_the_others_and_unlike_every_frame_of_the_other_animations():
    assert len(POUNCE) == 5 and len(set(POUNCE)) == 5
    for name, animation in ANIMATIONS.items():
        assert name == "pounce" or not set(POUNCE) & set(animation.frames)


def test_the_pounce_starts_and_ends_lower_than_the_standing_cat_and_is_higher_than_it_in_the_air():
    assert top(POUNCE[0]) > top(IDLE[0]) and top(POUNCE[4]) > top(IDLE[0])
    assert top(POUNCE[2]) < top(IDLE[0])


def test_the_pounce_has_no_foot_on_the_ground_in_the_air_and_one_in_every_other_frame():
    assert [set(frame[-1]) != {CLEAR} for frame in POUNCE] == [True, True, False, True, True]


def test_the_pounce_pushes_off_with_the_front_paws_up_and_comes_down_with_the_hind_feet_up():
    # On the bottom row the hind feet stand before column 16 and the front paws from it on.
    assert set(POUNCE[1][-1][:16]) != {CLEAR} and set(POUNCE[1][-1][16:]) == {CLEAR}
    assert set(POUNCE[3][-1][:16]) == {CLEAR} and set(POUNCE[3][-1][16:]) != {CLEAR}


def test_the_pounce_keeps_the_eyes_open_in_all_five():
    for frame in POUNCE:
        assert "".join(frame).count("e") >= "".join(IDLE[0]).count("e")


def test_the_pounce_stands_in_the_table_at_the_end_right_after_the_land_with_its_own_five_frames_and_plays_once():
    pounce = ANIMATIONS["pounce"]
    assert pounce.frames is POUNCE and pounce.loops is False and pounce.fps == 10
    assert list(ANIMATIONS)[-2:] == ["land", "pounce"]
    # Under its own name and no other.
    for name, animation in ANIMATIONS.items():
        assert name == "pounce" or not set(animation.frames) & set(POUNCE)
    # The tests for every frame hold all five, brought by the table.
    assert [name for name, frame in FRAMES if frame in POUNCE] == [f"pounce {number}" for number in range(5)]


def test_a_player_shows_each_of_the_five_pounce_frames_for_one_tick_then_is_finished_and_stays_on_the_last():
    player, seen = Player("pounce"), []
    for _ in range(5):
        assert not player.finished
        seen.append(player.frame)
        player.advance(0.1)
    assert seen == list(POUNCE) and player.finished and player.frame == POUNCE[4]
    for seconds in (0.1, 1, 3600):
        player.advance(seconds)
        assert player.finished and player.frame == POUNCE[4] and player.name == "pounce"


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


# The furniture. Its grids are not in FRAMES above: that list is the cat's,
# held to the coat's palette.
SOLID = {char: colour for char, colour in FURNITURE.items() if char != CLEAR}


def bed_left_showing(frame):
    """The bed's pixels, as (column, row), that a cat's frame laid over it leaves to be seen."""
    return [
        (column, row)
        for row in range(SIZE)
        for column in range(SIZE)
        if BED[row][column] != CLEAR and frame[row][column] == CLEAR
    ]


def test_the_furniture_palette_is_clear_plus_three_to_five_solid_colours_each_under_one_capital_letter():
    assert FURNITURE[CLEAR] == (0, 0, 0, 0)
    assert 3 <= len(SOLID) <= 5 and len(set(SOLID.values())) == len(SOLID)
    for char, colour in FURNITURE.items():
        assert char == CLEAR or (len(char) == 1 and "A" <= char <= "Z")
        assert len(colour) == 4 and all(isinstance(part, int) and 0 <= part <= 255 for part in colour)
        assert colour[3] == (0 if char == CLEAR else 255)


def test_the_furniture_shares_no_letter_with_the_coat_but_the_clear_one():
    assert set(FURNITURE) & set(ORANGE_TABBY) == {CLEAR}


def test_no_furniture_colour_is_one_of_the_cats_and_none_is_the_windows_see_through_colour():
    assert not set(SOLID.values()) & set(ORANGE_TABBY.values())
    assert (255, 0, 255, 255) not in SOLID.values()


def test_the_bed_is_32_by_32_in_the_furnitures_letters_and_makes_4096_bytes():
    assert len(BED) == SIZE and {len(row) for row in BED} == {SIZE}
    assert set("".join(BED)) <= set(FURNITURE)
    assert len(to_rgba(BED, FURNITURE)) == 4096


def test_the_bed_stands_on_the_bottom_row_and_its_top_twelve_rows_are_clear():
    assert set(BED[-1]) != {CLEAR}
    assert all(set(row) == {CLEAR} for row in BED[:12])


def test_the_bed_is_the_same_from_both_sides():
    assert mirror(BED) == BED


@pytest.mark.parametrize("frame", SLEEP, ids=[f"sleep {number}" for number in range(len(SLEEP))])
def test_under_a_sleeping_cat_the_bed_still_shows_above_its_back_and_at_both_ends(frame):
    showing = bed_left_showing(frame)
    assert len(SLEEP) == 4 and len(showing) >= 40
    assert any(row < 18 for _, row in showing)
    assert any(column == 0 for column, _ in showing)
    assert any(column == SIZE - 1 for column, _ in showing)


def test_no_frame_of_the_cat_holds_a_capital_letter():
    for name, animation in ANIMATIONS.items():
        for frame in animation.frames:
            assert not any(char.isupper() for char in "".join(frame)), name


def test_the_table_of_pieces_holds_the_bed_alone_and_its_grid_is_the_bed_itself():
    assert list(PIECES) == ["bed"]
    assert PIECES["bed"] is BED


@pytest.mark.parametrize("name", PIECES)
def test_every_piece_has_a_name_in_small_letters_and_a_32_by_32_grid_in_the_furnitures_letters_that_stands_on_the_bottom_row(
    name,
):
    grid = PIECES[name]
    assert name.isascii() and name.isalpha() and name.islower()
    assert len(grid) == SIZE and {len(row) for row in grid} == {SIZE}
    assert set("".join(grid)) <= set(FURNITURE)
    assert len(to_rgba(grid, FURNITURE)) == 4096
    assert set(grid[-1]) != {CLEAR}


def test_no_piece_has_the_name_of_an_animation():
    assert not set(PIECES) & set(ANIMATIONS)
