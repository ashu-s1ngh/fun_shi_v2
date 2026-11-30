"""What the cat's menu holds and what each entry does.

Written once for every system: a window layer builds its own menu from
`Menu.entries`, in that order, shows the tick of an entry that has one, and
hands the key of the chosen entry to `Menu.choose`.

`ENTRIES` are the ones every menu has. Two more come and go with what the
menu was made round: "Laser dot" for a loop that can chase, which sends the
cat after the dot and stops it again, and "Start at login" for a window layer
that has such a switch.
"""

from typing import NamedTuple


class Entry(NamedTuple):
    key: str  # never changes; what a window layer hands back to choose()
    title: str  # what the user reads
    enabled: bool = True  # False is shown greyed out and cannot be chosen
    checked: bool | None = None  # None has no tick; True and False are a switch, on or off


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

# Where "Laser dot" goes: right after Sleep, with the other things the cat is sent to do.
_AFTER_SLEEP = [entry.key for entry in ENTRIES].index("sleep") + 1


class Menu:
    """`ask_name(current_name)` asks the user and gives back the text typed,
    or None when the user cancels. `end()` ends the app; saving on the way out
    is the window layer's job, as on every other way out.

    `loop` is the cat's loop. One that can chase (`can_chase`) gets the entry
    "Laser dot", ticked while its cat is in a chase (`chasing`), and choosing
    it turns the chase over (`chase(on)`); one that cannot has no such entry.
    Every loop knows the first word, so it is asked as it is: a thing handed
    in that does not know it is a mistake, and raises.

    `login` is the switch for starting the cat at login, from a window layer
    that has one: `starts()` says whether the cat starts at login now,
    `available()` whether the switch can be turned at all, and `set(on)`
    turns it on or off. A menu given none has no such entry."""

    def __init__(self, loop, ask_name, end, login=None):
        self._loop = loop
        self._ask_name = ask_name
        self._end = end
        self._login = login

    def _without_switch(self):
        """The entries that do not need the login switch: the fixed ones and,
        for a loop that can chase, "Laser dot". One place for both `entries`
        and `choose`, so what is shown and what can be chosen are the same.
        """
        if not self._loop.can_chase:
            return ENTRIES
        # Asked now and not kept: a chase ends by itself after its minute.
        # Made plain True or False: None would be an entry with no tick.
        laser = Entry("laser", "Laser dot", checked=bool(self._loop.chasing))
        return (*ENTRIES[:_AFTER_SLEEP], laser, *ENTRIES[_AFTER_SLEEP:])

    @property
    def entries(self):
        """The entries to show, in order. Read each time the menu opens: an
        entry may depend on what the cat is doing.

        For a loop that can chase, "Laser dot" stands right after Sleep:
        ticked while the cat is in a chase, and never greyed out, since what a
        busy cat ignores is the cat's own rule. Whether the loop can chase and
        whether its cat does are asked on every read and nothing is
        remembered; a loop that cannot chase is not asked the second.

        With a `login`, "Start at login" stands before Quit: ticked when the
        cat starts at login, greyed out when the switch cannot be turned. Both
        are asked on every read and nothing is remembered, since the user can
        switch it off outside the cat too. An error from the switch comes out
        of here as it is.
        """
        entries = self._without_switch()
        if self._login is None:
            return entries
        # Made plain True or False: an answer of None would be an entry with no tick.
        switch = Entry(
            "login",
            "Start at login",
            enabled=bool(self._login.available()),
            checked=bool(self._login.starts()),
        )
        return (*entries[:-1], switch, entries[-1])

    def choose(self, key, clock):
        """Do the entry with this key. `clock()` gives the local date and time.

        The clock, not a time: a new name is saved with the time at which the
        user had typed it, not the time at which the menu was opened. It is
        read only when a save needs it.

        An entry that is not enabled does nothing. A key that no entry has is
        a mistake in the window layer and raises ValueError. Sleep and Laser
        dot push the cat to the window, so an OSError from a window with no
        screen comes out of here; catching it is the caller's job (the driver
        does), as after a mouse event. Before the loop has started only Quit
        and Start at login do anything.

        Laser dot turns the chase over: the loop is told the other way than
        the entry shows, which it was asked for just now, at the choice, and
        not when the menu opened. The loop shows the cat itself, so nothing is
        drawn from here; a chase is not in the save file, so nothing is saved
        and the clock is not read. What the cat ignores stays ignored: a cat
        that is held, falls, lands or is in the pounce of its win is not
        sent, and the next read of the entries shows no tick.

        Start at login asks the switch for the other way than the entry shows.
        What came of it is not looked at: the next read of the entries asks
        the switch again. Nothing is saved for it, and an error from the
        switch comes out of here. The switch is asked only for its own entry,
        never for another.
        """
        # Quit must not wait on the switch, so only "login" is looked up in
        # the entries that ask it; the others are the ones the menu has
        # without it, "Laser dot" among them.
        entries = self._without_switch() if self._login is not None and key != "login" else self.entries
        entry = next((entry for entry in entries if entry.key == key), None)
        if entry is None:
            raise ValueError(f"the menu has no entry {key!r}")
        if not entry.enabled:
            return
        if key == "quit":
            self._end()
        elif key == "login":
            # The switch lives outside the cat, so it turns before a start too.
            self._login.set(not entry.checked)
        elif self._loop.cat is None:
            return
        elif key == "sleep":
            # Ignored by the cat itself while it is held, falling, landing or
            # in the pounce of its win.
            self._loop.cat.nap()
            self._loop.refresh()
        elif key == "laser":
            # The other way than the entry just looked up shows. The loop
            # shows the cat at once itself.
            self._loop.chase(not entry.checked)
        elif key == "settings":
            name = self._ask_name(self._loop.name)
            if name is not None:
                # A name the rule refuses is left as it was.
                self._loop.rename(name, clock())
