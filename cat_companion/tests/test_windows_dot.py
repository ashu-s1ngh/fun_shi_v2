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
        pointer = (0, 0)  # where the mouse pointer is as Tk counts, or the error Tk raises when asked

        def winfo_pointerxy(self):
            fake.log.append(("Toplevel.winfo_pointerxy", (), {}))
            if isinstance(self.pointer, Exception):
                raise self.pointer
            return self.pointer

        # The error Tk raises when asked for a place, for a timer or to take one back:
        # {"geometry": error}, {"after": error}, {"after_cancel": error}.
        fails = {}

        def _asked(self, method, args, options):
            fake.log.append((f"Toplevel.{method}", args, options))
            if method in self.fails:
                raise self.fails[method]

        def geometry(self, *args, **options):
            self._asked("geometry", args, options)

        def after(self, *args, **options):
            self._asked("after", args, options)
            # Tk's name for the timer: a new one each time.
            return f"after#{sum(name == 'Toplevel.after' for name, _, _ in fake.log)}"

        def after_cancel(self, *args, **options):
            self._asked("after_cancel", args, options)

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


ASKED = ("Toplevel.winfo_pointerxy", (), {})


def pointer_at(made, place):
    """The dot's own window answers this when asked where the pointer is, as Tk
    counts; given an error, it raises it. The root would say another place."""
    made.tkinter.toplevel.pointer = place
    made.root.pointer = (999, 999)


@pytest.mark.parametrize(
    "place, corner",
    [
        ((300, 500), (286, 486)),
        ((500, 300), (486, 286)),  # across is across and down is down
        ((14, 14), (0, 0)),
        ((0, 0), (-14, -14)),
        ((1919, 1079), (1905, 1065)),
        ((-200, 1300), (-214, 1286)),  # on a second screen, left of this one and lower
    ],
)
def test_following_asks_the_dots_own_window_once_where_the_pointer_is_and_then_places_it_there(made, place, corner):
    pointer_at(made, place)
    before = len(made.tkinter.log)
    made.dot.follow()
    # The asking, then the one place, and nothing else of anything.
    assert made.tkinter.log[before:] == [ASKED, placed(*corner)]


def test_following_hands_the_two_numbers_to_move_to_as_they_are(made):
    handed = []
    made.dot.move_to = lambda *place, **named: handed.append((place, named))
    pointer_at(made, (300, 500))
    before = len(made.tkinter.log)
    made.dot.follow()
    assert handed == [((300, 500), {})]
    assert made.tkinter.log[before:] == [ASKED]  # the placing is all move_to's


def test_a_pointer_that_is_not_on_this_screen_is_asked_for_once_and_the_dot_is_not_moved(made):
    made.dot.move_to(300, 500)
    pointer_at(made, (-1, -1))
    before = len(made.tkinter.log)
    made.dot.follow()
    assert made.tkinter.log[before:] == [ASKED]
    assert said(made, "Toplevel.geometry")[-1] == (("+286+486",), {})  # where it was


@pytest.mark.parametrize("place, corner", [((-1, 5), (-15, -9)), ((5, -1), (-9, -15))])
def test_only_one_number_at_minus_one_is_a_real_place_and_the_dot_goes_there(made, place, corner):
    pointer_at(made, place)
    before = len(made.tkinter.log)
    made.dot.follow()
    assert made.tkinter.log[before:] == [ASKED, placed(*corner)]


def test_a_window_that_is_gone_moves_nothing_and_raises_nothing(made):
    pointer_at(made, made.tkinter.TclError("application has been destroyed"))
    before = len(made.tkinter.log)
    made.dot.follow()  # inside a timer: an error here would be the timer's
    assert made.tkinter.log[before:] == [ASKED]


@pytest.mark.parametrize("error", [RuntimeError, ValueError, OSError])
def test_any_other_error_is_not_caught(made, error):
    pointer_at(made, error("not Tk's"))
    before = len(made.tkinter.log)
    with pytest.raises(error, match="not Tk's"):
        made.dot.follow()
    assert made.tkinter.log[before:] == [ASKED]


@pytest.mark.parametrize("place", [(300, 500), (-1, 5), (-1, -1), "gone"])
def test_following_gives_nothing_back(made, place):
    pointer_at(made, made.tkinter.TclError() if place == "gone" else place)
    assert made.dot.follow() is None


def test_following_twice_asks_twice_and_places_twice_nothing_is_remembered(made):
    pointer_at(made, (300, 500))
    before = len(made.tkinter.log)
    made.dot.follow()
    made.dot.follow()  # a pointer that has not moved
    pointer_at(made, (310, 505))
    made.dot.follow()
    assert made.tkinter.log[before:] == [ASKED, placed(286, 486), ASKED, placed(286, 486), ASKED, placed(296, 491)]


def test_a_dot_is_not_shown_or_hidden_by_following_and_no_timer_is_set(made):
    as_made = len(made.tkinter.log)
    for place in [(300, 500), (-1, -1), made.tkinter.TclError(), (5, -1)]:
        pointer_at(made, place)
        made.dot.follow()
    since = {name.rpartition(".")[2] for name, _, _ in made.tkinter.log[as_made:]}
    assert since == {"winfo_pointerxy", "geometry"}
    # Said by name too: what the next steps will add is not here yet.
    assert not {"deiconify", "withdraw", "after", "after_idle", "after_cancel", "update", "lift"} & since


def test_the_root_is_never_asked_where_the_pointer_is_or_anything_else_while_following(made):
    def asked(*ignored, **options):
        raise AssertionError("the cat's own window was asked")

    made.root.winfo_pointerxy = made.root.geometry = made.root.after = asked
    for place in [(300, 500), (-1, -1), made.tkinter.TclError(), (5, -1)]:
        pointer_at(made, place)
        made.dot.follow()
    assert not [name for name in names_in(made) if name == "Tk" or name.startswith("Tk.")]
    # The place is the one the dot's own window said, not the root's (999, 999).
    assert said(made, "Toplevel.geometry")[-1] == (("+-9+-15",), {})


TIMER = ("Toplevel.after", (33, "the step"), {})


def since(made, before):
    """What was asked of Tk from there on. Where a timer was set with a time
    and one thing to call, "the step" stands for that thing."""
    return [
        (name, (args[0], "the step"), options) if name == "Toplevel.after" and len(args) == 2 and callable(args[1]) else (name, args, options)
        for name, args, options in made.tkinter.log[before:]
    ]


def step_of(made):
    """What the last timer set on the dot's window is to call. Tk would call it
    once, when the time is up; here the test does."""
    return said(made, "Toplevel.after")[-1][0][1]


def breaks(made, method=None, error=None):
    """From now on the dot's window raises this error when asked that. With no
    method named, it does all it is asked again and the pointer is at (300, 500)."""
    pointer_at(made, error if method == "winfo_pointerxy" else (300, 500))
    made.tkinter.toplevel.fails = {method: error} if method in ("geometry", "after", "after_cancel") else {}


def started(made, later):
    """The next step of a dot, to be called: its very first, start() itself, or
    one that a timer brings later, with the pointer at (300, 500) till then."""
    pointer_at(made, (300, 500))
    if not later:
        return made.dot.start
    made.dot.start()
    step_of(made)()
    return step_of(made)


def test_the_dot_follows_about_thirty_times_a_second(made):
    assert made.FOLLOW_MS == 33 and type(made.FOLLOW_MS) is int


def test_starting_moves_the_dot_at_once_and_then_sets_one_timer_on_the_dots_own_window(made):
    pointer_at(made, (300, 500))
    before = len(made.tkinter.log)
    assert made.dot.start() is None
    # In that order: first the dot is where the pointer is, then the next step is asked for.
    assert since(made, before) == [ASKED, placed(286, 486), TIMER]


def test_what_the_timer_is_to_call_moves_the_dot_and_sets_the_next_timer(made):
    pointer_at(made, (300, 500))
    made.dot.start()
    pointer_at(made, (310, 505))
    before = len(made.tkinter.log)
    assert step_of(made)() is None
    assert since(made, before) == [ASKED, placed(296, 491), TIMER]


def test_several_steps_in_a_row_each_move_the_dot_and_set_one_timer(made):
    made.dot.start()
    before = len(made.tkinter.log)
    for x in (100, 110, 120, 130):
        pointer_at(made, (x, 50))
        step_of(made)()
    assert since(made, before) == [call for x in (100, 110, 120, 130) for call in (ASKED, placed(x - SIDE, 36), TIMER)]


def test_the_time_to_the_next_step_is_the_modules_own(made, monkeypatch):
    monkeypatch.setattr(made, "FOLLOW_MS", 50)
    made.dot.start()
    step_of(made)()
    assert [args[0] for args, _ in said(made, "Toplevel.after")] == [50, 50]


def test_starting_while_a_step_is_waiting_asks_nothing_of_tk_there_is_one_timer_only(made):
    made.dot.start()
    before = len(made.tkinter.log)
    made.dot.start()
    made.dot.start()
    assert made.tkinter.log[before:] == []
    step_of(made)()  # the timer brings its step, and the next one is waiting
    before = len(made.tkinter.log)
    made.dot.start()
    assert made.tkinter.log[before:] == []


def test_tks_name_for_the_step_that_is_waiting_is_kept_and_a_new_dot_keeps_none(made):
    assert made.dot._waiting is None
    made.dot.start()
    assert made.dot._waiting == "after#1"
    step_of(made)()
    assert made.dot._waiting == "after#2"


@pytest.mark.parametrize("place", [(-1, -1), "gone"])
@pytest.mark.parametrize("later", [False, True])
def test_a_pointer_that_is_away_or_that_tk_cannot_say_leaves_the_dot_and_the_timer_goes_on(made, place, later):
    step = started(made, later)
    pointer_at(made, made.tkinter.TclError() if place == "gone" else place)
    before = len(made.tkinter.log)
    step()
    assert since(made, before) == [ASKED, TIMER]  # follow()'s own rule: the dot stays, and that is no fault
    before = len(made.tkinter.log)
    step_of(made)()
    assert since(made, before) == [ASKED, TIMER]


BEGUN = [ASKED, placed(286, 486), TIMER]


@pytest.mark.parametrize("method, asked", [("geometry", BEGUN[:2]), ("after", BEGUN)])
@pytest.mark.parametrize("later", [False, True])
def test_a_window_that_is_gone_ends_the_timer_raises_nothing_and_starting_begins_anew(made, method, asked, later):
    step = started(made, later)
    breaks(made, method, made.tkinter.TclError("application has been destroyed"))
    before = len(made.tkinter.log)
    assert step() is None  # inside a timer: an error here would be the timer's
    # Up to the call that failed and nothing after it: no next step.
    assert since(made, before) == asked
    breaks(made)
    before = len(made.tkinter.log)
    made.dot.start()
    made.dot.start()  # and one timer only, again
    assert since(made, before) == BEGUN


@pytest.mark.parametrize("method, asked", [("winfo_pointerxy", BEGUN[:1]), ("geometry", BEGUN[:2]), ("after", BEGUN)])
@pytest.mark.parametrize("later", [False, True])
def test_any_other_error_is_raised_ends_the_timer_and_starting_begins_anew(made, method, asked, later):
    step = started(made, later)
    breaks(made, method, RuntimeError("not Tk's"))
    before = len(made.tkinter.log)
    with pytest.raises(RuntimeError, match="not Tk's"):
        step()
    assert since(made, before) == asked  # told once: no next step that would tell it again
    breaks(made)
    before = len(made.tkinter.log)
    made.dot.start()
    made.dot.start()
    assert since(made, before) == BEGUN


def test_while_tk_gives_no_timer_every_start_tries_again(made):
    breaks(made, "after", made.tkinter.TclError())
    before = len(made.tkinter.log)
    made.dot.start()
    made.dot.start()
    assert since(made, before) == BEGUN + BEGUN and made.dot._waiting is None


def test_a_dot_is_not_shown_or_hidden_by_starting_or_by_its_steps_and_no_timer_is_taken_back(made):
    as_made = len(made.tkinter.log)
    made.dot.start()
    for place in [(300, 500), (-1, -1), made.tkinter.TclError(), (5, -1)]:
        pointer_at(made, place)
        step_of(made)()
    asked = {name.rpartition(".")[2] for name, _, _ in made.tkinter.log[as_made:]}
    assert asked == {"winfo_pointerxy", "geometry", "after"}
    # Said by name too: what the next steps will add is not here yet.
    assert not {"deiconify", "withdraw", "after_cancel", "after_idle", "update", "lift"} & asked


def test_the_root_is_never_asked_for_a_timer_or_anything_else_it_is_the_cats_window(made):
    def asked(*ignored, **options):
        raise AssertionError("the cat's own window was asked")

    made.root.after = made.root.winfo_pointerxy = made.root.geometry = asked
    made.dot.start()
    for place in [(300, 500), (-1, -1), made.tkinter.TclError(), (5, -1)]:
        pointer_at(made, place)
        step_of(made)()
    made.dot.start()
    assert not [name for name in names_in(made) if name == "Tk" or name.startswith("Tk.")]
    assert len(said(made, "Toplevel.after")) == 5  # each of them on the dot's own window


def test_showing_hiding_placing_and_following_once_set_no_timer_and_none_is_taken_to_be_waiting(made):
    for turn in (made.dot.show, made.dot.hide, lambda: made.dot.move_to(10, 20), made.dot.follow):
        turn()
    assert "Toplevel.after" not in names_in(made)
    pointer_at(made, (300, 500))
    before = len(made.tkinter.log)
    made.dot.start()
    assert since(made, before) == BEGUN


def taken_back(name):
    """What the log holds for a timer taken back by the name Tk gave for it.
    The fake's names are after#1, after#2 and so on: a new one for each timer."""
    return ("Toplevel.after_cancel", (name,), {})


def test_stopping_takes_back_the_step_that_waits_by_the_very_name_tk_gave_and_asks_nothing_else(made):
    made.dot.start()
    before = len(made.tkinter.log)
    assert made.dot.stop() is None
    assert made.tkinter.log[before:] == [taken_back("after#1")]


def test_after_several_steps_the_name_taken_back_is_the_last_ones(made):
    made.dot.start()
    for _ in range(3):
        step_of(made)()
    before = len(made.tkinter.log)
    made.dot.stop()
    assert made.tkinter.log[before:] == [taken_back("after#4")]


def test_a_dot_that_was_never_started_or_is_stopped_already_asks_nothing_when_stopped(made):
    before = len(made.tkinter.log)
    assert made.dot.stop() is None  # nothing is given back, here as when a step was taken back
    made.dot.stop()
    assert made.tkinter.log[before:] == []
    made.dot.start()
    made.dot.stop()
    before = len(made.tkinter.log)
    assert made.dot.stop() is None
    made.dot.stop()
    assert made.tkinter.log[before:] == []


@pytest.mark.parametrize("method, error", [("geometry", "gone"), ("after", "gone"), ("winfo_pointerxy", RuntimeError("not Tk's"))])
@pytest.mark.parametrize("later", [False, True])
def test_a_timer_that_ended_by_itself_leaves_nothing_to_take_back(made, method, error, later):
    step = started(made, later)
    breaks(made, method, made.tkinter.TclError("application has been destroyed") if error == "gone" else error)
    with contextlib.suppress(RuntimeError):
        step()
    breaks(made)
    before = len(made.tkinter.log)
    made.dot.stop()
    assert made.tkinter.log[before:] == []


def test_starting_after_stopping_begins_anew_with_one_step_at_once_and_one_timer(made):
    made.dot.start()
    step_of(made)()
    made.dot.stop()
    pointer_at(made, (300, 500))
    before = len(made.tkinter.log)
    made.dot.start()
    made.dot.start()
    assert since(made, before) == BEGUN
    # And that timer, the third one set, is the one the next stop takes back.
    made.dot.stop()
    assert made.tkinter.log[-1] == taken_back("after#3")


def test_a_window_that_is_gone_when_stopping_raises_nothing_and_nothing_waits_afterwards(made):
    made.dot.start()
    breaks(made, "after_cancel", made.tkinter.TclError("application has been destroyed"))
    before = len(made.tkinter.log)
    assert made.dot.stop() is None
    made.dot.stop()  # nothing waits: Tk is not asked a second time
    assert made.tkinter.log[before:] == [taken_back("after#1")]
    breaks(made)
    before = len(made.tkinter.log)
    made.dot.start()
    assert since(made, before) == BEGUN


@pytest.mark.parametrize("error", [RuntimeError, ValueError, OSError])
def test_any_other_error_of_the_stopping_is_raised_and_nothing_waits_afterwards(made, error):
    made.dot.start()
    breaks(made, "after_cancel", error("not Tk's"))
    before = len(made.tkinter.log)
    with pytest.raises(error, match="not Tk's"):
        made.dot.stop()
    made.dot.stop()
    assert made.tkinter.log[before:] == [taken_back("after#1")]
    breaks(made)
    before = len(made.tkinter.log)
    made.dot.start()
    assert since(made, before) == BEGUN


def test_a_dot_is_not_hidden_and_not_moved_by_stopping_and_the_root_is_never_asked(made):
    def asked(*ignored, **options):
        raise AssertionError("the cat's own window was asked")

    made.root.after_cancel = made.root.withdraw = made.root.geometry = made.root.winfo_pointerxy = asked
    made.dot.show()
    pointer_at(made, (300, 500))
    made.dot.start()
    as_started = len(made.tkinter.log)
    made.dot.stop()
    pointer_at(made, (700, 700))  # the pointer goes on, the dot does not
    made.dot.stop()
    assert {name.rpartition(".")[2] for name, _, _ in made.tkinter.log[as_started:]} == {"after_cancel"}
    assert not [name for name in names_in(made) if name == "Tk" or name.startswith("Tk.")]
    # Still shown, and where its last step put it.
    assert "Toplevel.withdraw" not in names_in(made)[as_started:]
    assert said(made, "Toplevel.geometry")[-1] == (("+286+486",), {})


# The fake accepts any name, so a misspelt one would pass every test above.
# See the same check in tests/test_windows_window.py for how the real tkinter
# is asked.
def test_every_tkinter_class_and_method_the_dot_uses_exists_in_the_real_tkinter():
    # A call on the dot itself is the dot's own method and not one of Tk's.
    classes, methods, plain = used_in_source(SOURCE.read_text(), {"self"})
    assert classes == ["Canvas", "Toplevel"] and plain == {"self"}  # and no Tk: the root is handed in
    assert methods == [
        "after",
        "after_cancel",
        "attributes",
        "configure",
        "create_oval",
        "deiconify",
        "geometry",
        "overrideredirect",
        "pack",
        "winfo_pointerxy",
        "withdraw",
    ]
    assert missing_from_real_tkinter(classes, methods) == ""
    wrong = missing_from_real_tkinter([*classes, "Canvass"], [*methods, "create_ovel"])
    assert wrong == "Canvass,create_ovel"
