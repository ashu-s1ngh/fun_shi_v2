"""The cat's window on Windows: a small borderless tkinter window that stays
on top, with one key colour that Windows shows as see-through.

Nothing here starts a main loop or a timer, and nothing is on screen until
show(). None of this has run on a Windows PC yet.
"""

import ctypes
import tkinter

from deskcat.sprites import SIZE

SCALE = 2  # screen pixels for each sprite pixel

# The one colour Windows treats as see-through, so no palette may use it.
# Written the way _tk_colour() writes a colour: lower case, six digits.
KEY_COLOUR = "#ff00ff"

_SPI_GETWORKAREA = 0x0030


class _Rect(ctypes.Structure):
    """A rectangle as Windows fills it in: four longs, in this order."""

    _fields_ = [(edge, ctypes.c_long) for edge in ("left", "top", "right", "bottom")]


def _work_area():
    """The main screen without the taskbar. Windows counts from the top-left
    corner of the screen, y downward. Read on every call, so a taskbar that
    moves or resizes is followed."""
    area = _Rect()
    if not ctypes.windll.user32.SystemParametersInfoW(_SPI_GETWORKAREA, 0, ctypes.byref(area), 0):
        raise OSError("Windows did not say where the taskbar is")
    return area


def _tk_colour(red, green, blue, alpha):
    if alpha == 0:
        return KEY_COLOUR
    if alpha != 255:
        raise ValueError(f"a pixel must be clear or solid, not alpha {alpha}: this window has one see-through colour")
    colour = f"#{red:02x}{green:02x}{blue:02x}"
    if colour == KEY_COLOUR:
        raise ValueError(f"{KEY_COLOUR} is the see-through colour: drawn, it would be a hole in the cat")
    return colour


def _colour_rows(rgba, size):
    """What PhotoImage.put() takes: "{colour colour ...} {...} ...", top row first."""
    pixels = [_tk_colour(*rgba[at : at + 4]) for at in range(0, len(rgba), 4)]
    return " ".join("{" + " ".join(pixels[at : at + size]) + "}" for at in range(0, len(pixels), size))


def _is_clear(rgba, size, scale, x, y):
    """Whether the pixel of the shown frame under a place in the window is
    see-through. `x` and `y` are a Tk event's: screen pixels from the top-left
    corner of the window, y downward, which is how the frame's rows run too.
    No frame yet, or a place outside the picture, counts as clear."""
    if not rgba:
        return True
    column, row = x // scale, y // scale
    # Checked and not left to the index: a place left of or above the picture
    # would count from the other end and find a pixel that is not there.
    if not (0 <= column < size and 0 <= row < size):
        return True
    return rgba[(row * size + column) * 4 + 3] == 0


class CatWindow:
    """Positions are the logic's: x to the right, y the height above the
    ground, both in screen pixels, for the bottom-left corner of the cat."""

    def __init__(self, size=SIZE, scale=SCALE):
        self._size = size
        self._scale = scale
        self._side = size * scale
        self._rgba = None
        self._image = None
        root = tkinter.Tk()
        root.withdraw()  # first of all: nothing is on screen until show()
        root.overrideredirect(True)  # no border and no title bar
        root.attributes("-topmost", True)
        root.attributes("-transparentcolor", KEY_COLOUR)
        root.configure(bg=KEY_COLOUR)
        root.geometry(f"{self._side}x{self._side}")
        self._label = tkinter.Label(root, bg=KEY_COLOUR, bd=0, highlightthickness=0, padx=0, pady=0)
        self._label.pack(fill="both", expand=True)
        self._root = root

    def show(self):
        """Put the cat on screen."""
        self._root.deiconify()

    def show_frame(self, rgba):
        """Draw what sprites.to_rgba() returns. The frame already shown costs nothing."""
        wanted = self._size * self._size * 4
        if len(rgba) != wanted:
            raise ValueError(f"a frame is {wanted} bytes of RGBA, not {len(rgba)}")
        if rgba == self._rgba:
            return
        rows = _colour_rows(rgba, self._size)  # refused here, before anything changes
        picture = tkinter.PhotoImage(width=self._size, height=self._size)
        picture.put(rows)
        # Enlarged by whole pixels, so the edges stay hard.
        image = picture.zoom(self._scale)
        self._label.configure(image=image)
        # Kept here: Tk drops an image nobody holds and then shows nothing.
        self._image = image
        self._rgba = bytes(rgba)

    def move_to(self, x, y):
        """The ground is the bottom of the work area, above the taskbar.
        Windows counts y downward and places a window by its top-left corner."""
        work = _work_area()
        self._root.geometry(f"+{round(x)}+{round(work.bottom - y - self._side)}")

    def bounds(self):
        """(left, right, top) for World: the positions that keep the whole cat
        inside the work area."""
        work = _work_area()
        right = max(work.left, work.right - self._side)
        top = max(0, work.bottom - work.top - self._side)
        return (work.left, right, top)


def tk_root(window):
    """The Tk root of a CatWindow, for the app: Tk's timers and its main loop
    hang on it. A function and not a method of the window: the macOS window
    has nothing like it, and the two keep the same public methods."""
    return window._root
