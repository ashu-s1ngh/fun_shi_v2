"""The cat's menu on Windows: the menu for the right click on the cat, and
the small window that asks for the cat's name.

What the menu holds and does is not decided here: the entries come from the
driver, and the key of a chosen one goes back to it. Where the menu opens is
not decided here either: the window says where the click was, to popup().
An entry that is a switch is drawn with its tick, the one Windows draws in
every menu. None of this has run on a Windows PC yet.
"""

import contextlib
import functools
import tkinter
import traceback
from tkinter import simpledialog

from deskcat.store import NAME_LIMIT, clean_name

# Held while the name window is open: a second one on top of the first helps
# nobody. Tk's window is believed to keep the mouse to itself while it is
# open, which would keep the menu shut; this holds whether it does or not.
_asking = False


class CatMenu:
    """`driver` is anything with `entries` and `choose(key)`; `root` is the Tk
    root the menu hangs on. `menu` is the Tk menu; `ticks` are the Tk
    variables of the switches it holds now, top first."""

    def __init__(self, driver, root):
        self._driver = driver
        self._root = root
        # Kept for as long as the items stand: Tk shows a switch's tick from
        # its variable, and one that Python throws away takes the tick with it.
        self.ticks = []
        # Without tearoff=0 Tk puts a dashed line first, which tears the menu
        # off into a window of its own.
        self.menu = tkinter.Menu(root, tearoff=0)
        self.fill()

    def fill(self):
        """Read the entries again: what the menu holds may change with what
        the cat is doing. An entry that is a switch (its `checked` is True or
        False) is drawn with its tick, on or off; greyed out it still shows
        it. Entries that cannot be read leave the menu as it was, and the
        error comes out of here."""
        # All of them first, and all that is taken from each one, the
        # switches' variables too: only this can fail, and nothing has been
        # changed yet.
        items = [
            (
                {
                    "label": entry.title,
                    "state": "normal" if entry.enabled else "disabled",
                    # Its own key, held now: a function that looked `entry` up
                    # when chosen would send the last entry's key for every item.
                    "command": functools.partial(self._driver.choose, entry.key),
                },
                # None and not "not checked": a switch that is off is a switch too.
                None if entry.checked is None else tkinter.BooleanVar(master=self._root, value=entry.checked),
            )
            for entry in self._driver.entries
        ]
        self.menu.delete(0, "end")
        # The old items are gone, so their variables can go: only the new ones are kept.
        self.ticks = [tick for _, tick in items if tick is not None]
        for item, tick in items:
            if tick is None:
                self.menu.add_command(**item)
            else:
                # Tk turns the variable over by itself at the click. That is
                # let be: the menu is shut by then, and it is filled again
                # from the entries each time it opens.
                self.menu.add_checkbutton(**item, variable=tick, onvalue=True, offvalue=False)

    def popup(self, x, y):
        """Show the menu at (x, y) on the screen, as Tk counts: from the top
        left corner. An error from Tk comes out of here."""
        # Just before it opens, there being this one way in. Entries that
        # cannot be read are shown as an error, and the menu opens as it was:
        # that is still a good menu. Whatever goes wrong while the error is
        # shown (a log that cannot be written) stays in here too.
        try:
            self.fill()
        except Exception:
            with contextlib.suppress(Exception):
                traceback.print_exc()
        try:
            self.menu.tk_popup(x, y)
        finally:
            # An open menu takes hold of the mouse, and one that failed half
            # open may keep it: this lets go whichever way it went.
            self.menu.grab_release()


def ask_name(root, current):
    """Ask what the cat is called, in a small window of Tk's own over `root`,
    with one text field that already holds the name it has. The text typed,
    or None for Cancel.

    A name the store's rule refuses (empty, or too long) gets a beep and the
    window again, with what was typed still in it. So the name that comes
    back is one that will be kept.

    Asked again while the window is open, it gives None at once.
    """
    global _asking
    if _asking:
        return None
    _asking = True
    try:
        text = current or ""
        while True:
            text = simpledialog.askstring(
                "Name", f"What is the cat called? (1 to {NAME_LIMIT} characters)", initialvalue=text, parent=root
            )
            if text is None or clean_name(text) is not None:
                return text
            root.bell()
    finally:
        _asking = False
