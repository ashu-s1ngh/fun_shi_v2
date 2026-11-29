"""What the cat's menu holds and what each entry does.

Written once for every system: a window layer builds its own menu from
`Menu.entries`, in that order, and hands the key of the chosen entry to
`Menu.choose`.
"""

from typing import NamedTuple


class Entry(NamedTuple):
    key: str  # never changes; what a window layer hands back to choose()
    title: str  # what the user reads
    enabled: bool = True  # False is shown greyed out and cannot be chosen


# The spec's order. Feed and Play are greyed out until they exist.
ENTRIES = (
    Entry("feed", "Feed", enabled=False),
    Entry("play", "Play", enabled=False),
    Entry("sleep", "Sleep"),
    # Settings holds the name and nothing else so far, so the title says what
    # the entry does. The dots are the usual sign that a question follows.
    Entry("settings", "Name..."),
    Entry("quit", "Quit"),
)


class Menu:
    """`ask_name(current_name)` asks the user and gives back the text typed,
    or None when the user cancels. `end()` ends the app; saving on the way out
    is the window layer's job, as on every other way out."""

    def __init__(self, loop, ask_name, end):
        self._loop = loop
        self._ask_name = ask_name
        self._end = end

    @property
    def entries(self):
        """The entries to show, in order. Read each time the menu opens: a
        later entry may depend on what the cat is doing."""
        return ENTRIES

    def choose(self, key, clock):
        """Do the entry with this key. `clock()` gives the local date and time.

        The clock, not a time: a new name is saved with the time at which the
        user had typed it, not the time at which the menu was opened. It is
        read only when a save needs it.

        An entry that is not enabled does nothing. A key that no entry has is
        a mistake in the window layer and raises ValueError. Sleep pushes the
        cat to the window, so an OSError from a window with no screen comes
        out of here; catching it is the caller's job (the driver does), as
        after a mouse event. Before the loop has started only Quit does anything.
        """
        entry = next((entry for entry in self.entries if entry.key == key), None)
        if entry is None:
            raise ValueError(f"the menu has no entry {key!r}")
        if not entry.enabled:
            return
        if key == "quit":
            self._end()
        elif self._loop.cat is None:
            return
        elif key == "sleep":
            # Ignored by the cat itself while it is held, falling or landing.
            self._loop.cat.nap()
            self._loop.refresh()
        elif key == "settings":
            name = self._ask_name(self._loop.name)
            if name is not None:
                # A name the rule refuses is left as it was.
                self._loop.rename(name, clock())
