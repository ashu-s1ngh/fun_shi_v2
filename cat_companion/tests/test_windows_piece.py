import contextlib
import importlib
import inspect
import sys

import pytest

import deskcat.windows
from deskcat.sprites import SIZE

from .conftest import PROJECT_ROOT
from .test_windows_dot import add_dot_fakes
from .test_windows_window import KEY, loaded_window, missing_from_real_tkinter, said, used_in_source

SOURCE = PROJECT_ROOT / "deskcat" / "windows" / "piece.py"
MODULE = "deskcat.windows.piece"
WINDOW_MODULE = "deskcat.windows.window"

SIDE = SIZE * 2  # the side of the cat's window, as tests/test_windows_window.py has it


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


# The fake accepts any name, so a misspelt one would pass every test above.
# See the same check in tests/test_windows_window.py for how the real tkinter
# is asked.
def test_every_tkinter_class_and_method_the_piece_uses_exists_in_the_real_tkinter():
    classes, methods, plain = used_in_source(SOURCE.read_text())
    assert classes == ["Label", "Toplevel"] and plain == set()  # and no Tk: the root is handed in
    assert methods == ["attributes", "configure", "geometry", "overrideredirect", "pack", "withdraw"]
    assert missing_from_real_tkinter(classes, methods) == ""
    wrong = missing_from_real_tkinter([*classes, "Lable"], [*methods, "overrideredirekt"])
    assert wrong == "Lable,overrideredirekt"
