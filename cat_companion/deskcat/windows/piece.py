"""A piece of furniture on Windows: a small borderless window of its own that
stays on top, as large as the cat's, with a label in it that is to hold the
piece's picture. The window is in the key colour, which Windows shows as
see-through, so only the picture is to be seen.

A piece is a window of its own and not a part of the cat's: the cat's window
is only as large as the cat and goes where the cat goes, and a bed stays
where it stands while the cat walks to it and away. And it is a window, as
the laser dot is, and not something drawn on the desktop: a window goes with
the cat, and nothing is left behind after a crash.

Here the window is made, with nothing on screen and no picture in it, and
that is all. Nothing shows it, puts it at a place or draws in it yet, and
the app, app.py, makes none yet. None of this has run on a Windows PC yet.
"""

import tkinter

# The cat's own see-through colour and the cat's own size: a piece is a
# picture as the cat is, of as many pixels, and each of them as large.
from deskcat.windows.window import KEY_COLOUR, SCALE, SIZE


class PieceWindow:
    """`root` is the cat's Tk root: the piece's window hangs on it. A second
    Tk would be a second program inside this one, so none is made.

    The window is always as large as the cat's, so no size is handed in: a
    piece is drawn as the cat is. It is made hidden, and the root is asked
    nothing."""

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
