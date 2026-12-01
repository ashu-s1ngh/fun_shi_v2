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


def _pointer(event):
    """Where the pointer of a Tk mouse event is, in the logic's coordinates:
    move_to backwards.

    Read from the event and not asked of the screen: its x_root and y_root
    count from the top-left corner of the screen, y downward, so they stay
    right while the window itself moves during a drag.

    None when Windows gives no work area. Never raises for that: this runs
    inside the callbacks Tk calls.
    """
    try:
        ground = _work_area().bottom
    except OSError:
        return None
    return (event.x_root, ground - event.y_root)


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
        self._hand = None
        self._menu = None
        root = tkinter.Tk()
        root.withdraw()  # first of all: nothing is on screen until show()
        root.overrideredirect(True)  # no border and no title bar
        root.attributes("-topmost", True)
        root.attributes("-transparentcolor", KEY_COLOUR)
        root.configure(bg=KEY_COLOUR)
        root.geometry(f"{self._side}x{self._side}")
        self._label = tkinter.Label(root, bg=KEY_COLOUR, bd=0, highlightthickness=0, padx=0, pady=0)
        self._label.pack(fill="both", expand=True)
        # Bound once, here and not in set_hand or set_menu: a hand handed in
        # twice would be told everything twice, and a menu would open twice.
        self._label.bind("<ButtonPress-1>", self._press)
        self._label.bind("<B1-Motion>", self._move)
        self._label.bind("<ButtonRelease-1>", self._release)
        self._label.bind("<Button-3>", self._right_click)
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

    def set_hand(self, hand):
        """Send the left mouse button to anything with press(x, y), move(x, y)
        and release(x, y): the pointer's position, in the same coordinates as
        move_to. None stops it."""
        self._hand = hand

    def set_menu(self, menu):
        """Open anything with popup(x, y) at a right click on the cat: where
        the click was on the screen, counted as Tk does, from the top-left
        corner. None stops it."""
        self._menu = menu

    def _press(self, event):
        # Windows is believed to pass clicks on the see-through colour to
        # whatever is underneath by itself. If one arrives anyway it is not on
        # the cat. The label fills the window, so the event's place in the
        # label is its place in the picture.
        if self._hand is None or _is_clear(self._rgba, self._size, self._scale, event.x, event.y):
            return
        spot = _pointer(event)
        if spot is not None:
            self._hand.press(*spot)

    def _move(self, event):
        # Anywhere, on the cat or not: the pointer leaves the cat during a
        # drag. The hand itself ignores a move that no press came before.
        spot = _pointer(event) if self._hand is not None else None
        if spot is not None:
            self._hand.move(*spot)

    def _release(self, event):
        # One lost while Windows gives no work area leaves the cat held; the
        # hand drops it on the next release.
        spot = _pointer(event) if self._hand is not None else None
        if spot is not None:
            self._hand.release(*spot)

    def _right_click(self, event):
        # Only on the cat, as with the left button. The place is passed on as
        # the event gives it: Tk's menu counts the way Tk's events do, so no
        # work area is asked and none can be missing.
        if self._menu is None or _is_clear(self._rgba, self._size, self._scale, event.x, event.y):
            return
        self._menu.popup(event.x_root, event.y_root)


def tk_root(window):
    """The Tk root of a CatWindow, for the app: Tk's timers and its main loop
    hang on it. A function and not a method of the window: the macOS window
    has nothing like it, and the two keep the same public methods."""
    return window._root


def hide(window):
    """Take a CatWindow off the screen, for the app: no cat over a video, a
    game or a presentation. show() brings it back as it was: the frame, the
    place, the hand and the menu are kept, and all of them can be set while it
    is away. Hiding one that is hidden already, or was never shown, changes
    nothing. A function and not a method of the window, for the reason tk_root
    is one."""
    window._root.withdraw()


def pointer(window):
    """Where the mouse pointer is now, wherever it is on the screen, in the
    logic's coordinates, as _pointer() gives a mouse event's. For the chase:
    a cat that runs after the laser dot asks on every tick, and Tk tells of
    the mouse only while it is on the cat's own window.

    The pointer's own place: nothing is taken off for the size of the cat.
    Tk is asked once, for both numbers of one moment, and nothing is done to
    the window.

    None when Windows gives no work area, when Tk cannot say (a window that
    is gone) and when the pointer is not on this screen. Never raises for
    those: this is to run inside the tick, where an error ends the cat.

    A function and not a method of the window, for the reason tk_root is
    one. Only pointer_x() calls it yet, and it has not run on a Windows PC.
    """
    try:
        ground = _work_area().bottom
        x, y = window._root.winfo_pointerxy()
    except (OSError, tkinter.TclError):
        return None
    # Tk's answer for a pointer that is not on this screen is -1 for both:
    # from memory, not seen on a PC. Only one of them at -1 is a real place,
    # one pixel left of the screen or above it, and is given.
    if (x, y) == (-1, -1):
        return None
    return (x, ground - y)


def pointer_x(window):
    """Where the dot is, as an x for the cat: the place of the cat's left
    corner when it stands at the dot. For the loop, which takes something to
    call with nothing that says this.

    pointer() is asked once, and half the side of the cat's window is taken
    off the pointer's x: the cat's x is its left corner, so a cat that
    stands there has its middle under the dot. How high the pointer is, is
    dropped: the cat runs along the ground.

    Not rounded and not brought inside the ground: the cat does both itself.

    None whenever pointer() says None, and it raises for nothing that
    pointer() does not raise for: this is to run inside the tick.

    A function and not a method of the window, for the reason tk_root is
    one. The app hands it to the loop, which calls it once on each tick
    of a cat that chases, and it has not run on a Windows PC.
    """
    place = pointer(window)
    if place is None:
        return None
    return place[0] - window._side / 2
