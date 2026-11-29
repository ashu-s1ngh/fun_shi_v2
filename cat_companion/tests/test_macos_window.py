import ast
import contextlib
import importlib
import random
import subprocess
import sys
import types
from collections import namedtuple

import pytest

import deskcat.macos
from deskcat.cat import Cat
from deskcat.hand import Hand
from deskcat.sprites import SIZE
from deskcat.world import World

from .conftest import PROJECT_ROOT

SOURCE = PROJECT_ROOT / "deskcat" / "macos" / "window.py"
MODULE = "deskcat.macos.window"

Point = namedtuple("Point", "x y")
Area = namedtuple("Area", "width height")
Rect = namedtuple("Rect", "origin size")


def rect(x, y, width, height):
    return Rect(Point(x, y), Area(width, height))


# The made-up screen: a Dock 70 wide at the left and one 90 high at the bottom.
VISIBLE = rect(70, 90, 1370, 780)
SIDE = SIZE * 2


class Recorder:
    """Stands in for an AppKit class and its one object: logs every call."""

    def __init__(self, log, name, **answers):
        self._log, self._name, self._answers = log, name, answers

    def __getattr__(self, method):
        def call(*args):
            self._log.append((f"{self._name}.{method}", args))
            return self._answers.get(method, self)

        return call


class Screen:
    def __init__(self, frame):
        self.frame = frame

    def visibleFrame(self):
        return self.frame


class Screens:
    """What NSScreen.screens() gives; `attached` may be emptied by a test.

    The real list ends the whole process when an entry it does not have is
    asked for, and only len() is known to be safe on the real empty one. Here
    anything else fails the test, with an error that no `except` for an
    ordinary error (OSError, IndexError, Exception) catches.
    """

    def __init__(self, *attached):
        self.attached = list(attached)

    def __len__(self):
        return len(self.attached)

    def __bool__(self):
        return bool(self.attached) or pytest.fail("the empty screens list was asked for more than its length")

    def __getitem__(self, index):
        if not (isinstance(index, int) and 0 <= index < len(self.attached)):
            pytest.fail(f"screens[{index!r}] of {len(self.attached)}: the real AppKit ends the process here")
        return self.attached[index]


def fake_appkit():
    """No window, no screen: only a list of what was asked for, in order."""
    fake = types.ModuleType("AppKit")
    fake.log = log = []

    class NSView:
        @classmethod
        def alloc(cls):
            return cls()

        def initWithFrame_(self, frame):
            self._frame = frame
            return self

        def bounds(self):
            return rect(0, 0, *self._frame.size)

        def setNeedsDisplay_(self, flag):
            log.append(("NSView.setNeedsDisplay_", (flag,)))

        # Every real view has a place for a menu, empty until one is set.
        _menu = None

        def setMenu_(self, menu):
            self._menu = menu

        def menu(self):
            return self._menu

    fake.NSView = NSView
    fake.NSPanel = Recorder(log, "NSPanel")
    fake.NSGraphicsContext = Recorder(log, "NSGraphicsContext")
    fake.pixels = bytearray()
    fake.NSBitmapImageRep = Recorder(log, "NSBitmapImageRep", bitmapData=fake.pixels)
    fake.clear = Recorder(log, "clear")
    fake.NSColor = Recorder(log, "NSColor", clearColor=fake.clear)
    # The second screen is where the user is typing; the cat must not go there.
    fake.screen = Screen(VISIBLE)
    fake.screens = Screens(fake.screen, Screen(rect(1440, 0, 800, 600)))
    fake.NSScreen = Recorder(log, "NSScreen", screens=fake.screens)
    # Where the pointer is on the screen, counted from its bottom-left corner.
    fake.pointer = Point(0, 0)
    fake.NSEvent = types.SimpleNamespace(mouseLocation=lambda: fake.pointer)
    fake.NSMakeRect, fake.NSMakePoint = rect, Point
    fake.NSRectFill = lambda area: log.append(("NSRectFill", (area,)))
    # The values the real AppKit gives, read from it by hand.
    fake.NSWindowStyleMaskBorderless = 0
    fake.NSWindowStyleMaskNonactivatingPanel = 128
    fake.NSBackingStoreBuffered = 2
    fake.NSFloatingWindowLevel = 3
    fake.NSWindowCollectionBehaviorCanJoinAllSpaces = 1
    fake.NSWindowCollectionBehaviorStationary = 16
    fake.NSWindowCollectionBehaviorIgnoresCycle = 64
    fake.NSImageInterpolationNone = 1
    fake.NSBitmapFormatAlphaNonpremultiplied = 2
    fake.NSDeviceRGBColorSpace = "NSDeviceRGBColorSpace"
    return fake


@contextlib.contextmanager
def loaded_window():
    """deskcat.macos.window bound to a fake AppKit; both are gone afterwards."""
    before = {name: sys.modules.pop(name, None) for name in ("AppKit", MODULE)}
    sys.modules["AppKit"] = fake_appkit()
    try:
        yield importlib.import_module(MODULE)
    finally:
        vars(deskcat.macos).pop("window", None)
        for name, module in before.items():
            sys.modules.pop(name, None)
            if module is not None:
                sys.modules[name] = module


@pytest.fixture
def mac():
    with loaded_window() as module:
        yield module


def calls(mac, start=""):
    return [name for name, _ in mac.AppKit.log if name.startswith(start)]


def said(mac, name):
    """The arguments of each call with this name, oldest first."""
    return [args for called, args in mac.AppKit.log if called == name]


def frame_of(byte):
    return bytes([byte]) * (SIZE * SIZE * 4)


def used_in_source(source=None):
    """(AppKit.<name> names, method names called or overridden, methods called
    on the hand) in window.py. The hand is plain Python and the only thing
    there that is: a call counts as the hand's only when made on `.hand`."""
    names, methods, on_hand = set(), set(), set()
    for node in ast.walk(ast.parse(source or SOURCE.read_text())):
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "AppKit":
            names.add(node.attr)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            owner = node.func.value
            is_hand = isinstance(owner, ast.Attribute) and owner.attr == "hand"
            (on_hand if is_hand else methods).add(node.func.attr)
        elif isinstance(node, ast.ClassDef) and node.bases:
            methods |= {part.name for part in node.body if isinstance(part, ast.FunctionDef)}
    return sorted(names), sorted(m for m in methods - names if not m.startswith("_")), sorted(on_hand)


def appkit_used_in(source, plain=()):
    """(AppKit.<name> names, methods called on AppKit's things or written for
    AppKit to call, what the other calls were made on) in a source text, for
    the files that also hold plain Python. A call counts as plain Python only
    when it is made on something listed in `plain` or on a module the source
    imports; a call on anything else is taken for AppKit's."""
    tree = ast.parse(source)
    modules = {alias.asname or alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names}
    names, methods, others = set(), set(), set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "AppKit":
            names.add(node.attr)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            owner = ast.unparse(node.func.value)
            root = owner.split(".")[0]
            if owner in plain or (root in modules and root != "AppKit"):
                others.add(owner)
            else:
                methods.add(node.func.attr)
        elif isinstance(node, ast.ClassDef) and node.bases:
            methods |= {part.name for part in node.body if isinstance(part, ast.FunctionDef)}
    return sorted(names), sorted(methods - names), others


def made_window(mac, shown=255):
    """(window, its view), showing a frame that is solid all over."""
    window = mac.CatWindow()
    window.show_frame(frame_of(shown))
    (view,) = said(mac, "NSPanel.setContentView_")[0]
    return window, view


def mouse(mac, view, kind, x, y, spot=(SIDE / 2, SIDE / 2)):
    """A fake mouse event with the pointer at x, y of the screen. `spot` is
    where that is in the window, counted from its bottom-left corner."""
    mac.AppKit.pointer = Point(x, y)
    getattr(view, kind)(types.SimpleNamespace(locationInWindow=lambda: Point(*spot)))


class Notes:
    """A hand or a cat that only writes down what it is told."""

    x, y = 400.0, 0.0

    def __init__(self):
        self.calls = []

    def __getattr__(self, name):
        return lambda *args: self.calls.append((name, *args))


def test_the_package_itself_is_only_a_docstring_so_it_loads_no_appkit():
    body = ast.parse((SOURCE.parent / "__init__.py").read_text()).body
    assert len(body) == 1 and isinstance(body[0].value, ast.Constant)


def test_no_other_test_sees_the_fake_or_a_window_bound_to_it():
    with loaded_window() as module:
        assert sys.modules["AppKit"] is module.AppKit and module.AppKit.log == []
    assert "AppKit" not in sys.modules and MODULE not in sys.modules
    assert not hasattr(deskcat.macos, "window")


def test_panel_is_borderless_see_through_floating_and_takes_no_focus(mac):
    mac.CatWindow()
    made = said(mac, "NSPanel.initWithContentRect_styleMask_backing_defer_")
    assert made == [(rect(0, 0, SIDE, SIDE), 128, 2, False)]
    settings = {
        "setOpaque_": False,
        "setBackgroundColor_": mac.AppKit.clear,
        "setHasShadow_": False,
        "setLevel_": 3,
        "setCollectionBehavior_": 1 | 16 | 64,
        "setHidesOnDeactivate_": False,
        "setCanHide_": False,
        "setBecomesKeyOnlyIfNeeded_": True,
    }
    for name, value in settings.items():
        assert said(mac, f"NSPanel.{name}") == [(value,)], name
    (view,) = said(mac, "NSPanel.setContentView_")[0]
    assert isinstance(view, mac.DeskcatView) and view.isOpaque() is False
    assert view.bounds() == rect(0, 0, SIDE, SIDE)


def test_panel_is_as_large_as_the_sprite_times_the_scale(mac):
    mac.CatWindow(size=8, scale=3)
    made = said(mac, "NSPanel.initWithContentRect_styleMask_backing_defer_")
    assert made[0][0] == rect(0, 0, 24, 24)
    assert mac.SCALE == 2


def test_nothing_is_on_screen_until_show_and_the_app_is_never_activated(mac):
    window = mac.CatWindow()
    settings = "Opaque BackgroundColor HasShadow Level CollectionBehavior HidesOnDeactivate CanHide BecomesKeyOnlyIfNeeded ContentView"
    expected = ["alloc", "initWithContentRect_styleMask_backing_defer_", *(f"set{name}_" for name in settings.split())]
    assert sorted(calls(mac, "NSPanel.")) == sorted(f"NSPanel.{name}" for name in expected)

    before = len(mac.AppKit.log)
    window.show()
    assert mac.AppKit.log[before:] == [("NSPanel.orderFrontRegardless", ())]
    assert not {"NSApp", "NSApplication", "NSRunningApplication"} & set(used_in_source()[0])


def test_move_to_counts_height_from_the_top_of_the_dock(mac):
    window = mac.CatWindow()
    window.move_to(300, 0)
    window.move_to(310.5, 120)
    mac.AppKit.screen.frame = rect(0, 40, 1440, 830)  # the Dock moved and shrank
    window.move_to(310.5, 120)
    origins = [args[0] for args in said(mac, "NSPanel.setFrameOrigin_")]
    assert origins == [Point(300, 90), Point(310.5, 210), Point(310.5, 160)]


def test_bounds_keep_the_whole_cat_on_the_visible_screen(mac):
    window = mac.CatWindow()
    left, right, top = window.bounds()
    assert (left, right, top) == (70, 70 + 1370 - SIDE, 780 - SIDE)

    world = World(window.bounds())
    for x, y in ((-1e9, -1e9), (1e9, -1e9), (-1e9, 1e9), (1e9, 1e9)):
        world.move_to(x, y)
        window.move_to(world.x, world.y)
        corner = said(mac, "NSPanel.setFrameOrigin_")[-1][0]
        assert 70 <= corner.x <= corner.x + SIDE <= 70 + 1370
        assert 90 <= corner.y <= corner.y + SIDE <= 90 + 780
    assert corner == (right, 90 + top)

    mac.AppKit.screen.frame = rect(5, 7, 40, 30)  # smaller than the cat
    assert window.bounds() == (5, 5, 0)
    World(window.bounds())


def test_show_frame_refuses_a_wrong_length(mac):
    window = mac.CatWindow()
    for wrong in (b"", frame_of(1)[:-1], frame_of(1) + b"\0"):
        with pytest.raises(ValueError, match="4096 bytes"):
            window.show_frame(wrong)
    assert said(mac, "NSView.setNeedsDisplay_") == []


def test_show_frame_redraws_for_a_new_frame_and_not_for_a_repeat(mac):
    window = mac.CatWindow()
    window.show_frame(frame_of(1))
    assert said(mac, "NSView.setNeedsDisplay_") == [(True,)]
    window.show_frame(frame_of(1))
    window.show_frame(bytearray(frame_of(1)))
    assert said(mac, "NSView.setNeedsDisplay_") == [(True,)]
    window.show_frame(frame_of(2))
    assert said(mac, "NSView.setNeedsDisplay_") == [(True,), (True,)]
    assert len(calls(mac, "NSBitmapImageRep.init")) == 2


def test_view_wipes_then_draws_the_frame_over_its_whole_area_unsmoothed(mac):
    window = mac.CatWindow()
    (view,) = said(mac, "NSPanel.setContentView_")[0]
    whole = rect(0, 0, SIDE, SIDE)

    view.drawRect_(whole)  # no frame yet: only the wipe
    assert mac.AppKit.log[-2:] == [("clear.set", ()), ("NSRectFill", (whole,))]

    window.show_frame(frame_of(7))
    (made,) = [args for name, args in mac.AppKit.log if name.startswith("NSBitmapImageRep.init")]
    assert made == (None, SIZE, SIZE, 8, 4, True, False, "NSDeviceRGBColorSpace", 2, SIZE * 4, 32)
    assert bytes(mac.AppKit.pixels) == frame_of(7)

    before = len(mac.AppKit.log)
    view.drawRect_(whole)
    assert [entry for entry in mac.AppKit.log[before:] if entry[0] != "NSColor.clearColor"] == [
        ("clear.set", ()),
        ("NSRectFill", (whole,)),
        ("NSGraphicsContext.currentContext", ()),
        ("NSGraphicsContext.setImageInterpolation_", (1,)),
        ("NSBitmapImageRep.drawInRect_", (whole,)),
    ]


def test_mouse_events_reach_the_hand_with_the_pointer_counted_from_the_ground(mac):
    window, view = made_window(mac)
    hand = Notes()
    window.set_hand(hand)
    mouse(mac, view, "mouseDown_", 400, 300)
    mouse(mac, view, "mouseDragged_", 410.5, 95)
    mac.AppKit.screen.frame = rect(0, 40, 1440, 830)  # the Dock moved and shrank
    mouse(mac, view, "mouseUp_", 410.5, 95)
    assert hand.calls == [("press", 400, 210), ("move", 410.5, 5), ("release", 410.5, 55)]
    assert view.acceptsFirstMouse_(None) is True


def test_the_mouse_does_nothing_without_a_hand_and_set_hand_none_stops_it(mac):
    window, view = made_window(mac)
    hand = Notes()
    for listening in (None, hand, None):
        window.set_hand(listening)
        for kind in ("mouseDown_", "mouseDragged_", "mouseUp_"):
            mouse(mac, view, kind, 400, 300)
    assert [name for name, *_ in hand.calls] == ["press", "move", "release"]
    assert mac.DeskcatView.hand is None  # each window's view has its own


def test_a_press_on_a_clear_pixel_of_the_frame_is_not_a_press_on_the_cat(mac):
    window = mac.CatWindow()
    (view,) = said(mac, "NSPanel.setContentView_")[0]
    hand = Notes()
    window.set_hand(hand)
    mouse(mac, view, "mouseDown_", 1, 91)  # nothing is shown yet

    # Clear but for one pixel: 3 from the left, 5 down from the top. On the
    # screen it is 2 points wide and high, and the view counts upward.
    frame = bytearray(SIZE * SIZE * 4)
    frame[(5 * SIZE + 3) * 4 + 3] = 255
    window.show_frame(frame)
    top = SIDE - 5 * 2
    for spot in ((5.9, top - 0.1), (8, top - 1), (7, top + 0.1), (7, top - 2.1), (7, 11), (-1, -1), (SIDE, SIDE)):
        mouse(mac, view, "mouseDown_", 1, 91, spot)
    assert hand.calls == []
    for number, spot in enumerate(((6, top - 2), (7.9, top - 0.1))):
        mouse(mac, view, "mouseDown_", number, 91, spot)
    assert hand.calls == [("press", 0, 1), ("press", 1, 1)]

    mouse(mac, view, "mouseUp_", 2, 91, (0, 0))  # only the press is looked at
    assert hand.calls[2:] == [("release", 2, 1)]


def test_a_right_click_on_the_cat_gets_the_menu_that_was_set_and_a_clear_pixel_gets_none(mac):
    window = mac.CatWindow()
    (view,) = said(mac, "NSPanel.setContentView_")[0]
    menu = object()  # the window only hands on what it was given

    def right_click(*spot):
        return view.menuForEvent_(types.SimpleNamespace(locationInWindow=lambda: Point(*spot)))

    window.set_menu(menu)
    assert right_click(7, 11) is None  # nothing is shown yet
    frame = bytearray(SIZE * SIZE * 4)
    frame[(5 * SIZE + 3) * 4 + 3] = 255  # one pixel, 3 from the left and 5 down
    window.show_frame(frame)
    top = SIDE - 5 * 2
    assert right_click(7, top - 1) is menu
    assert right_click(7, 11) is None and right_click(9, top - 1) is None

    window.set_menu(None)
    assert right_click(7, top - 1) is None


def test_fake_mouse_events_pick_the_cat_up_carry_it_and_drop_it_and_a_click_pokes(mac):
    window, view = made_window(mac)
    cat = Notes()
    window.set_hand(Hand(cat))
    mouse(mac, view, "mouseDown_", 420, 100)
    mouse(mac, view, "mouseDragged_", 422, 100)
    assert cat.calls == []
    mouse(mac, view, "mouseDragged_", 430, 100)  # held 30 right of and 10 above its corner
    mouse(mac, view, "mouseDragged_", 500, 300)
    mouse(mac, view, "mouseUp_", 510, 290)
    assert cat.calls == [("pick_up",), ("drag_to", 400, 0), ("drag_to", 470, 200), ("drop", 480, 190)]

    mouse(mac, view, "mouseDown_", 420, 100)
    mouse(mac, view, "mouseUp_", 421, 101)
    assert cat.calls[4:] == [("poke",)]


def test_a_dragged_window_stays_under_the_pointer_by_the_spot_it_was_taken_by(mac):
    window, view = made_window(mac)
    cat = Cat(World(window.bounds(), 400), random.Random(0))
    window.set_hand(Hand(cat))
    window.move_to(cat.x, cat.y)  # the window's corner is at 400, 90 of the screen
    mouse(mac, view, "mouseDown_", 420, 100)
    mouse(mac, view, "mouseDragged_", 420, 104)  # picked up 20 right of and 14 above the corner
    mouse(mac, view, "mouseDragged_", 700.5, 514)
    window.move_to(cat.x, cat.y)
    assert said(mac, "NSPanel.setFrameOrigin_")[-1] == (Point(680.5, 500),)

    mouse(mac, view, "mouseUp_", 20, 20)  # under the Dock and left of the screen's edge
    window.move_to(cat.x, cat.y)
    assert said(mac, "NSPanel.setFrameOrigin_")[-1] == (Point(70, 90),)
    assert not cat.held


def test_the_fake_empty_screens_list_cannot_be_mistaken_for_an_ordinary_error(mac):
    screens = mac.AppKit.NSScreen.screens()
    assert len(screens) == 2 and screens[0] is mac.AppKit.screen
    screens.attached = []
    assert len(screens) == 0 and not issubclass(pytest.fail.Exception, Exception)
    for misuse in (lambda: screens[0], lambda: screens[-1], lambda: screens[:1], lambda: list(screens), lambda: not screens):
        with pytest.raises(pytest.fail.Exception):
            misuse()


def test_with_no_screen_bounds_and_move_to_raise_oserror_and_work_again_when_it_is_back(mac):
    window = mac.CatWindow()
    usual = window.bounds()
    mac.AppKit.screens.attached = []
    before = len(calls(mac, "NSPanel."))
    with pytest.raises(OSError, match="no screen"):
        window.bounds()
    with pytest.raises(OSError, match="no screen"):
        window.move_to(300, 0)
    assert len(calls(mac, "NSPanel.")) == before  # the panel was left where it was

    mac.AppKit.screens.attached = [mac.AppKit.screen]
    assert window.bounds() == usual
    world = World(window.bounds(), 300)
    window.move_to(world.x, world.y)
    assert said(mac, "NSPanel.setFrameOrigin_") == [(Point(300, 90),)]


def test_a_mouse_event_with_no_screen_does_nothing_and_the_next_one_works(mac):
    window, view = made_window(mac)
    hand = Notes()
    window.set_hand(hand)
    mac.AppKit.screens.attached = []
    for kind in ("mouseDown_", "mouseDragged_", "mouseUp_"):
        mouse(mac, view, kind, 400, 300)
    assert hand.calls == []

    mac.AppKit.screens.attached = [mac.AppKit.screen]
    for kind in ("mouseDown_", "mouseDragged_", "mouseUp_"):
        mouse(mac, view, kind, 400, 300)
    assert hand.calls == [("press", 400, 210), ("move", 400, 210), ("release", 400, 210)]


# A fake accepts any name, so a misspelt one would pass every test above.
# This asks the real AppKit, in a child process that only looks names up:
# no window, no app.
PROBE = """
import sys
try:
    import AppKit
except ImportError:
    sys.exit(3)
names, methods = (part.split(",") for part in sys.argv[1:3])
missing = [name for name in names if not hasattr(AppKit, name)]
classes = [getattr(AppKit, name) for name in names if isinstance(getattr(AppKit, name, None), type)]
missing += [method for method in methods if not any(hasattr(cls, method) for cls in classes)]
print(",".join(missing))
"""


def missing_from_real_appkit(names, methods):
    done = subprocess.run(
        [sys.executable, "-c", PROBE, ",".join(names), ",".join(methods)],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
    )
    if done.returncode == 3:
        pytest.skip("the real AppKit is not installed here")
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


@pytest.mark.skipif(sys.platform != "darwin", reason="AppKit exists only on macOS")
def test_every_appkit_name_and_method_used_exists_in_the_real_appkit():
    names, methods, on_hand = used_in_source()
    assert {"NSPanel", "NSScreen", "NSEvent"} <= set(names)
    assert {"orderFrontRegardless", "setHidesOnDeactivate_", "setCanHide_", "drawRect_", "isOpaque"} <= set(methods)
    assert {"mouseLocation", "locationInWindow"} <= set(methods)
    assert {"mouseDown_", "mouseDragged_", "mouseUp_", "acceptsFirstMouse_"} <= set(methods)
    assert {"menuForEvent_", "setMenu_", "menu"} <= set(methods)
    assert missing_from_real_appkit(names, methods) == ""
    wrong = missing_from_real_appkit([*names, "NSPanle"], [*methods, "setHidesOnDeactivate"])
    assert wrong == "NSPanle,setHidesOnDeactivate"


# The only test that can meet the real empty screens list: with no screen
# attached the real AppKit ends the process, with nothing to catch, when the
# first entry is taken, which no fake does. A child process imports the window
# module under the real AppKit and asks for the visible frame: no window, no
# app. With a screen it gets a frame, without one it must get the OSError.
FRAME_PROBE = """
import sys
try:
    import AppKit
except ImportError:
    sys.exit(3)
from deskcat.macos import window
try:
    frame = window._visible_frame()
except OSError as error:
    print("OSError:", error)
else:
    print("frame:", frame.size.width > 0 and frame.size.height > 0)
"""


@pytest.mark.skipif(sys.platform != "darwin", reason="AppKit exists only on macOS")
def test_the_visible_frame_under_the_real_appkit_is_a_frame_or_an_oserror_never_a_dead_process():
    done = subprocess.run([sys.executable, "-B", "-c", FRAME_PROBE], cwd=PROJECT_ROOT, capture_output=True, text=True)
    if done.returncode == 3:
        pytest.skip("the real AppKit is not installed here")
    assert done.returncode == 0, f"the child ended with {done.returncode}: {done.stderr[-300:]}"
    assert done.stdout.strip() in ("frame: True", "OSError: no screen is attached, so there is nowhere to put the cat")


def test_only_the_three_calls_on_the_hand_are_left_out_of_the_appkit_check():
    assert used_in_source()[2] == ["move", "press", "release"]
    # The same names called on anything else are still asked of the real AppKit.
    names, methods, on_hand = used_in_source("self.hand.press(1)\nhand.move(2)\nself.press(3)\nAppKit.NSEvent.release()")
    assert (names, methods, on_hand) == (["NSEvent"], ["move", "press", "release"], ["press"])
