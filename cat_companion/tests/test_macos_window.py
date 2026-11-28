import ast
import contextlib
import importlib
import subprocess
import sys
import types
from collections import namedtuple

import pytest

import deskcat.macos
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

    fake.NSView = NSView
    fake.NSPanel = Recorder(log, "NSPanel")
    fake.NSGraphicsContext = Recorder(log, "NSGraphicsContext")
    fake.pixels = bytearray()
    fake.NSBitmapImageRep = Recorder(log, "NSBitmapImageRep", bitmapData=fake.pixels)
    fake.clear = Recorder(log, "clear")
    fake.NSColor = Recorder(log, "NSColor", clearColor=fake.clear)
    # The second screen is where the user is typing; the cat must not go there.
    fake.screen = Screen(VISIBLE)
    fake.NSScreen = Recorder(log, "NSScreen", screens=[fake.screen, Screen(rect(1440, 0, 800, 600))])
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


def used_in_source():
    """(AppKit.<name> names, method names called or overridden) in window.py."""
    names, methods = set(), set()
    for node in ast.walk(ast.parse(SOURCE.read_text())):
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "AppKit":
            names.add(node.attr)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            methods.add(node.func.attr)
        elif isinstance(node, ast.ClassDef) and node.bases:
            methods |= {part.name for part in node.body if isinstance(part, ast.FunctionDef)}
    return sorted(names), sorted(m for m in methods - names if not m.startswith("_"))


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
    settings = "Opaque BackgroundColor HasShadow Level CollectionBehavior HidesOnDeactivate BecomesKeyOnlyIfNeeded ContentView"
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
    names, methods = used_in_source()
    assert {"NSPanel", "NSScreen"} <= set(names)
    assert {"orderFrontRegardless", "setHidesOnDeactivate_", "drawRect_", "isOpaque"} <= set(methods)
    assert missing_from_real_appkit(names, methods) == ""
    wrong = missing_from_real_appkit([*names, "NSPanle"], [*methods, "setHidesOnDeactivate"])
    assert wrong == "NSPanle,setHidesOnDeactivate"
