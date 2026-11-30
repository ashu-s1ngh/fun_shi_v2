import contextlib
import importlib
import re
import sys

import pytest

import deskcat.windows

from .conftest import PROJECT_ROOT
from .test_windows_window import KEY, loaded_window, missing_from_real_tkinter, said, used_in_source

SOURCE = PROJECT_ROOT / "deskcat" / "windows" / "dot.py"
MODULE = "deskcat.windows.dot"

SIDE = 14
RED = "#ff1a1a"


def add_dot_fakes(fake):
    """Adds the two things of Tk that only the dot uses to the window's fake
    tkinter, and gives it back: a Toplevel and a Canvas, which like the rest
    only write down what was asked of them. The last one made of each is
    `fake.toplevel` and `fake.canvas`."""
    (widget,) = fake.Tk.__bases__

    class Toplevel(widget):
        pass

    class Canvas(widget):
        pass

    fake.Toplevel, fake.Canvas = Toplevel, Canvas
    return fake


@contextlib.contextmanager
def loaded_dot():
    """deskcat.windows.dot, and the window under it that it takes the key
    colour from, bound to a fake tkinter; all of it is gone afterwards."""
    before = sys.modules.pop(MODULE, None)
    with loaded_window() as window:
        add_dot_fakes(window.tkinter)
        try:
            yield importlib.import_module(MODULE)
        finally:
            vars(deskcat.windows).pop("dot", None)
            sys.modules.pop(MODULE, None)
            if before is not None:
                sys.modules[MODULE] = before


@pytest.fixture
def win():
    with loaded_dot() as module:
        yield module


@pytest.fixture
def made(win):
    """A dot on a root, and only what was asked of Tk for the dot: the root's
    own making is taken out of the list. made.root is that root."""
    win.root = win.tkinter.Tk()
    del win.tkinter.log[:]
    win.dot = win.Dot(win.root)
    return win


def names_in(win):
    return [name for name, _, _ in win.tkinter.log]


def test_no_other_test_sees_the_fake_or_a_dot_bound_to_it():
    before = sys.modules.get("tkinter")
    with loaded_dot() as module:
        assert sys.modules[MODULE] is module and sys.modules["tkinter"] is module.tkinter is not before
        # The window under the dot is bound to the same fake.
        assert sys.modules["deskcat.windows.window"].tkinter is module.tkinter
    assert sys.modules.get("tkinter") is before
    assert not {MODULE, "deskcat.windows.window"} & set(sys.modules)
    assert not hasattr(deskcat.windows, "dot") and not hasattr(deskcat.windows, "window")


def test_the_dots_window_hangs_on_the_very_root_it_was_given_and_no_second_tk_is_made(made):
    assert said(made, "Toplevel") == [((made.root,), {})]
    assert "Tk" not in names_in(made)
    # And the root itself is asked nothing: all of it is asked of the dot's own window.
    assert not [name for name in names_in(made) if name.startswith("Tk.")]


def test_the_first_thing_asked_of_the_dots_window_is_to_stay_off_the_screen(made):
    assert names_in(made)[:2] == ["Toplevel", "Toplevel.withdraw"]
    assert said(made, "Toplevel.withdraw") == [((), {})]


def test_the_dots_window_is_borderless_on_top_and_see_through_in_the_cats_key_colour(made):
    assert said(made, "Toplevel.overrideredirect") == [((True,), {})]
    assert said(made, "Toplevel.attributes") == [(("-topmost", True), {}), (("-transparentcolor", KEY), {})]
    assert said(made, "Toplevel.configure") == [((), {"bg": KEY})]
    # One key colour for the whole cat: the window's, and not written a second time.
    assert made.KEY_COLOUR is sys.modules["deskcat.windows.window"].KEY_COLOUR == KEY
    assert KEY not in SOURCE.read_text().lower()


def test_the_dots_window_is_as_large_as_the_dot(made):
    assert said(made, "Toplevel.geometry") == [((f"{SIDE}x{SIDE}",), {})]
    assert made.DOT_SIDE == SIDE and type(made.DOT_SIDE) is int and made.DOT_SIDE > 0


def test_the_canvas_is_in_the_dots_window_fills_it_and_has_no_border_no_highlight_and_the_key_colour(made):
    ((parent,), options) = said(made, "Canvas")[0]
    assert len(said(made, "Canvas")) == 1 and parent is made.tkinter.toplevel
    assert options == {"width": SIDE, "height": SIDE, "bg": KEY, "bd": 0, "highlightthickness": 0}
    assert said(made, "Canvas.pack") == [((), {"fill": "both", "expand": True})]


def test_one_circle_from_the_first_pixel_to_the_last_filled_and_outlined_in_the_dots_colour(made):
    # The outline is drawn on the corners' own pixels, 0 and 13: fourteen across, and nothing outside the canvas.
    assert said(made, "Canvas.create_oval") == [((0, 0, SIDE - 1, SIDE - 1), {"fill": RED, "outline": RED})]
    # Nothing else is drawn, on this canvas or on another.
    assert [name for name in names_in(made) if "create" in name] == ["Canvas.create_oval"]


def test_the_dots_colour_is_written_as_the_key_colour_is_and_is_not_the_key_colour(made):
    assert made.DOT_COLOUR == RED != KEY
    assert re.fullmatch(r"#[0-9a-f]{6}", made.DOT_COLOUR) and re.fullmatch(r"#[0-9a-f]{6}", made.KEY_COLOUR)


def test_nothing_is_shown_no_timer_is_set_and_no_main_loop_is_started(made):
    asked = {name.rpartition(".")[2] for name in names_in(made)}
    assert not {"deiconify", "after", "after_idle", "mainloop", "update", "update_idletasks", "lift"} & asked
    # All that was asked, so nothing else was: of the window, then of the canvas in it.
    assert names_in(made) == [
        "Toplevel",
        "Toplevel.withdraw",
        "Toplevel.overrideredirect",
        "Toplevel.attributes",
        "Toplevel.attributes",
        "Toplevel.configure",
        "Toplevel.geometry",
        "Canvas",
        "Canvas.pack",
        "Canvas.create_oval",
    ]


SHOWN, HIDDEN = ("Toplevel.deiconify", (), {}), ("Toplevel.withdraw", (), {})


def test_show_asks_the_dots_own_window_to_come_on_screen_and_nothing_else_of_anything(made):
    before = len(made.tkinter.log)
    made.dot.show()
    assert made.tkinter.log[before:] == [SHOWN]


def test_hide_asks_the_dots_own_window_to_go_off_the_screen_and_nothing_else_of_anything(made):
    made.dot.show()
    before = len(made.tkinter.log)
    made.dot.hide()
    assert made.tkinter.log[before:] == [HIDDEN]


def test_the_root_is_never_asked_to_show_or_hide_it_is_the_cats_window(made):
    def asked(*ignored, **options):
        raise AssertionError("the cat's own window was asked, which may be away behind a full-screen app")

    made.root.deiconify = made.root.withdraw = asked
    made.dot.show()
    made.dot.hide()
    made.dot.hide()
    made.dot.show()
    assert not [name for name in names_in(made) if name == "Tk" or name.startswith("Tk.")]


def test_show_hide_show_are_three_calls_in_that_order(made):
    before = len(made.tkinter.log)
    made.dot.show()
    made.dot.hide()
    made.dot.show()
    assert made.tkinter.log[before:] == [SHOWN, HIDDEN, SHOWN]


def test_nothing_is_remembered_shown_twice_or_hidden_twice_asks_tk_twice(made):
    before = len(made.tkinter.log)
    made.dot.hide()  # never shown
    made.dot.hide()
    made.dot.show()
    made.dot.show()
    assert made.tkinter.log[before:] == [HIDDEN, HIDDEN, SHOWN, SHOWN]


def test_the_size_the_place_and_the_disc_are_kept_and_no_timer_is_set_through_showing_and_hiding(made):
    as_made = list(made.tkinter.log)
    for turn in (made.dot.show, made.dot.hide, made.dot.hide, made.dot.show, made.dot.show):
        turn()
    since = [name for name, _, _ in made.tkinter.log[len(as_made) :]]
    assert set(since) == {"Toplevel.deiconify", "Toplevel.withdraw"} and len(since) == 5
    # The one size and no place, the one canvas and the one circle on it: all as the dot was made.
    assert said(made, "Toplevel.geometry") == [((f"{SIDE}x{SIDE}",), {})]
    assert [call for call in made.tkinter.log if call[0].startswith("Canvas")] == as_made[-3:]


def placed(left, top):
    """What the log holds for a dot whose window was put with its top-left corner there."""
    return ("Toplevel.geometry", (f"+{left}+{top}",), {})


@pytest.mark.parametrize(
    "place, corner",
    [
        ((300, 500), (286, 486)),
        ((14, 14), (0, 0)),
        ((1919, 1079), (1905, 1065)),
        ((500, 300), (486, 286)),  # across is across and down is down
        ((-200, 1300), (-214, 1286)),  # on a second screen, left of this one and lower
    ],
)
def test_a_place_is_one_geometry_call_on_the_dots_own_window_and_nothing_else_of_anything(made, place, corner):
    before = len(made.tkinter.log)
    made.dot.move_to(*place)
    assert made.tkinter.log[before:] == [placed(*corner)]


@pytest.mark.parametrize("x, y", [(300, 500), (0, 0), (7, 1079)])
def test_the_windows_last_pixel_is_the_one_up_left_of_the_place_whose_own_pixel_is_outside_it(made, x, y):
    made.dot.move_to(x, y)
    left, top = map(int, re.findall(r"-?\d+", said(made, "Toplevel.geometry")[-1][0][0]))
    assert (left + SIDE - 1, top + SIDE - 1) == (x - 1, y - 1)
    # Where the tip of the pointer is, neither across nor down is in the window: a click there is not the dot's.
    assert x not in range(left, left + SIDE) and y not in range(top, top + SIDE)


def test_a_place_with_a_fraction_is_rounded_as_the_cats_is(made):
    before = len(made.tkinter.log)
    made.dot.move_to(300.4, 500.6)
    made.dot.move_to(310.5, 311.5)  # as Python rounds a half: to the even number
    assert made.tkinter.log[before:] == [placed(286, 487), placed(296, 298)]


def test_the_top_left_corner_of_the_screen_is_a_place_below_zero_with_its_minus_after_the_plus(made):
    made.dot.move_to(0, 0)
    assert said(made, "Toplevel.geometry")[-1] == (("+-14+-14",), {})


@pytest.mark.parametrize("x, y", [(300, 500), (0, 0), (-200.5, 1300.2)])
def test_a_place_holds_no_size(made, x, y):
    made.dot.move_to(x, y)
    assert re.fullmatch(r"\+-?\d+\+-?\d+", said(made, "Toplevel.geometry")[-1][0][0])
    # The one size is the one the dot was made with.
    assert [args for args, _ in said(made, "Toplevel.geometry") if "x" in args[0]] == [(f"{SIDE}x{SIDE}",)]


def test_a_dot_is_not_shown_by_being_placed_and_showing_and_hiding_ask_for_no_place(made):
    before = len(made.tkinter.log)
    made.dot.move_to(300, 500)  # while hidden, as it was made
    made.dot.show()
    assert made.tkinter.log[before:] == [placed(286, 486), SHOWN]  # the place, then the showing, and nothing more
    made.dot.hide()
    made.dot.move_to(310, 505)
    made.dot.show()
    assert made.tkinter.log[before + 2 :] == [HIDDEN, placed(296, 491), SHOWN]


def test_the_root_is_never_asked_for_a_place_it_is_the_cats_window(made):
    def asked(*ignored, **options):
        raise AssertionError("the cat's own window was asked to move")

    made.root.geometry = asked
    made.dot.move_to(300, 500)
    made.dot.move_to(0, 0)
    assert not [name for name in names_in(made) if name == "Tk" or name.startswith("Tk.")]


def test_the_place_follows_the_dots_side_which_is_taken_off_after_the_rounding(made, monkeypatch):
    monkeypatch.setattr(made, "DOT_SIDE", 9)
    before = len(made.tkinter.log)
    made.dot.move_to(300, 500)
    # An odd side shows the order: 100 and 200 less 9. Taken off first, the halves would round to 92 and 192.
    made.dot.move_to(100.5, 200.5)
    assert made.tkinter.log[before:] == [placed(291, 491), placed(91, 191)]


# The fake accepts any name, so a misspelt one would pass every test above.
# See the same check in tests/test_windows_window.py for how the real tkinter
# is asked.
def test_every_tkinter_class_and_method_the_dot_uses_exists_in_the_real_tkinter():
    classes, methods, plain = used_in_source(SOURCE.read_text())
    assert classes == ["Canvas", "Toplevel"] and plain == set()  # and no Tk: the root is handed in
    assert methods == [
        "attributes",
        "configure",
        "create_oval",
        "deiconify",
        "geometry",
        "overrideredirect",
        "pack",
        "withdraw",
    ]
    assert missing_from_real_tkinter(classes, methods) == ""
    wrong = missing_from_real_tkinter([*classes, "Canvass"], [*methods, "create_ovel"])
    assert wrong == "Canvass,create_ovel"
