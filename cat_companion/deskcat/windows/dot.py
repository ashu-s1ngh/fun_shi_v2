"""The laser dot on Windows: a small borderless window of its own that stays
on top, with one red disc in it. Around the disc is the key colour, which
Windows shows as see-through, so only the disc is seen.

The dot is what the cat runs after. It is a window and not the system's
pointer made red: a pointer that was changed would stay changed after a
crash, and a window goes with the cat.

Here the window is made, with nothing on screen, and can be shown, hidden
and put at a place. Nothing has it follow the pointer yet, and nothing makes
a dot yet. None of this has run on a Windows PC yet.
"""

import tkinter

# The cat's own see-through colour: one key colour for the whole cat.
from deskcat.windows.window import KEY_COLOUR

# Screen pixels across the dot, and so the side of its window. A guess: not
# yet seen on a PC next to the cat and the pointer.
DOT_SIDE = 14

# The red of the disc, written the way the key colour is: lower case, six
# digits. A guess too, until it is seen on a PC.
DOT_COLOUR = "#ff1a1a"


class Dot:
    """`root` is the cat's Tk root: the dot's window hangs on it. A second Tk
    would be a second program inside this one, so none is made."""

    def __init__(self, root):
        window = tkinter.Toplevel(root)
        window.withdraw()  # first of all: nothing is on screen
        window.overrideredirect(True)  # no border and no title bar
        window.attributes("-topmost", True)
        window.attributes("-transparentcolor", KEY_COLOUR)
        window.configure(bg=KEY_COLOUR)
        window.geometry(f"{DOT_SIDE}x{DOT_SIDE}")
        # No border and no highlight: either one is a frame round the canvas,
        # which would be seen, and would push the disc down and to the right.
        canvas = tkinter.Canvas(window, width=DOT_SIDE, height=DOT_SIDE, bg=KEY_COLOUR, bd=0, highlightthickness=0)
        canvas.pack(fill="both", expand=True)
        # The pixels of the canvas are numbered 0 to DOT_SIDE - 1, and the
        # outline, one pixel wide, is drawn on the pixels of the two corners
        # themselves: from the first pixel to the last the circle is DOT_SIDE
        # across and fills the square. With DOT_SIDE as the far corner its
        # right and lower edge would be one pixel outside and cut off. The
        # outline is in the disc's colour, so it is part of the disc. All of
        # this is from memory: whether the circle is whole and round at this
        # size, only a PC can show.
        last = DOT_SIDE - 1
        canvas.create_oval(0, 0, last, last, fill=DOT_COLOUR, outline=DOT_COLOUR)
        self._window = window
        self._canvas = canvas

    def show(self):
        """Put the dot on screen, as it was made or last seen: the size, the
        place and the disc are kept.

        Only the dot's own window is asked, never the root: the root is the
        cat's window, which may be away behind a full-screen app at this very
        moment and is to stay away. Nothing is remembered, so a dot that is
        shown already is asked of Tk again, which changes nothing."""
        self._window.deiconify()

    def hide(self):
        """Take the dot off the screen. show() brings it back as it was. Only
        the dot's own window is asked, as in show(). Hiding one that is
        hidden already, or was never shown, changes nothing."""
        self._window.withdraw()

    def move_to(self, x, y):
        """Put the dot at a place on the screen, counted as Tk counts: screen
        pixels from the top-left corner of the screen, y downward, which is
        how Tk says where the pointer is. Not the logic's coordinates: the
        dot has nothing to do with the ground, so no work area is asked and
        none can be missing.

        The window's lower right corner comes to the place, so the disc
        stands up-left of it. The window's last pixel is the one up-left of
        the place's own, and the place's own pixel, where the tip of the
        pointer is, is outside the window: a click there goes to what the
        user aims at and not to the dot.

        Only the place is set. The dot is not shown by it, and the root is
        never asked."""
        # Rounded first, as the cat's place is, and then the side taken off:
        # Tk takes whole pixels.
        left, top = round(x) - DOT_SIDE, round(y) - DOT_SIDE
        # The place only, with no size in it. One left of or above the screen
        # is written with its minus after the plus, "+-14+-14" for the
        # screen's own corner, which is believed to be how Tk takes a place
        # below zero: from memory. A place set while the dot is hidden is
        # believed to be kept until it is shown, as the cat's is: not seen on
        # a PC.
        self._window.geometry(f"+{left}+{top}")
