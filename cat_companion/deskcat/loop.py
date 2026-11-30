"""Running the cat: everything that is not tied to one operating system.

A window layer adds only a timer on top. It calls start(now) once, tick(now)
at the rate the loop asks for, refresh() after a mouse event, screen_changed()
when the screen does and quit(now) at the end. `now` is always the local date
and time, handed in: nothing here reads the clock.
"""

import random
from datetime import timedelta

from deskcat import store
from deskcat.cat import Cat
from deskcat.personality import Personality
from deskcat.sprites import ORANGE_TABBY, to_rgba
from deskcat.world import World

# Ticks a second. Every animation speed in sprites.py divides the first, and a
# sleeping cat changes frame once a second.
AWAKE_RATE = 10
ASLEEP_RATE = 1

SAVE_SECONDS = 60

# The longest gap between two ticks, in seconds, that is still played as one
# step. A slow tick is 1 s; anything longer than this is the computer asleep,
# an open menu or a stalled app, and the cat stood still on screen meanwhile.
LONGEST_TICK = 2.0


def _rolled(rng):
    """A personality for a cat that has none, from a generator of its own.

    Its seed is one number from a twin of the loop's generator, so the same
    seed still gives the same cat, while the loop's own generator is not moved:
    every draw after the roll is what it was before there were traits, and the
    traits are not the very numbers the cat's first idle is drawn from.
    """
    twin = random.Random()
    twin.setstate(rng.getstate())
    return Personality.roll(random.Random(twin.getrandbits(64)))


class Loop:
    """`window` is anything with show(), show_frame(rgba), move_to(x, y) and
    bounds() -> (left, right, top). A loop runs once: before start() and after
    quit() every call does nothing, and so does a second start() or quit()."""

    def __init__(self, window, path, rng):
        self._window = window
        self._path = path
        self._rng = rng
        self._cat = None
        self._running = False
        self._save_error = None
        self._screen_error = None

    @property
    def cat(self):
        """The cat, for the hand that picks it up; None before start()."""
        return self._cat

    @property
    def name(self):
        """The cat's name; None before start(), when no file has been read."""
        return self._state.name if self._cat is not None else None

    @property
    def rate(self):
        """Ticks a second the timer should run at. Ask again after a mouse
        event: a poke or a pick-up wakes the cat between two ticks."""
        asleep = self._cat is not None and self._cat.asleep
        return ASLEEP_RATE if asleep else AWAKE_RATE

    @property
    def save_error(self):
        """What went wrong with the last save; None when it worked."""
        return self._save_error

    @property
    def screen_error(self):
        """What went wrong with the last screen change; None when it worked."""
        return self._screen_error

    def start(self, now):
        """Bring back the saved cat and show it. Nothing in the save file can
        make this fail; a screen that cannot be read does, and start() can
        then be called again."""
        if self._cat is not None:
            return
        state = store.load(self._path, now)
        if state.personality is None:
            # Rolled once, at the first start (or after a file without good
            # traits). Kept in the state, so the next save writes it and the
            # next start finds it; nothing is saved here.
            state.personality = _rolled(self._rng)
        # World clamps a position saved on a bigger screen. The cat is who the
        # file says it is, or who it was just rolled to be.
        cat = Cat(World(self._window.bounds(), state.x, state.y), self._rng, state.energy, state.personality)
        cat.catch_up(store.seconds_away(state, now))
        self._state = state
        self._cat = cat
        self._ticked = self._saved = now
        self._running = True
        # Drawn and in place first, so the window never shows up empty or in
        # the wrong spot.
        self.refresh()
        self._window.show()

    def tick(self, now):
        """Let the time since the last tick pass, then show the cat."""
        if not self._running:
            return
        seconds = (now - self._ticked).total_seconds()
        # Also when the clock went backwards: the cat carries on from the new
        # time and does not stand still until the old one comes round again.
        self._ticked = now
        if seconds > LONGEST_TICK:
            # Time away counts as rest. One ordinary tick follows, so a timer
            # the system slows down gives a slow cat and not a frozen one.
            self._cat.catch_up(seconds)
            seconds = 1 / self.rate
        # No time or time going backwards is ignored by the cat itself.
        self._cat.tick(seconds, now)
        self.refresh()
        self._saved = min(self._saved, now)
        if now - self._saved >= timedelta(seconds=SAVE_SECONDS):
            self._save(now)

    def refresh(self):
        """Push the frame and the position to the window; no time passes."""
        if not self._running:
            return
        self._window.show_frame(to_rgba(self._cat.frame, ORANGE_TABBY))
        self._window.move_to(self._cat.x, self._cat.y)

    def screen_changed(self):
        """Read the screen again and bring the cat back onto it. A screen that
        cannot be read leaves the cat running inside the old one."""
        if not self._running:
            return
        try:
            self._cat.set_bounds(self._window.bounds())
        except (OSError, ValueError) as error:
            self._screen_error = error
            return
        self._screen_error = None
        self.refresh()

    def rename(self, name, now):
        """Give the cat a new name and save at once; True when it was kept.

        The rule for a name is the store's. A name it refuses changes nothing.
        A save that fails does not raise and the name is still kept: it goes
        into the file with the next save; see save_error.
        """
        name = store.clean_name(name)
        if not self._running or name is None:
            return False
        self._state.name = name
        self._save(now)
        return True

    def quit(self, now):
        """Save and stop. Never raises: this runs while the app is closing,
        where an error has nowhere to go and could leave the app half closed.
        The last good save is still on disk; see save_error."""
        if not self._running:
            return
        self._running = False
        self._save(now)

    def _save(self, now):
        cat, state = self._cat, self._state
        state.energy, state.x, state.y = cat.energy, cat.x, cat.y
        # Also after a failure: the next try is a minute on, not on every tick.
        self._saved = now
        try:
            store.save(self._path, state, now)
        except (OSError, ValueError) as error:
            self._save_error = error
        else:
            self._save_error = None
