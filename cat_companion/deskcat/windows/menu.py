"""The cat's menu on Windows: the menu for the right click on the cat.

What the menu holds and does is not decided here: the entries come from the
driver, and the key of a chosen one goes back to it. Nothing here shows the
menu. None of this has run on a Windows PC yet.
"""

import functools
import tkinter


class CatMenu:
    """`driver` is anything with `entries` and `choose(key)`; `root` is the Tk
    root the menu hangs on. `menu` is the Tk menu."""

    def __init__(self, driver, root):
        self._driver = driver
        # Without tearoff=0 Tk puts a dashed line first, which tears the menu
        # off into a window of its own.
        self.menu = tkinter.Menu(root, tearoff=0)
        self.fill()

    def fill(self):
        """Read the entries again: what the menu holds may change with what
        the cat is doing. Entries that cannot be read leave the menu as it
        was, and the error comes out of here."""
        # All of them first, and all that is taken from each one: only this
        # can fail, and nothing has been changed yet.
        items = [
            {
                "label": entry.title,
                "state": "normal" if entry.enabled else "disabled",
                # Its own key, held now: a function that looked `entry` up
                # when chosen would send the last entry's key for every item.
                "command": functools.partial(self._driver.choose, entry.key),
            }
            for entry in self._driver.entries
        ]
        self.menu.delete(0, "end")
        for item in items:
            self.menu.add_command(**item)
