import ast
import contextlib
import ctypes
import gc
import importlib
import re
import subprocess
import sys
import types
import weakref

import pytest

import deskcat.hand
import deskcat.windows
from deskcat.sprites import ANIMATIONS, ORANGE_TABBY, SIZE, mirror, to_rgba
from deskcat.world import World

from .conftest import PROJECT_ROOT
from .test_hand import FakeCat

SOURCE = PROJECT_ROOT / "deskcat" / "windows" / "window.py"
MAC_SOURCE = PROJECT_ROOT / "deskcat" / "macos" / "window.py"
MODULE = "deskcat.windows.window"

SIDE = SIZE * 2
KEY = "#ff00ff"

# The made-up work area as (left, top, right, bottom): a taskbar 40 high at
# the bottom of a 1920 by 1080 screen, a bar 62 wide at the left and one 30
# high at the top.
WORK = (62, 30, 1920, 1040)


def fake_tkinter():
    """No window: only a list of what was asked for, in order."""
    fake = types.ModuleType("tkinter")
    fake.log = log = []

    class Widget:
        def __init__(self, *args, **options):
            log.append((type(self).__name__, args, options))
            setattr(fake, type(self).__name__.lower(), self)

        def __getattr__(self, method):
            def call(*args, **options):
                log.append((f"{type(self).__name__}.{method}", args, options))

            return call

    class TclError(Exception):
        """What Tk raises when it cannot do what it was asked."""

    class Tk(Widget):
        pointer = (0, 0)  # where the mouse pointer is as Tk counts, or the error Tk raises when asked

        def winfo_pointerxy(self):
            log.append(("Tk.winfo_pointerxy", (), {}))
            if isinstance(self.pointer, Exception):
                raise self.pointer
            return self.pointer

    class Label(Widget):
        image = None

        def configure(self, image):
            # As in Tk: the label knows the image by name and does not keep it alive.
            self.image = weakref.ref(image)
            log.append(("Label.configure", (), {}))

    class PhotoImage:
        def __init__(self, width, height):
            self.width, self.height, self.data = width, height, None
            log.append(("PhotoImage", (width, height), {}))

        def put(self, data):
            self.data = data

        def zoom(self, factor):
            larger = PhotoImage(self.width * factor, self.height * factor)
            larger.data = self.data  # the same pixels, each one drawn larger
            return larger

    fake.Tk, fake.Label, fake.PhotoImage, fake.TclError = Tk, Label, PhotoImage, TclError
    return fake


class User32:
    """Fills the caller's rectangle the way Windows does: four longs in a row."""

    def __init__(self):
        self.area = WORK
        self.asked = []
        self.answer = 1

    def SystemParametersInfoW(self, action, param, pointer, flags):
        self.asked.append((action, param, flags))
        longs = (ctypes.c_long * 4)(*self.area)
        assert ctypes.sizeof(pointer._obj) == ctypes.sizeof(longs)
        ctypes.memmove(ctypes.addressof(pointer._obj), longs, ctypes.sizeof(longs))
        return self.answer


@contextlib.contextmanager
def loaded_window():
    """deskcat.windows.window bound to a fake tkinter; both are gone afterwards."""
    before = {name: sys.modules.pop(name, None) for name in ("tkinter", MODULE)}
    sys.modules["tkinter"] = fake_tkinter()
    try:
        yield importlib.import_module(MODULE)
    finally:
        vars(deskcat.windows).pop("window", None)
        for name, module in before.items():
            sys.modules.pop(name, None)
            if module is not None:
                sys.modules[name] = module


@pytest.fixture
def win(monkeypatch):
    """The module with a fake tkinter and a fake Windows; win.user32 is that Windows."""
    user32 = User32()
    monkeypatch.setattr(ctypes, "windll", types.SimpleNamespace(user32=user32), raising=False)
    with loaded_window() as module:
        module.user32 = user32
        yield module


def said(win, name):
    """(arguments, options) of each call with this name, oldest first."""
    return [(args, options) for called, args, options in win.tkinter.log if called == name]


def shown(win):
    """The image on the label, or None once nobody holds it any more."""
    gc.collect()
    return win.tkinter.label.image()


def rows_of(image):
    assert image.data == " ".join(re.findall(r"\{[^{}]*\}", image.data))
    return [row.strip("{}").split(" ") for row in image.data.split("} {")]


def frame_of(*pixel):
    return bytes(pixel) * (SIZE * SIZE)


SOLID = frame_of(10, 20, 30, 255)


def test_the_package_itself_is_only_a_docstring_so_it_loads_no_tkinter():
    body = ast.parse((SOURCE.parent / "__init__.py").read_text()).body
    assert len(body) == 1 and isinstance(body[0].value, ast.Constant)


def test_no_other_test_sees_the_fake_or_a_window_bound_to_it():
    before = sys.modules.get("tkinter")
    with loaded_window() as module:
        assert sys.modules["tkinter"] is module.tkinter is not before
    assert sys.modules.get("tkinter") is before and MODULE not in sys.modules
    assert not hasattr(deskcat.windows, "window")
    assert not hasattr(ctypes, "windll") or sys.platform == "win32"


def test_window_is_borderless_on_top_and_see_through_in_the_key_colour(win):
    win.CatWindow()
    assert (win.KEY_COLOUR, win.SCALE) == (KEY, 2)
    assert said(win, "Tk") == [((), {})]
    assert said(win, "Tk.overrideredirect") == [((True,), {})]
    assert said(win, "Tk.attributes") == [(("-topmost", True), {}), (("-transparentcolor", KEY), {})]
    assert said(win, "Tk.configure") == [((), {"bg": KEY})]
    assert said(win, "Tk.geometry") == [((f"{SIDE}x{SIDE}",), {})]
    ((parent,), options) = said(win, "Label")[0]
    assert parent is win.tkinter.tk
    assert options == {"bg": KEY, "bd": 0, "highlightthickness": 0, "padx": 0, "pady": 0}
    assert said(win, "Label.pack") == [((), {"fill": "both", "expand": True})]


def test_window_is_as_large_as_the_sprite_times_the_scale(win):
    window = win.CatWindow(size=2, scale=3)
    assert said(win, "Tk.geometry") == [(("6x6",), {})]
    window.show_frame(bytes([9, 9, 9, 255] * 4))
    assert said(win, "PhotoImage") == [((2, 2), {}), ((6, 6), {})]
    assert rows_of(shown(win)) == [["#090909"] * 2] * 2


def test_nothing_is_on_screen_until_show(win):
    window = win.CatWindow()
    names = [name for name, _, _ in win.tkinter.log]
    assert names[:2] == ["Tk", "Tk.withdraw"]
    assert not {"Tk.deiconify", "Tk.mainloop", "Tk.update", "Tk.lift"} & set(names)

    window.show()
    assert win.tkinter.log[len(names) :] == [("Tk.deiconify", (), {})]


def test_hide_takes_the_window_off_the_screen_and_show_brings_it_back(win):
    window = win.CatWindow()
    window.show()
    before = len(win.tkinter.log)
    win.hide(window)
    assert win.tkinter.log[before:] == [("Tk.withdraw", (), {})]
    window.show()
    assert win.tkinter.log[before:] == [("Tk.withdraw", (), {}), ("Tk.deiconify", (), {})]
    # Like tk_root: the macOS window has nothing like it, so it is no method.
    assert not hasattr(win.CatWindow, "hide")


def test_hiding_twice_or_before_the_first_show_only_withdraws_and_raises_nothing(win):
    window = win.CatWindow()
    before = len(win.tkinter.log)
    win.hide(window)  # never shown
    win.hide(window)
    window.show()
    names = [name for name, _, _ in win.tkinter.log[before:]]
    assert names == ["Tk.withdraw", "Tk.withdraw", "Tk.deiconify"]  # one show is enough after two hides


def test_the_frame_shown_before_hiding_is_still_there_after_and_is_not_drawn_again(win):
    window = win.CatWindow()
    window.show()
    window.show_frame(SOLID)
    first = shown(win)
    win.hide(window)
    assert shown(win) is first  # still held: Tk shows nothing once the image is dropped
    window.show()
    window.show_frame(SOLID)
    assert shown(win) is first and len(said(win, "Label.configure")) == 1
    assert len(said(win, "PhotoImage")) == 2


def test_a_hidden_window_is_still_moved_and_drawn_and_comes_back_that_way(win):
    window = win.CatWindow()
    window.show()
    window.show_frame(SOLID)
    win.hide(window)
    window.move_to(310.4, 120)
    window.show_frame(frame_of(1, 2, 3, 255))
    assert said(win, "Tk.geometry")[-1] == ((f"+310+{1040 - 120 - SIDE}",), {})
    assert rows_of(shown(win))[0][0] == "#010203" and len(said(win, "Label.configure")) == 2
    assert window.bounds() == (62, 1920 - SIDE, 1040 - 30 - SIDE)
    before = len(win.tkinter.log)
    window.show()
    # Nothing is set again on the way back: the place and the frame are what they were made while it was away.
    assert win.tkinter.log[before:] == [("Tk.deiconify", (), {})]
    window.show_frame(frame_of(1, 2, 3, 255))
    assert len(said(win, "Label.configure")) == 2


def test_show_frame_paints_clear_pixels_in_the_key_colour_and_solid_ones_in_their_own(win):
    frame = bytearray(SOLID)
    frame[4:8] = (9, 9, 9, 0)  # top row, second pixel: clear, whatever its colour
    frame[SIZE * 4 : SIZE * 4 + 4] = (1, 2, 3, 255)  # second row, first pixel
    frame[-4:] = (255, 255, 255, 255)  # bottom row, last pixel
    window = win.CatWindow()
    window.show_frame(bytes(frame))

    rows = rows_of(shown(win))
    assert [len(row) for row in rows] == [SIZE] * SIZE
    assert rows[0][:3] == ["#0a141e", KEY, "#0a141e"]
    assert rows[1][0] == "#010203" and rows[-1][-1] == "#ffffff"
    assert sum(row.count(KEY) for row in rows) == 1


def test_show_frame_builds_small_enlarges_by_the_scale_and_keeps_the_image(win):
    window = win.CatWindow()
    window.show_frame(SOLID)
    assert said(win, "PhotoImage") == [((SIZE, SIZE), {}), ((SIDE, SIDE), {})]
    first = shown(win)
    assert first is not None  # Tk shows nothing once the image is dropped
    assert (first.width, first.height) == (SIDE, SIDE)

    window.show_frame(SOLID)
    window.show_frame(bytearray(SOLID))
    assert shown(win) is first and len(said(win, "Label.configure")) == 1

    window.show_frame(frame_of(1, 2, 3, 255))
    assert shown(win) is not first and len(said(win, "Label.configure")) == 2


@pytest.mark.parametrize(
    "wrong, why",
    [
        (b"", "4096 bytes"),
        (SOLID[:-4], "4096 bytes"),
        (SOLID + SOLID[:4], "4096 bytes"),
        (SOLID[:-4] + bytes([10, 20, 30, 128]), "alpha 128"),
        (SOLID[:-4] + bytes([255, 0, 255, 255]), "see-through"),
    ],
)
def test_show_frame_refuses_what_this_window_cannot_show(win, wrong, why):
    window = win.CatWindow()
    window.show_frame(SOLID)
    before = (len(win.tkinter.log), shown(win))
    with pytest.raises(ValueError, match=why):
        window.show_frame(wrong)
    window.show_frame(SOLID)  # still the frame on screen, so still nothing to do
    assert (len(win.tkinter.log), shown(win)) == before


def test_every_frame_of_every_animation_can_be_shown_and_no_colour_is_the_key(win):
    solid = {"#%02x%02x%02x" % colour[:3] for colour in ORANGE_TABBY.values() if colour[3] == 255}
    assert KEY not in solid and len(solid) == len(ORANGE_TABBY) - 1

    window = win.CatWindow()
    frames = [way(frame) for animation in ANIMATIONS.values() for frame in animation.frames for way in (tuple, mirror)]
    assert len(frames) > 20
    for frame in frames:
        window.show_frame(to_rgba(frame, ORANGE_TABBY))
        used = {colour for row in rows_of(shown(win)) for colour in row}
        assert KEY in used and used - {KEY} <= solid

    with pytest.raises(ValueError, match="see-through"):
        window.show_frame(to_rgba(frames[0], {**ORANGE_TABBY, "o": (255, 0, 255, 255)}))


def test_move_to_counts_height_up_from_the_taskbar(win):
    window = win.CatWindow()
    window.move_to(300, 0)
    window.move_to(310.4, 120)
    win.user32.area = (0, 0, 1920, 1000)  # the taskbar grew and the other bars went
    window.move_to(310.4, 120)
    places = [args[0] for args, _ in said(win, "Tk.geometry")[1:]]
    assert places == [f"+300+{1040 - SIDE}", f"+310+{1040 - 120 - SIDE}", f"+310+{1000 - 120 - SIDE}"]
    assert win.user32.asked == [(0x0030, 0, 0)] * 3


def test_bounds_keep_the_whole_cat_inside_the_work_area(win):
    window = win.CatWindow()
    left, right, top = window.bounds()
    assert (left, right, top) == (62, 1920 - SIDE, 1040 - 30 - SIDE)

    world = World(window.bounds())
    for x, y in ((-1e9, -1e9), (1e9, -1e9), (-1e9, 1e9), (1e9, 1e9)):
        world.move_to(x, y)
        window.move_to(world.x, world.y)
        across, down = map(int, re.findall(r"\d+", said(win, "Tk.geometry")[-1][0][0]))
        assert 62 <= across <= across + SIDE <= 1920
        assert 30 <= down <= down + SIDE <= 1040
    assert (across, down) == (right, 30)

    win.user32.area = (5, 7, 45, 37)  # smaller than the cat
    assert window.bounds() == (5, 5, 0)
    World(window.bounds())


def test_a_windows_that_gives_no_work_area_is_an_error_not_a_cat_at_zero(win):
    window = win.CatWindow()
    win.user32.answer = 0
    with pytest.raises(OSError):
        window.move_to(0, 0)
    with pytest.raises(OSError):
        window.bounds()
    assert len(said(win, "Tk.geometry")) == 1


def test_only_the_screen_pixels_of_a_solid_sprite_pixel_are_on_the_cat(win):
    size, scale = 4, 3
    frame = bytearray(size * size * 4)
    frame[(1 * size + 2) * 4 + 3] = 255  # one solid pixel: column 2, row 1 from the top
    places = [(x, y) for x in range(size * scale) for y in range(size * scale)]
    on_the_cat = {(x, y) for x, y in places if not win._is_clear(bytes(frame), size, scale, x, y)}
    # Three screen pixels each way, from its first to its last, and no other:
    # not with row and column swapped, and not counted from the bottom.
    assert on_the_cat == {(x, y) for x in (6, 7, 8) for y in (3, 4, 5)}
    # Clear is what the alpha says, whatever the colour under it.
    assert win._is_clear(frame_of(10, 20, 30, 0), SIZE, 2, 0, 0)


def test_outside_the_picture_and_before_the_first_frame_nothing_is_on_the_cat(win):
    assert not win._is_clear(SOLID, SIZE, 2, 0, 0) and not win._is_clear(SOLID, SIZE, 2, SIDE - 1, SIDE - 1)
    for x, y in [(-1, 0), (0, -1), (SIDE, 0), (0, SIDE)]:
        assert win._is_clear(SOLID, SIZE, 2, x, y)
    assert win._is_clear(None, SIZE, 2, 0, 0) and win._is_clear(b"", SIZE, 2, 0, 0)


def at(x_root, y_root, **place):
    """A Tk mouse event: where the pointer is on the screen, from the top-left."""
    return types.SimpleNamespace(x_root=x_root, y_root=y_root, **place)


def test_the_pointer_is_move_to_backwards(win):
    window = win.CatWindow()
    for area in (WORK, (0, 0, 1920, 1000)):  # then the taskbar grew and the other bars went
        win.user32.area = area
        for x, y in ((300, 0), (710, 120)):
            window.move_to(x, y)
            across, down = map(int, re.findall(r"\d+", said(win, "Tk.geometry")[-1][0][0]))
            # The pointer on the bottom-left corner of the cat is where the cat is.
            assert win._pointer(at(across, down + SIDE)) == (x, y)
    # Above the ground is upward on the screen, and to the right is to the right.
    assert win._pointer(at(5, 1000 - 40)) == (5, 40)
    assert win.user32.asked == [(0x0030, 0, 0)] * 9


def test_the_pointer_is_nowhere_and_nothing_is_raised_when_windows_gives_no_work_area(win):
    assert win._pointer(at(300, 500)) == (300, 540)
    win.user32.answer = 0
    assert win._pointer(at(300, 500)) is None


class Hand:
    """Only a list of what the window asked of it."""

    def __init__(self):
        self.asked = []

    def __getattr__(self, name):
        return lambda *args: self.asked.append((name, *args))


class Menu:
    """Only a list of where on the screen it was asked to open."""

    def __init__(self):
        self.opened = []

    def popup(self, x, y):
        self.opened.append((x, y))


def bound(win, kind):
    """The one thing the label calls for this kind of mouse event."""
    (call,) = [args[1] for args, options in said(win, "Label.bind") if args[0] == kind and not options]
    return call


def small_window(win):
    """(window, its hand): 4 by 4 at scale 3, with one solid pixel in column 2
    of row 1 from the top, so screen pixels 6 to 8 across and 3 to 5 down."""
    window, hand = win.CatWindow(size=4, scale=3), Hand()
    frame = bytearray(4 * 4 * 4)
    frame[(1 * 4 + 2) * 4 + 3] = 255
    window.show_frame(bytes(frame))
    window.set_hand(hand)
    return window, hand


def test_a_left_press_on_the_cat_reaches_the_hand_in_the_logics_coordinates(win):
    window, hand = small_window(win)
    press = bound(win, "<ButtonPress-1>")
    # The place in the window picks the pixel; the place on the screen is passed on.
    press(at(300, 500, x=6, y=3))
    press(at(310, 900, x=8, y=5))
    assert hand.asked == [("press", 300, 1040 - 500), ("press", 310, 1040 - 900)]

    window.show_frame(bytes(4 * 4 * 4))  # the pixel is looked up in the frame shown now
    press(at(300, 500, x=6, y=3))
    assert len(hand.asked) == 2


def test_a_press_beside_the_cat_or_with_no_work_area_reaches_no_hand_and_raises_nothing(win):
    window, hand = small_window(win)
    press = bound(win, "<ButtonPress-1>")
    # Clear pixels of the square, among them the solid one's place with x and y swapped.
    for x, y in [(3, 6), (5, 3), (9, 3), (6, 2), (6, 6), (0, 0), (-1, 4), (7, 12)]:
        press(at(300, 500, x=x, y=y))
    win.user32.answer = 0
    press(at(300, 500, x=7, y=4))
    assert hand.asked == []

    win.user32.answer = 1
    press(at(300, 500, x=7, y=4))
    assert hand.asked == [("press", 300, 540)]


def test_a_press_before_any_hand_or_any_frame_and_after_none_does_nothing(win):
    window, hand = win.CatWindow(size=4, scale=3), Hand()
    press = bound(win, "<ButtonPress-1>")
    press(at(300, 500, x=7, y=4))  # no hand yet
    window.set_hand(hand)
    press(at(300, 500, x=7, y=4))  # no frame yet: nothing is on the cat
    window.show_frame(bytes([9, 9, 9, 255] * 16))
    window.set_hand(None)
    press(at(300, 500, x=7, y=4))
    assert hand.asked == []


def test_the_label_is_bound_once_however_often_a_hand_or_a_menu_is_handed_in(win):
    window, first = small_window(win)
    other, menu, later = Hand(), Menu(), Menu()
    window.set_menu(menu)
    kinds = ["<ButtonPress-1>", "<B1-Motion>", "<ButtonRelease-1>", "<Button-3>"]
    gesture = [("press", 300, 540), ("move", 300, 540), ("release", 300, 540)]
    before = len(win.tkinter.log)

    window.set_hand(first)
    window.set_menu(menu)
    for kind in kinds:
        bound(win, kind)(at(300, 500, x=7, y=4))
    assert (first.asked, menu.opened) == (gesture, [(300, 500)])  # handed in twice, told once

    for hand, opens in ((other, later), (None, None), (other, later)):
        window.set_hand(hand)
        window.set_menu(opens)
    for kind in kinds:
        bound(win, kind)(at(300, 500, x=7, y=4))
    assert (first.asked, other.asked) == (gesture, gesture)
    assert (menu.opened, later.opened) == ([(300, 500)], [(300, 500)])

    # Keeping a hand or a menu asks nothing of Tk: the bindings were made with the window.
    assert len(win.tkinter.log) == before
    assert [args[0] for args, _ in said(win, "Label.bind")] == kinds
    assert said(win, "Tk.bind") == []


def test_a_move_and_a_release_reach_the_hand_wherever_the_pointer_is(win):
    window, hand = small_window(win)
    move, release = bound(win, "<B1-Motion>"), bound(win, "<ButtonRelease-1>")
    # On the cat, over a clear pixel of the square, and far outside the window.
    move(at(300, 500, x=7, y=4))
    move(at(293, 496, x=0, y=0))
    move(at(900, 40, x=600, y=-460))
    release(at(301, 501, x=7, y=4))
    release(at(294, 497, x=0, y=0))
    release(at(901, 41, x=600, y=-460))
    assert hand.asked == [
        ("move", 300, 540), ("move", 293, 544), ("move", 900, 1000),
        ("release", 301, 539), ("release", 294, 543), ("release", 901, 999),
    ]

    window.show_frame(bytes(4 * 4 * 4))  # nor does a frame that is clear all over stop them
    move(at(300, 500, x=7, y=4))
    release(at(300, 500, x=7, y=4))
    assert hand.asked[6:] == [("move", 300, 540), ("release", 300, 540)]


def test_a_move_or_a_release_with_no_hand_or_no_work_area_does_nothing_and_raises_nothing(win):
    window, hand = win.CatWindow(size=4, scale=3), Hand()
    move, release = bound(win, "<B1-Motion>"), bound(win, "<ButtonRelease-1>")
    for call in (move, release):
        call(at(300, 500, x=7, y=4))  # no hand yet
        window.set_hand(hand)
        win.user32.answer = 0
        call(at(300, 500, x=7, y=4))
        win.user32.answer = 1
        window.set_hand(None)
        call(at(300, 500, x=7, y=4))
    assert hand.asked == []


def test_with_the_real_hand_the_mouse_drags_drops_and_pokes_the_cat(win):
    window, _ = small_window(win)
    cat = FakeCat(x=400, y=90)
    window.set_hand(deskcat.hand.Hand(cat))
    press, move, release = (bound(win, kind) for kind in ("<ButtonPress-1>", "<B1-Motion>", "<ButtonRelease-1>"))

    press(at(420, 1040 - 100, x=7, y=4))
    move(at(420, 1040 - 103, x=7, y=1))  # not far enough yet
    assert cat.calls == []
    move(at(420, 1040 - 104, x=7, y=0))  # picked up 20 right of and 14 above the corner
    move(at(700, 1040 - 514, x=287, y=-410))
    release(at(20, 1040 - 20, x=-393, y=84))
    assert cat.calls == ["pick_up", ("drag_to", 400, 90), ("drag_to", 680, 500), ("drop", 0, 6)]

    press(at(5, 1040 - 10, x=7, y=4))
    release(at(5, 1040 - 10, x=7, y=4))
    assert cat.calls[4:] == ["poke"]

    # A press beside the cat starts nothing, whatever follows it.
    press(at(5, 1040 - 10, x=0, y=0))
    move(at(105, 1040 - 110, x=100, y=-100))
    release(at(105, 1040 - 110, x=100, y=-100))
    assert len(cat.calls) == 5


def test_a_right_click_on_the_cat_opens_the_menu_where_the_click_was_on_the_screen(win):
    window, hand = small_window(win)
    menu = Menu()
    window.set_menu(menu)
    click = bound(win, "<Button-3>")
    # The place in the window picks the pixel; the place on the screen is
    # passed on as Tk gives it, counted from the top.
    click(at(300, 500, x=6, y=3))
    click(at(310, 900, x=8, y=5))
    win.user32.answer = 0  # the menu needs no work area
    click(at(320, 40, x=7, y=4))
    assert menu.opened == [(300, 500), (310, 900), (320, 40)]
    assert win.user32.asked == [] and hand.asked == []  # and the hand hears nothing of it

    window.show_frame(bytes(4 * 4 * 4))  # the pixel is looked up in the frame shown now
    click(at(300, 500, x=6, y=3))
    assert len(menu.opened) == 3


def test_a_right_click_beside_the_cat_or_with_no_menu_opens_nothing_and_raises_nothing(win):
    window, menu = win.CatWindow(size=4, scale=3), Menu()
    click = bound(win, "<Button-3>")
    frame = bytearray(4 * 4 * 4)
    frame[(1 * 4 + 2) * 4 + 3] = 255
    click(at(300, 500, x=7, y=4))  # no menu yet and no frame
    window.set_menu(menu)
    click(at(300, 500, x=7, y=4))  # no frame yet: nothing is on the cat
    window.show_frame(bytes(frame))
    # Clear pixels of the square, among them the solid one's place with x and y swapped.
    for x, y in [(3, 6), (5, 3), (9, 3), (6, 2), (6, 6), (0, 0), (-1, 4), (7, 12)]:
        click(at(300, 500, x=x, y=y))
    window.set_menu(None)
    click(at(300, 500, x=7, y=4))
    assert menu.opened == []

    window.set_menu(menu)
    click(at(300, 500, x=7, y=4))
    assert menu.opened == [(300, 500)]


def test_the_hand_and_the_menu_are_kept_through_hide_and_show_and_nothing_is_bound_again(win):
    window, hand = small_window(win)
    menu = Menu()
    window.set_menu(menu)
    window.show()
    win.hide(window)
    window.show()
    bound(win, "<ButtonPress-1>")(at(300, 500, x=7, y=4))  # the frame is kept too: this is on the cat
    bound(win, "<Button-3>")(at(300, 500, x=7, y=4))
    assert (hand.asked, menu.opened) == ([("press", 300, 540)], [(300, 500)])
    assert len(said(win, "Label.bind")) == 4

    # Handed in while it is away, they are there when it is back.
    other, later = Hand(), Menu()
    win.hide(window)
    window.set_hand(other)
    window.set_menu(later)
    window.show()
    bound(win, "<ButtonPress-1>")(at(300, 500, x=7, y=4))
    bound(win, "<Button-3>")(at(300, 500, x=7, y=4))
    assert (other.asked, later.opened) == ([("press", 300, 540)], [(300, 500)])
    assert len(hand.asked) == 1 and len(menu.opened) == 1


def test_the_left_button_never_opens_the_menu(win):
    window, hand = small_window(win)
    menu = Menu()
    window.set_menu(menu)
    for kind in ("<ButtonPress-1>", "<B1-Motion>", "<ButtonRelease-1>"):
        bound(win, kind)(at(300, 500, x=7, y=4))
    assert len(hand.asked) == 3 and menu.opened == []


def test_what_a_hand_or_a_menu_raises_comes_out_of_the_window(win):
    class Broken:
        def __getattr__(self, name):
            raise ZeroDivisionError(name)

    window, _ = small_window(win)
    window.set_hand(Broken())
    window.set_menu(Broken())
    # The window catches nothing: keeping an error out of Tk is the app's,
    # which hands in things that let none out.
    asked = {"<ButtonPress-1>": "press", "<B1-Motion>": "move", "<ButtonRelease-1>": "release", "<Button-3>": "popup"}
    for kind, name in asked.items():
        with pytest.raises(ZeroDivisionError, match=name):
            bound(win, kind)(at(300, 500, x=7, y=4))


def test_the_app_reaches_the_tk_root_through_a_function_of_the_module_not_a_method(win):
    window = win.CatWindow()
    before = len(win.tkinter.log)
    assert win.tk_root(window) is win.tkinter.tk
    assert len(win.tkinter.log) == before  # asking for it does nothing to the window
    assert not hasattr(win.CatWindow, "tk_root")


def asked_where(win, window, x, y):
    """What pointer() says with the mouse pointer there on the screen, as Tk
    counts: from the top-left corner, y downward."""
    win.tkinter.tk.pointer = (x, y)
    return win.pointer(window)


@pytest.mark.parametrize(
    "on_screen, place",
    [
        ((300, 500), (300, 540)),
        ((0, 0), (0, 1040)),  # the top-left corner of the screen
        ((1919, 1079), (1919, -39)),  # on the taskbar, below the ground: given as it is
        ((5, 1040), (5, 0)),  # on the ground
        ((1040, 5), (1040, 1035)),  # across is across and down is down
        ((-200, 1300), (-200, -260)),  # on a second screen, left of this one and lower
    ],
)
def test_the_pointer_asked_for_is_given_in_the_logics_coordinates_wherever_it_is(win, on_screen, place):
    window = win.CatWindow()
    assert win.pointer(window) == (0, 1040)  # where the fake's pointer is until a test moves it
    assert asked_where(win, window, *on_screen) == place
    # As a mouse event's place there, and the bottom-left corner of a cat put there is under it.
    assert win._pointer(at(*on_screen)) == place
    window.move_to(*place)
    across, down = map(int, re.findall(r"-?\d+", said(win, "Tk.geometry")[-1][0][0]))
    assert (across, down + SIDE) == on_screen


def test_the_pointer_asked_for_follows_a_work_area_that_changed_between_two_asks(win):
    window = win.CatWindow()
    assert asked_where(win, window, 300, 500) == (300, 540)
    win.user32.area = (0, 0, 1920, 1000)  # the taskbar grew and the other bars went
    assert asked_where(win, window, 300, 500) == (300, 500)
    win.user32.area = (0, 40, 1920, 1080)  # the taskbar went to the top: the ground is the screen's edge
    assert asked_where(win, window, 300, 500) == (300, 580)
    assert win.user32.asked == [(0x0030, 0, 0)] * 3  # asked each time, and once


def test_the_pointer_asked_for_is_nowhere_without_a_work_area_and_nothing_is_raised_or_remembered(win):
    window = win.CatWindow()
    win.user32.answer = 0
    assert asked_where(win, window, 300, 500) is None
    win.user32.answer = 1
    assert asked_where(win, window, 300, 500) == (300, 540)


def test_the_pointer_asked_for_is_nowhere_when_tk_cannot_say_and_nothing_is_raised_or_remembered(win):
    window = win.CatWindow()
    win.tkinter.tk.pointer = win.tkinter.TclError('can\'t invoke "winfo" command: application has been destroyed')
    assert win.pointer(window) is None
    assert asked_where(win, window, 300, 500) == (300, 540)


def test_a_pointer_that_is_not_on_this_screen_is_nowhere_and_one_with_only_one_minus_one_is_a_place(win):
    window = win.CatWindow()
    assert asked_where(win, window, -1, -1) is None
    assert asked_where(win, window, -1, 500) == (-1, 540)
    assert asked_where(win, window, 300, -1) == (300, 1041)
    assert asked_where(win, window, -2, -2) == (-2, 1042)


@pytest.mark.parametrize("where, answer", [((300, 500), 1), ((-1, -1), 1), ((300, 500), 0), ("an error", 1)])
def test_asking_for_the_pointer_asks_tk_one_thing_at_most_and_does_nothing_to_the_window(win, where, answer):
    window = win.CatWindow()
    window.show()
    win.tkinter.tk.pointer = win.tkinter.TclError("no") if where == "an error" else where
    win.user32.answer = answer
    before = len(win.tkinter.log)
    win.pointer(window)
    # With no work area there is no place to give, whatever Tk would say.
    assert win.tkinter.log[before:] == [("Tk.winfo_pointerxy", (), {})] * answer


def test_the_pointer_is_asked_through_a_function_of_the_module_not_a_method(win):
    assert callable(win.pointer) and win.pointer.__module__ == MODULE
    # Like tk_root: the macOS window has nothing like it, so it is no method.
    assert not hasattr(win.CatWindow, "pointer") and not hasattr(win.CatWindow(), "pointer")


def x_asked_where(win, window, x, y):
    """What pointer_x() says with the mouse pointer there on the screen, as Tk
    counts: from the top-left corner, y downward."""
    win.tkinter.tk.pointer = (x, y)
    return win.pointer_x(window)


@pytest.mark.parametrize(
    "across, x",
    [
        (300, 268),
        (32, 0),  # the cat's left corner at the screen's edge: its middle is half a cat in
        (1919, 1887),  # the cat would stand half out of the screen: not brought inside
        (0, -32),
        (-200, -232),  # on a second screen, left of this one: below zero, as it is
        (-1, -33),  # one pixel left of the screen, with a y that is not -1: a place
    ],
)
def test_the_dots_x_for_the_cat_is_the_pointers_less_half_the_side_of_the_cats_window(win, across, x):
    window = win.CatWindow()
    assert SIDE / 2 == 32
    assert x_asked_where(win, window, across, 500) == x
    # A cat put there has its middle under the pointer.
    window.move_to(x, 0)
    left = int(re.findall(r"-?\d+", said(win, "Tk.geometry")[-1][0][0])[0])
    assert left + SIDE / 2 == across


@pytest.mark.parametrize("size, scale, x", [(4, 3, 294), (3, 3, 295.5), (32, 1, 284), (5, 1, 297.5), (1, 1, 299.5)])
def test_the_dots_x_follows_the_windows_own_side_and_is_not_rounded(win, size, scale, x):
    window = win.CatWindow(size=size, scale=scale)
    assert x_asked_where(win, window, 300, 500) == x == 300 - size * scale / 2
    # Not the last window's side either: a second one of another size is asked for its own.
    assert x_asked_where(win, win.CatWindow(), 300, 500) == 268


@pytest.mark.parametrize("down", [0, 500, 1040, 1079, 1300, -1, -700])
def test_how_high_the_pointer_is_makes_no_difference_to_the_dots_x_and_is_not_given(win, down):
    window = win.CatWindow()
    x = x_asked_where(win, window, 300, down)
    assert x == 268 and type(x) in (int, float)  # one number, not a place


def test_the_dots_x_is_nowhere_whenever_the_pointer_is_and_nothing_is_raised_or_remembered(win):
    window = win.CatWindow()
    win.user32.answer = 0  # Windows gives no work area
    assert x_asked_where(win, window, 300, 500) is None
    win.user32.answer = 1
    assert x_asked_where(win, window, 300, 500) == 268
    win.tkinter.tk.pointer = win.tkinter.TclError('can\'t invoke "winfo" command: application has been destroyed')
    assert win.pointer_x(window) is None
    assert x_asked_where(win, window, 300, 500) == 268
    assert x_asked_where(win, window, -1, -1) is None  # not on this screen
    assert x_asked_where(win, window, -1, 5) == -33
    assert x_asked_where(win, window, 32, -1) == 0  # at the edge, and a nought is a place, not nowhere
    assert x_asked_where(win, window, 300, 500) == 268


def test_the_dots_x_is_what_pointer_says_asked_once_with_the_window(win, monkeypatch):
    window, asked = win.CatWindow(), []

    def pointer(*args, **options):
        asked.append((args, options))
        return answers.pop(0)

    monkeypatch.setattr(win, "pointer", pointer)
    # The second number is never looked at: something that cannot be counted with does no harm.
    answers = [(700, 123), None, (0, None), (40.5, "high")]
    assert [win.pointer_x(window) for _ in range(4)] == [668, None, -32, 8.5]
    assert asked == [((window,), {})] * 4


@pytest.mark.parametrize("where, answer", [((300, 500), 1), ((-1, -1), 1), ((300, 500), 0), ("an error", 1)])
def test_asking_for_the_dots_x_asks_tk_one_thing_at_most_and_does_nothing_to_the_window(win, where, answer):
    window = win.CatWindow()
    window.show()
    win.tkinter.tk.pointer = win.tkinter.TclError("no") if where == "an error" else where
    win.user32.answer = answer
    before, areas = len(win.tkinter.log), len(win.user32.asked)
    win.pointer_x(window)
    assert win.tkinter.log[before:] == [("Tk.winfo_pointerxy", (), {})] * answer
    assert len(win.user32.asked) == areas + 1  # and Windows once, for the ground


@pytest.mark.parametrize("error", [RuntimeError, ValueError])
def test_an_error_that_pointer_lets_through_comes_out_of_the_dots_x_too(win, error):
    window = win.CatWindow()
    win.tkinter.tk.pointer = error("not Tk's")
    with pytest.raises(error, match="not Tk's"):
        win.pointer(window)
    with pytest.raises(error, match="not Tk's"):
        win.pointer_x(window)


def test_the_dots_x_is_asked_through_a_function_of_the_module_not_a_method(win):
    assert callable(win.pointer_x) and win.pointer_x.__module__ == MODULE
    assert not hasattr(win.CatWindow, "pointer_x") and not hasattr(win.CatWindow(), "pointer_x")


def public_methods(source):
    """{name: arguments} of CatWindow, read from the source without importing it."""
    (cat_window,) = [node for node in ast.parse(source.read_text()).body if getattr(node, "name", "") == "CatWindow"]
    methods = [part for part in cat_window.body if isinstance(part, ast.FunctionDef)]
    return {m.name: ast.unparse(m.args) for m in methods if m.name == "__init__" or not m.name.startswith("_")}


def test_same_public_methods_as_the_macos_window():
    # The two windows are compared whole: a public method that only one of
    # them has, or an argument spelt otherwise, fails here.
    windows, mac = public_methods(SOURCE), public_methods(MAC_SOURCE)
    assert windows == mac
    assert sorted(windows) == ["__init__", "bounds", "move_to", "set_hand", "set_menu", "show", "show_frame"]


# What calls are made on in window.py that is plain Python (see used_in_source).
PLAIN = {"self._hand", "self._menu"}


def used_in_source(source, plain=()):
    """(tkinter classes made, methods called on tkinter's things, which of
    `plain` calls were made on) in a source text. A call counts as plain
    Python only when it is made on something listed in `plain`, on a text or
    on ctypes; a call on anything else is taken for tkinter's."""
    classes, methods, others = set(), set(), set()
    for node in ast.walk(ast.parse(source)):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)):
            continue
        owner = node.func.value
        if isinstance(owner, ast.Name) and owner.id == "tkinter":
            classes.add(node.func.attr)
        elif ast.unparse(owner) in plain:
            others.add(ast.unparse(owner))
        elif not isinstance(owner, ast.Constant) and "ctypes" not in ast.unparse(owner):
            methods.add(node.func.attr)
    return sorted(classes), sorted(methods), others


# A fake accepts any name, so a misspelt one would pass every test above.
# This asks the real tkinter, in a child process that only looks names up: no
# window. A Python built without Tk cannot import tkinter but still has its
# source, and the names are read from that instead.
PROBE = """
import ast, importlib.util, sys
classes, methods = (part.split(",") for part in sys.argv[1:3])
try:
    import tkinter
    has = lambda name: hasattr(tkinter, name)
    members = lambda name: set(dir(getattr(tkinter, name, None)))
except ImportError:
    spec = importlib.util.find_spec("tkinter")
    if spec is None or not spec.origin:
        sys.exit(3)
    with open(spec.origin, encoding="utf-8") as source:
        written = {node.name: node for node in ast.parse(source.read()).body if isinstance(node, ast.ClassDef)}
    has = written.__contains__

    def members(name):
        body = written[name].body if name in written else []
        own = {part.name for part in body if isinstance(part, ast.FunctionDef)}
        own |= {target.id for part in body if isinstance(part, ast.Assign) for target in part.targets}
        return own.union(*(members(getattr(base, "id", "")) for base in getattr(written.get(name), "bases", [])))

known = set().union(*(members(name) for name in classes))
print(",".join([name for name in classes if not has(name)] + [name for name in methods if name not in known]))
"""


def missing_from_real_tkinter(classes, methods):
    done = subprocess.run(
        [sys.executable, "-c", PROBE, ",".join(classes), ",".join(methods)],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
    )
    if done.returncode == 3:
        pytest.skip("this Python has no tkinter at all")
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


def test_every_tkinter_class_and_method_used_exists_in_the_real_tkinter():
    classes, methods, plain = used_in_source(SOURCE.read_text(), PLAIN)
    assert classes == ["Label", "PhotoImage", "Tk"]
    assert {"withdraw", "overrideredirect", "attributes", "deiconify", "geometry", "put", "zoom", "bind"} <= set(methods)
    assert "winfo_pointerxy" in methods
    assert plain == PLAIN  # nothing is listed that is not there
    assert missing_from_real_tkinter(classes, methods) == ""
    wrong = missing_from_real_tkinter([*classes, "Lable"], [*methods, "overrideredirekt"])
    assert wrong == "Lable,overrideredirekt"


def test_a_call_on_anything_not_listed_as_plain_is_asked_of_the_real_tkinter():
    source = 'self._hand.press(1)\nself._label.bind("a", b)\nhand.press(2)\nself._handle.grab()\n" ".join(c)\ntkinter.Tk()'
    assert used_in_source(source, {"self._hand"}) == (["Tk"], ["bind", "grab", "press"], {"self._hand"})
    assert used_in_source(source) == (["Tk"], ["bind", "grab", "press"], set())
    # In window.py itself the calls on the hand and the menu are the only ones left out.
    left_out = set(used_in_source(SOURCE.read_text())[1]) - set(used_in_source(SOURCE.read_text(), PLAIN)[1])
    assert left_out == {"press", "move", "release", "popup"}
