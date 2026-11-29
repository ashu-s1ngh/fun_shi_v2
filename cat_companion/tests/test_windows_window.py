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

import deskcat.windows
from deskcat.sprites import ANIMATIONS, ORANGE_TABBY, SIZE, mirror, to_rgba
from deskcat.world import World

from .conftest import PROJECT_ROOT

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

    class Tk(Widget):
        pass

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

    fake.Tk, fake.Label, fake.PhotoImage = Tk, Label, PhotoImage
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


def test_the_app_reaches_the_tk_root_through_a_function_of_the_module_not_a_method(win):
    window = win.CatWindow()
    before = len(win.tkinter.log)
    assert win.tk_root(window) is win.tkinter.tk
    assert len(win.tkinter.log) == before  # asking for it does nothing to the window
    assert not hasattr(win.CatWindow, "tk_root")


def public_methods(source):
    """{name: arguments} of CatWindow, read from the source without importing it."""
    (cat_window,) = [node for node in ast.parse(source.read_text()).body if getattr(node, "name", "") == "CatWindow"]
    methods = [part for part in cat_window.body if isinstance(part, ast.FunctionDef)]
    return {m.name: ast.unparse(m.args) for m in methods if m.name == "__init__" or not m.name.startswith("_")}


def test_same_public_methods_as_the_macos_window():
    # On the macOS window only, until the Windows mouse and menu are written.
    # Item W3 adds them to deskcat/windows/window.py and must empty this set:
    # a name listed here that the Windows window has fails the test.
    WAITING_FOR_W3 = {"set_hand", "set_menu"}

    windows, mac = public_methods(SOURCE), public_methods(MAC_SOURCE)
    assert WAITING_FOR_W3 <= mac.keys() - windows.keys()
    assert windows == {name: args for name, args in mac.items() if name not in WAITING_FOR_W3}
    assert sorted(windows) == ["__init__", "bounds", "move_to", "show", "show_frame"]


def used_in_source():
    """(tkinter classes made, methods called on them) in window.py."""
    classes, methods = set(), set()
    for node in ast.walk(ast.parse(SOURCE.read_text())):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)):
            continue
        owner = node.func.value
        if isinstance(owner, ast.Name) and owner.id == "tkinter":
            classes.add(node.func.attr)
        elif not isinstance(owner, ast.Constant) and "ctypes" not in ast.unparse(owner):
            methods.add(node.func.attr)
    return sorted(classes), sorted(methods)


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
    classes, methods = used_in_source()
    assert classes == ["Label", "PhotoImage", "Tk"]
    assert {"withdraw", "overrideredirect", "attributes", "deiconify", "geometry", "put", "zoom"} <= set(methods)
    assert missing_from_real_tkinter(classes, methods) == ""
    wrong = missing_from_real_tkinter([*classes, "Lable"], [*methods, "overrideredirekt"])
    assert wrong == "Lable,overrideredirekt"
