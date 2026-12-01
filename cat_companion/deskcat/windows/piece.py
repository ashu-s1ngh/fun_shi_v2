"""A piece of furniture on Windows: a small borderless window of its own that
stays on top, as large as the cat's, with a label in it that holds the
piece's picture. The window is in the key colour, which Windows shows as
see-through, so only the picture is to be seen.

A piece is a window of its own and not a part of the cat's: the cat's window
is only as large as the cat and goes where the cat goes, and a bed stays
where it stands while the cat walks to it and away. And it is a window, as
the laser dot is, and not something drawn on the desktop: a window goes with
the cat, and nothing is left behind after a crash.

Here the window is made, with nothing on screen and no picture in it,
show_frame() puts a picture in its label, move_to() puts the window at a
place on the ground and show() brings it on screen, and that is all. Nothing
takes the window off the screen again yet, nothing hands it a picture or a
place or shows it yet, and the app, app.py, makes none yet. None of this has
run on a Windows PC yet.
"""

import tkinter

# The cat's own see-through colour and the cat's own size: a piece is a
# picture as the cat is, of as many pixels, and each of them as large. And
# the cat's own way of writing a picture down for Tk: one place knows what
# put() takes. And the cat's own ground: one place asks Windows where the
# taskbar is.
from deskcat.windows.window import KEY_COLOUR, SCALE, SIZE, _colour_rows, _work_area


class PieceWindow:
    """`root` is the cat's Tk root: the piece's window hangs on it. A second
    Tk would be a second program inside this one, so none is made.

    The window is always as large as the cat's, so no size is handed in: a
    piece is drawn as the cat is. It is made hidden and with no picture, and
    the root is asked nothing. show_frame() puts a picture in the label and
    move_to() puts the window at a place on the ground; the window stays
    hidden through both, until show() brings it on screen."""

    def __init__(self, root):
        side = SIZE * SCALE  # the side of the cat's window
        window = tkinter.Toplevel(root)
        window.withdraw()  # first of all: nothing is on screen
        window.overrideredirect(True)  # no border and no title bar
        window.attributes("-topmost", True)
        window.attributes("-transparentcolor", KEY_COLOUR)
        window.configure(bg=KEY_COLOUR)
        window.geometry(f"{side}x{side}")
        # As the cat's label is made: no border, no highlight and no padding,
        # each of which would be a frame round the picture and push it down
        # and to the right. With no picture in it yet the label is all key
        # colour, which is believed to be seen through as the window is:
        # from memory, not seen on a PC.
        label = tkinter.Label(window, bg=KEY_COLOUR, bd=0, highlightthickness=0, padx=0, pady=0)
        label.pack(fill="both", expand=True)
        self._window = window
        self._label = label
        self._side = side
        self._image = None  # no picture yet
        self._rgba = None  # and no frame it was made of

    def show(self):
        """Put the piece on screen, as it was made or last set: the picture
        and the place are kept.

        Only the piece's own window is asked, never the root: the root is the
        cat's window, which may be away behind a full-screen app at this very
        moment and is to stay away. Nothing is remembered, so a piece that is
        shown already is asked of Tk again, which changes nothing."""
        self._window.deiconify()

    def show_frame(self, rgba):
        """Put what sprites.to_rgba() returns in the label, as the cat's window
        draws a frame. The window is not shown by it.

        A frame of another length than the cat's is refused with a
        ValueError before anything is asked of Tk: drawn, it would be a
        skewed or cut picture.

        The frame already in the label costs nothing: no picture is made of
        it again and Tk is asked nothing. It is the bytes that count and not
        the object they are in."""
        wanted = SIZE * SIZE * 4
        if len(rgba) != wanted:
            raise ValueError(f"a frame is {wanted} bytes of RGBA, not {len(rgba)}")
        if rgba == self._rgba:
            return
        rows = _colour_rows(rgba, SIZE)
        picture = tkinter.PhotoImage(width=SIZE, height=SIZE)
        picture.put(rows)
        # Enlarged by whole pixels, so the edges stay hard.
        image = picture.zoom(SCALE)
        self._label.configure(image=image)
        # Kept here: Tk drops an image nobody holds and then shows nothing.
        self._image = image
        # A copy of its own: a bytearray the caller changes afterwards is a
        # new frame. And last: a frame that was refused is never remembered.
        self._rgba = bytes(rgba)

    def move_to(self, x):
        """Put the window where the piece stands. `x` is the logic's: screen
        pixels to the right, for the left corner of the piece. No height is
        handed in: a piece stands on the ground only, which is the bottom of
        the work area, above the taskbar. Windows counts y downward and
        places a window by its top-left corner.

        The work area is read on every call, so a taskbar that moved or
        resized is followed. A Windows that gives none is an OSError, and
        the window is not moved. The window is not shown by it."""
        work = _work_area()
        self._window.geometry(f"+{round(x)}+{round(work.bottom - self._side)}")
