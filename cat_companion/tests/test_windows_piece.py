import contextlib
import ctypes
import importlib
import inspect
import sys
import types

import pytest

import deskcat.windows
from deskcat.sprites import FURNITURE, PIECES, SIZE, to_rgba

from .conftest import PROJECT_ROOT
from .test_windows_dot import add_dot_fakes
from .test_windows_window import (
    KEY,
    WORK,
    User32,
    loaded_window,
    missing_from_real_tkinter,
    rows_of,
    said,
    shown,
    used_in_source,
)

SOURCE = PROJECT_ROOT / "deskcat" / "windows" / "piece.py"
MODULE = "deskcat.windows.piece"
WINDOW_MODULE = "deskcat.windows.window"

SIDE = SIZE * 2  # the side of the cat's window, as tests/test_windows_window.py has it

BED = to_rgba(PIECES["bed"], FURNITURE)  # the bed's picture, as the piece is handed it


@contextlib.contextmanager
def loaded_piece(**changed):
    """deskcat.windows.piece, and the window under it that it takes the key
    colour and the size from, bound to a fake tkinter; all of it is gone
    afterwards. The fake Toplevel is the dot's; the fake Label is the
    window's own. `changed` is set on the window before the piece is loaded:
    loaded_piece(SCALE=3) is a piece next to a cat that is drawn larger."""
    before = sys.modules.pop(MODULE, None)
    with loaded_window() as window:
        add_dot_fakes(window.tkinter)
        vars(window).update(changed)
        try:
            yield importlib.import_module(MODULE)
        finally:
            vars(deskcat.windows).pop("piece", None)
            sys.modules.pop(MODULE, None)
            if before is not None:
                sys.modules[MODULE] = before


@pytest.fixture
def win():
    with loaded_piece() as module:
        yield module


@pytest.fixture
def made(win):
    """A piece's window on a root, and only what was asked of Tk for the
    piece: the root's own making is taken out of the list. made.root is that
    root."""
    win.root = win.tkinter.Tk()
    del win.tkinter.log[:]
    win.piece = win.PieceWindow(win.root)
    return win


@pytest.fixture
def user32(monkeypatch):
    """A fake Windows that says where the taskbar is, the one of
    tests/test_windows_window.py: its work area is WORK until user32.area is
    set, and it gives none once user32.answer is 0."""
    user32 = User32()
    monkeypatch.setattr(ctypes, "windll", types.SimpleNamespace(user32=user32), raising=False)
    return user32


def places_of(win):
    """Where the piece's window was put, oldest first: what was asked of its
    geometry after it was made, which is the first and is its size."""
    return [args[0] for args, _ in said(win, "Toplevel.geometry")[1:]]


def names_in(win):
    return [name for name, _, _ in win.tkinter.log]


LABEL_OPTIONS = {"bg": KEY, "bd": 0, "highlightthickness": 0, "padx": 0, "pady": 0}


def test_no_other_test_sees_the_fake_or_a_piece_bound_to_it():
    before = sys.modules.get("tkinter")
    with loaded_piece() as module:
        assert sys.modules[MODULE] is module and sys.modules["tkinter"] is module.tkinter is not before
        # The window under the piece is bound to the same fake.
        assert sys.modules[WINDOW_MODULE].tkinter is module.tkinter
    assert sys.modules.get("tkinter") is before
    assert not {MODULE, WINDOW_MODULE} & set(sys.modules)
    assert not hasattr(deskcat.windows, "piece") and not hasattr(deskcat.windows, "window")


def test_the_pieces_window_hangs_on_the_very_root_it_was_given_and_no_second_tk_is_made(made):
    assert said(made, "Toplevel") == [((made.root,), {})]
    assert "Tk" not in names_in(made)
    # One window and one label, and the piece keeps both.
    assert made.piece._window is made.tkinter.toplevel
    assert made.piece._label is made.tkinter.label


def test_the_first_thing_asked_of_the_pieces_window_is_to_stay_off_the_screen(made):
    assert names_in(made)[:2] == ["Toplevel", "Toplevel.withdraw"]
    assert said(made, "Toplevel.withdraw") == [((), {})]


def test_the_pieces_window_is_borderless_on_top_and_see_through_in_the_cats_key_colour(made):
    assert said(made, "Toplevel.overrideredirect") == [((True,), {})]
    assert said(made, "Toplevel.attributes") == [(("-topmost", True), {}), (("-transparentcolor", KEY), {})]
    assert said(made, "Toplevel.configure") == [((), {"bg": KEY})]
    # One key colour for the whole cat: the window's, and not written a second time.
    assert made.KEY_COLOUR is sys.modules[WINDOW_MODULE].KEY_COLOUR == KEY
    assert KEY not in SOURCE.read_text().lower()


def test_the_pieces_window_is_as_large_as_the_cats_window(made):
    assert said(made, "Toplevel.geometry") == [((f"{SIDE}x{SIDE}",), {})] == [(("64x64",), {})]
    # The size only: no place is in it.
    assert "+" not in said(made, "Toplevel.geometry")[0][0][0]
    # The cat's own window, made next to it, is asked for the very same.
    sys.modules[WINDOW_MODULE].CatWindow()
    assert said(made, "Tk.geometry") == said(made, "Toplevel.geometry")
    # And no size or scale is handed in: a piece cannot be made any other size.
    assert list(inspect.signature(made.PieceWindow).parameters) == ["root"]


@pytest.mark.parametrize("changed, side", [({"SCALE": 3}, 96), ({"SIZE": 5}, 10), ({"SIZE": 5, "SCALE": 3}, 15)])
def test_the_pieces_window_follows_the_cats_sprite_size_and_scale(changed, side):
    with loaded_piece(**changed) as win:
        win.PieceWindow(win.tkinter.Tk())
        assert said(win, "Toplevel.geometry") == [((f"{side}x{side}",), {})]


def test_the_label_is_in_the_pieces_window_fills_it_and_has_no_border_no_highlight_no_padding_and_the_key_colour(made):
    ((parent,), options) = said(made, "Label")[0]
    assert len(said(made, "Label")) == 1 and parent is made.tkinter.toplevel is not made.root
    assert options == LABEL_OPTIONS
    assert said(made, "Label.pack") == [((), {"fill": "both", "expand": True})]


def test_all_that_is_asked_of_tk_for_a_piece_in_order_the_window_first_and_then_the_label_in_it(made):
    assert made.tkinter.log == [
        ("Toplevel", (made.root,), {}),
        ("Toplevel.withdraw", (), {}),
        ("Toplevel.overrideredirect", (True,), {}),
        ("Toplevel.attributes", ("-topmost", True), {}),
        ("Toplevel.attributes", ("-transparentcolor", KEY), {}),
        ("Toplevel.configure", (), {"bg": KEY}),
        ("Toplevel.geometry", (f"{SIDE}x{SIDE}",), {}),
        ("Label", (made.tkinter.toplevel,), LABEL_OPTIONS),
        ("Label.pack", (), {"fill": "both", "expand": True}),
    ]


def test_nothing_is_shown_nothing_is_bound_no_timer_is_set_and_no_main_loop_is_started(made):
    asked = {name.rpartition(".")[2] for name in names_in(made)}
    assert not {"deiconify", "after", "after_idle", "mainloop", "update", "update_idletasks", "lift"} & asked
    assert not {"bind", "bind_all", "bind_class", "protocol"} & asked
    # No picture yet either: none is made and none is put on the label.
    assert not {"PhotoImage", "Label.configure"} & set(names_in(made))
    # Off the screen once, as it was made, and never asked back.
    assert names_in(made).count("Toplevel.withdraw") == 1


class Untouchable:
    """A root that fails the test when anything at all is asked of it."""

    def __getattr__(self, name):
        raise AssertionError(f"the cat's own window was asked for {name}")


def test_the_root_is_asked_nothing_at_all_it_is_the_cats_window(made, win):
    # Of the fake root nothing was asked: all of it was asked of the piece's own window and label.
    assert not [name for name in names_in(made) if name == "Tk" or name.startswith("Tk.")]
    # And a root that can be asked nothing is root enough.
    root = Untouchable()
    del win.tkinter.log[:]
    win.PieceWindow(root)
    assert win.tkinter.log[0] == ("Toplevel", (root,), {})
    assert {name.partition(".")[0] for name in names_in(win)} == {"Toplevel", "Label"}


def test_show_frame_makes_a_small_picture_of_the_beds_frame_enlarges_it_and_puts_it_on_the_label(made):
    del made.tkinter.log[:]
    assert made.piece.show_frame(BED) is None
    # In order: the small picture, the enlarged one that zoom makes of it, and then the label.
    assert made.tkinter.log == [
        ("PhotoImage", (SIZE, SIZE), {}),
        ("PhotoImage", (SIDE, SIDE), {}),
        ("Label.configure", (), {}),
    ]
    # The rows were put before it was enlarged, or the enlarged one would have none:
    # the bed's own grid, top row first, each pixel in its colour and the clear ones in the key colour.
    colours = {
        char: KEY if alpha == 0 else f"#{red:02x}{green:02x}{blue:02x}"
        for char, (red, green, blue, alpha) in FURNITURE.items()
    }
    assert rows_of(shown(made)) == [[colours[char] for char in row] for row in PIECES["bed"]]
    # Written down for Tk by the cat's window, and not a second time here.
    assert made._colour_rows is sys.modules[WINDOW_MODULE]._colour_rows
    assert shown(made).data == made._colour_rows(BED, SIZE)


def test_the_label_gets_the_enlarged_picture_and_the_piece_keeps_that_very_one(made):
    assert made.piece._image is None and made.tkinter.label.image is None  # none before a frame is shown
    made.piece.show_frame(BED)
    picture = shown(made)
    assert picture is not None  # Tk shows nothing once the picture is dropped
    assert (picture.width, picture.height) == (SIDE, SIDE)
    assert made.piece._image is picture


def test_show_frame_follows_the_cats_scale():
    with loaded_piece(SCALE=3) as win:
        piece = win.PieceWindow(win.tkinter.Tk())
        piece.show_frame(BED)
        assert said(win, "PhotoImage") == [((SIZE, SIZE), {}), ((SIZE * 3, SIZE * 3), {})]
        assert shown(win).width == 96 and piece._image is shown(win)


def test_a_second_different_frame_takes_the_first_ones_place(made):
    made.piece.show_frame(BED)
    first = shown(made)
    made.piece.show_frame(to_rgba(PIECES["bed"], {**FURNITURE, "K": (1, 2, 3, 255)}))
    second = shown(made)
    assert second is not first and made.piece._image is second
    assert "#010203" in second.data and "#010203" not in first.data
    assert len(said(made, "Label.configure")) == 2


def test_show_frame_does_not_show_the_window_and_asks_the_root_nothing(made, win):
    del made.tkinter.log[:]
    made.piece.show_frame(BED)
    assert "Toplevel.deiconify" not in names_in(made)
    # Nothing at all is asked of the piece's window or of the root: a picture is made and the label is told.
    assert {name.partition(".")[0] for name in names_in(made)} == {"PhotoImage", "Label"}
    # And a root that can be asked nothing is root enough here too.
    win.PieceWindow(Untouchable()).show_frame(BED)


# Frames that are not the cat's length: one byte less, one byte more, none at all.
WRONG_LENGTHS = pytest.mark.parametrize("wrong", [BED[:-1], BED + b"\xff", b""], ids=["short", "long", "empty"])


@WRONG_LENGTHS
def test_a_frame_of_the_wrong_length_is_refused_and_the_error_says_both_numbers(made, wrong):
    assert len(BED) == SIZE * SIZE * 4 == 4096 != len(wrong)
    with pytest.raises(ValueError, match=f"^a frame is 4096 bytes of RGBA, not {len(wrong)}$"):
        made.piece.show_frame(wrong)


@WRONG_LENGTHS
def test_a_refused_frame_asks_nothing_of_tk(made, wrong):
    del made.tkinter.log[:]
    with pytest.raises(ValueError):
        made.piece.show_frame(wrong)
    # No picture is made and the label is not told: nothing at all.
    assert made.tkinter.log == [] and made.piece._image is None


@WRONG_LENGTHS
def test_after_a_good_frame_a_refused_one_leaves_the_kept_picture_the_very_one_it_was(made, wrong):
    made.piece.show_frame(BED)
    picture, asked = shown(made), len(made.tkinter.log)
    with pytest.raises(ValueError):
        made.piece.show_frame(wrong)
    assert made.piece._image is picture is shown(made) and len(made.tkinter.log) == asked


def test_a_larger_scale_changes_nothing_about_the_wanted_length():
    with loaded_piece(SCALE=3) as win:
        piece = win.PieceWindow(win.tkinter.Tk())
        piece.show_frame(BED)  # the small picture's bytes, as at any scale
        assert piece._image is shown(win) is not None
        # And not the enlarged picture's: a clear frame of that many bytes is refused.
        with pytest.raises(ValueError, match="4096 bytes of RGBA, not 36864"):
            piece.show_frame(bytes(SIZE * 3 * SIZE * 3 * 4))


# All that is asked of Tk to draw one frame: the small picture, the enlarged one, the label.
ONE_DRAWING = ["PhotoImage", "PhotoImage", "Label.configure"]

OTHER_BED = to_rgba(PIECES["bed"], {**FURNITURE, "K": (1, 2, 3, 255)})  # the bed with another outline


def test_the_same_frame_again_asks_tk_nothing_and_the_kept_picture_is_the_very_one_it_was(made):
    del made.tkinter.log[:]
    made.piece.show_frame(BED)
    picture = shown(made)
    assert made.piece.show_frame(BED) is None
    assert names_in(made) == ONE_DRAWING
    assert made.piece._image is picture is shown(made)


def test_a_second_different_frame_and_then_the_first_again_are_each_drawn(made):
    del made.tkinter.log[:]
    made.piece.show_frame(BED)
    made.piece.show_frame(OTHER_BED)
    assert "#010203" in shown(made).data
    made.piece.show_frame(BED)  # only the frame in the label now is the same one, not any shown before
    assert names_in(made) == ONE_DRAWING * 3
    assert shown(made).data == made._colour_rows(BED, SIZE)


def test_a_bytearray_shown_changed_in_place_and_shown_again_is_drawn_again(made):
    del made.tkinter.log[:]
    frame = bytearray(BED)
    made.piece.show_frame(frame)
    assert "#010203" not in shown(made).data
    frame[:4] = bytes([1, 2, 3, 255])  # the first pixel, in the caller's own bytes
    made.piece.show_frame(frame)
    assert names_in(made) == ONE_DRAWING * 2
    assert rows_of(shown(made))[0][0] == "#010203"


@WRONG_LENGTHS
def test_a_frame_of_the_wrong_length_between_two_same_frames_changes_nothing(made, wrong):
    del made.tkinter.log[:]
    made.piece.show_frame(BED)
    picture = shown(made)
    for _ in range(2):  # refused the second time as the first: it was not remembered
        with pytest.raises(ValueError):
            made.piece.show_frame(wrong)
    made.piece.show_frame(BED)  # still the frame in the label, so still nothing to do
    assert names_in(made) == ONE_DRAWING
    assert made.piece._image is picture is shown(made)


def test_an_equal_frame_in_another_object_counts_as_the_same(made):
    del made.tkinter.log[:]
    copy = bytes(bytearray(BED))
    assert copy == BED and copy is not BED
    made.piece.show_frame(BED)
    picture = shown(made)
    made.piece.show_frame(copy)
    made.piece.show_frame(bytearray(BED))
    assert names_in(made) == ONE_DRAWING
    assert made.piece._image is picture is shown(made)


# Frames of the right length that the cat's window cannot write down for Tk:
# the last pixel half clear, and the last pixel solid in the key colour.
BAD_COLOURS = pytest.mark.parametrize(
    "bad, why",
    [(BED[:-4] + bytes([10, 20, 30, 128]), "alpha 128"), (BED[:-4] + bytes([255, 0, 255, 255]), "see-through")],
    ids=["half clear", "key colour"],
)


@BAD_COLOURS
def test_a_frame_with_a_half_clear_pixel_or_a_solid_one_in_the_key_colour_is_refused(made, bad, why):
    assert len(bad) == len(BED) and bad != BED  # the length is right: it is the colour
    with pytest.raises(ValueError, match=why):
        made.piece.show_frame(bad)


@BAD_COLOURS
def test_a_frame_with_a_bad_colour_asks_nothing_of_tk(made, bad, why):
    del made.tkinter.log[:]
    with pytest.raises(ValueError, match=why):
        made.piece.show_frame(bad)
    # No picture is made and the label is not told: nothing at all.
    assert made.tkinter.log == [] and made.piece._image is None


@BAD_COLOURS
def test_after_a_good_frame_one_with_a_bad_colour_leaves_the_kept_picture_the_very_one_it_was(made, bad, why):
    made.piece.show_frame(BED)
    picture, asked = shown(made), len(made.tkinter.log)
    with pytest.raises(ValueError, match=why):
        made.piece.show_frame(bad)
    assert made.piece._image is picture is shown(made) and len(made.tkinter.log) == asked


@BAD_COLOURS
def test_a_frame_with_a_bad_colour_is_not_remembered_shown_again_it_is_refused_again(made, bad, why):
    for _ in range(2):
        with pytest.raises(ValueError, match=why):
            made.piece.show_frame(bad)
    # And after a good frame as before one.
    made.piece.show_frame(BED)
    for _ in range(2):
        with pytest.raises(ValueError, match=why):
            made.piece.show_frame(bad)


@BAD_COLOURS
def test_the_good_frame_is_still_remembered_after_one_with_a_bad_colour_and_costs_nothing(made, bad, why):
    del made.tkinter.log[:]
    made.piece.show_frame(BED)
    picture = shown(made)
    with pytest.raises(ValueError, match=why):
        made.piece.show_frame(bad)
    made.piece.show_frame(BED)  # still the frame in the label, so still nothing to do
    assert names_in(made) == ONE_DRAWING
    assert made.piece._image is picture is shown(made)


def test_move_to_puts_the_window_at_x_with_its_foot_on_the_bottom_of_the_work_area(made, user32):
    assert WORK == (62, 30, 1920, 1040)  # a bar at the left and one at the top too: neither counts
    assert made.piece.move_to(300) is None
    assert places_of(made) == [f"+300+{1040 - SIDE}"] == ["+300+976"]
    assert user32.asked == [(0x0030, 0, 0)]
    # No height can be handed in: a piece stands on the ground only.
    assert list(inspect.signature(made.piece.move_to).parameters) == ["x"]


def test_move_to_rounds_x(made, user32):
    for x in (310.4, 310.6, -0.4):
        made.piece.move_to(x)
    assert places_of(made) == ["+310+976", "+311+976", "+0+976"]


def test_a_work_area_that_changed_between_two_calls_is_followed(made, user32):
    made.piece.move_to(300)
    user32.area = (0, 0, 1920, 1000)  # the taskbar grew and the other bars went
    made.piece.move_to(300)
    assert places_of(made) == [f"+300+{1040 - SIDE}", f"+300+{1000 - SIDE}"]
    assert user32.asked == [(0x0030, 0, 0)] * 2  # asked on every call


def test_a_larger_scale_lifts_the_window_by_its_larger_side(user32):
    with loaded_piece(SCALE=3) as win:
        win.PieceWindow(win.tkinter.Tk()).move_to(300)
        assert places_of(win) == [f"+300+{1040 - SIZE * 3}"] == ["+300+944"]


def test_a_windows_that_gives_no_work_area_is_an_error_and_the_window_is_not_moved(made, user32):
    user32.answer = 0
    del made.tkinter.log[:]
    with pytest.raises(OSError):
        made.piece.move_to(300)
    assert made.tkinter.log == []  # no geometry, and nothing else either
    # Once Windows answers again the window is put as ever.
    user32.answer = 1
    made.piece.move_to(300)
    assert names_in(made) == ["Toplevel.geometry"]


def test_move_to_does_not_show_the_window_and_asks_the_root_nothing(made, win, user32):
    del made.tkinter.log[:]
    made.piece.move_to(300)
    # The place is asked of the piece's own window, and that is all that is asked of Tk.
    assert made.tkinter.log == [("Toplevel.geometry", ("+300+976",), {})]
    # And a root that can be asked nothing is root enough here too.
    win.PieceWindow(Untouchable()).move_to(300)


SHOWN = ("Toplevel.deiconify", (), {})  # what the log holds for a piece's window asked on screen


def test_show_asks_the_pieces_own_window_to_come_on_screen_and_nothing_else_of_tk(made):
    del made.tkinter.log[:]
    made.piece.show()
    assert made.tkinter.log == [SHOWN]


def test_show_asks_the_root_nothing_it_is_the_cats_window(made, win):
    def asked(*ignored, **options):
        raise AssertionError("the cat's own window was asked, which may be away behind a full-screen app")

    made.root.deiconify = made.root.withdraw = asked
    made.piece.show()
    assert not [name for name in names_in(made) if name == "Tk" or name.startswith("Tk.")]
    # And a root that can be asked nothing is root enough here too.
    win.PieceWindow(Untouchable()).show()


def test_nothing_is_remembered_a_second_show_asks_tk_again_and_raises_nothing(made):
    del made.tkinter.log[:]
    made.piece.show()
    made.piece.show()
    assert made.tkinter.log == [SHOWN, SHOWN]


def test_the_picture_and_the_place_are_as_they_were_set_show_asks_for_neither_again(made, user32):
    made.piece.show_frame(BED)
    made.piece.move_to(300)
    picture, asked = shown(made), len(made.tkinter.log)
    made.piece.show()
    assert made.tkinter.log[asked:] == [SHOWN]
    # The one picture, kept, and the one place; Windows was not asked for the ground again.
    assert made.piece._image is picture is shown(made)
    assert places_of(made) == ["+300+976"] and len(user32.asked) == 1
    # And the frame in the label is still known: shown again, it costs nothing.
    made.piece.show_frame(BED)
    assert made.tkinter.log[asked:] == [SHOWN]


def test_show_gives_nothing_back(made):
    assert made.piece.show() is None


# The fake accepts any name, so a misspelt one would pass every test above.
# See the same check in tests/test_windows_window.py for how the real tkinter
# is asked.
def test_every_tkinter_class_and_method_the_piece_uses_exists_in_the_real_tkinter():
    classes, methods, plain = used_in_source(SOURCE.read_text())
    assert classes == ["Label", "PhotoImage", "Toplevel"] and plain == set()  # and no Tk: the root is handed in
    assert methods == [
        "attributes",
        "configure",
        "deiconify",
        "geometry",
        "overrideredirect",
        "pack",
        "put",
        "withdraw",
        "zoom",
    ]
    assert missing_from_real_tkinter(classes, methods) == ""
    wrong = missing_from_real_tkinter([*classes, "Lable"], [*methods, "overrideredirekt"])
    assert wrong == "Lable,overrideredirekt"
