"""Running the cat: everything that is not tied to one operating system.

A window layer adds only a timer on top. It calls start(now) once, tick(now)
at the rate the loop asks for, refresh() after a mouse event, screen_changed()
when the screen does and quit(now) at the end. `now` is always the local date
and time, handed in: nothing here reads the clock.
"""

import random
import sys
from datetime import timedelta

from deskcat import store
from deskcat.cat import Cat
from deskcat.furniture import Piece
from deskcat.personality import Personality
from deskcat.sprites import ORANGE_TABBY, PIECES, to_rgba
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


def _place(answer):
    """What the pointer said, for the cat: a real number as it is, and None
    for anything else.

    A real number is what the cat takes for one, by the rule of its own in
    Cat._run_toward: an int or a float and no bool, not nan, not infinite and
    no whole number beyond a float. So nothing that passes here is refused
    there, inside a tick.
    """
    is_number = isinstance(answer, (int, float)) and not isinstance(answer, bool)
    if is_number and -sys.float_info.max <= answer <= sys.float_info.max:
        return answer
    return None


def _piece(name):
    """The name of a piece, as it is. One the table lacks is refused, and so
    is what is no text: a list is no key and cannot even be asked for."""
    if not isinstance(name, str) or name not in PIECES:
        raise ValueError(f"name must be a piece, one of {sorted(PIECES)}, not {name!r}")
    return name


class Loop:
    """`window` is anything with show(), show_frame(rgba), move_to(x, y) and
    bounds() -> (left, right, top). A loop runs once: before start() and after
    quit() every call does nothing, and so does a second start() or quit().

    `pointer` is for the laser dot, and a loop made without one cannot chase.
    It is something to call with nothing that says where the dot is, as an x
    for the cat (the place of the cat's left corner when it stands at the
    dot), or None when it cannot say. It is called once in each tick in which
    the cat is chasing as the tick begins, and nowhere else. An answer that
    is no real number counts as None: the cat stands for that tick.
    chase(on) sends the cat after the dot and stops it, for a loop that has
    one.

    `pieces` is for the furniture, and a loop made without one cannot
    furnish. It is the screen's side of the pieces: anything with
    show(name, rgba, x) and hide(name). It is kept, and nothing is asked of
    it yet. A loop that has one makes its pieces at start(), one for each
    name in sprites.PIECES and all of them put away, and standing(name)
    says whether one stands. furnish(name, on) stands one beside the cat
    and puts it away again, for a loop that has pieces."""

    def __init__(self, window, path, rng, pointer=None, pieces=None):
        # Refused here, where it is handed in, and not on the first tick of a
        # chase.
        if pointer is not None and not callable(pointer):
            raise ValueError(f"pointer must be something to call or None, not {pointer!r}")
        # The same for the pieces: not on the first bed that is placed.
        if pieces is not None and not all(callable(getattr(pieces, word, None)) for word in ("show", "hide")):
            raise ValueError(f"pieces must have show() and hide() or be None, not {pieces!r}")
        self._window = window
        self._path = path
        self._rng = rng
        self._pointer = pointer
        self._pieces = pieces
        self._furniture = {}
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
    def can_chase(self):
        """Whether the loop was handed a pointer. Also before start() and after
        quit(): the menu is made round a loop that has not started."""
        return self._pointer is not None

    @property
    def can_furnish(self):
        """Whether the loop was handed pieces. Also before start() and after
        quit(), as can_chase is."""
        return self._pieces is not None

    @property
    def chasing(self):
        """Whether the cat is in a chase now; False before start() and after
        quit(). Asked of the cat each time and not kept here: a chase ends by
        itself, and by a hand, between two ticks."""
        return self._running and self._cat.chasing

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
        world = World(self._window.bounds(), state.x, state.y)
        cat = Cat(world, self._rng, state.energy, state.personality)
        cat.catch_up(store.seconds_away(state, now))
        # A piece may stand where the cat may. A loop without pieces has no
        # screen to put one on, and makes none.
        if self._pieces is not None:
            self._furniture = {name: Piece(name, world.x_range) for name in PIECES}
        self._state = state
        self._cat = cat
        self._ticked = self._saved = now
        self._running = True
        # Drawn and in place first, so the window never shows up empty or in
        # the wrong spot.
        self.refresh()
        self._window.show()

    def tick(self, now):
        """Let the time since the last tick pass, then show the cat. A cat
        that chases is told where the dot is: what the pointer says, as it is
        when that is a real number or None. Anything else it says counts as
        None and raises nothing; the next tick asks again. An error out of
        the pointer is not caught."""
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
        # Asked once, and only for a cat that is chasing as the tick begins,
        # also when its minute ends in this very tick: that is the brain's to
        # find out. A loop without a pointer has nothing to ask.
        answer = self._pointer() if self._pointer is not None and self._cat.chasing else None
        # Judged here, before the cat: a wrong answer is the screen's doing
        # and must not end the cat in the middle of a tick.
        # No time or time going backwards is ignored by the cat itself.
        self._cat.tick(seconds, now, _place(answer))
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

    def standing(self, name):
        """Whether the piece of that name stands; False before start(), after
        quit() and for a loop without pieces. A name that is no piece is
        refused, whatever the loop is doing: the menu asks before the start."""
        name = _piece(name)
        return bool(self._running and name in self._furniture and self._furniture[name].standing)

    def furnish(self, name, on):
        """Stand the piece of that name beside the cat when `on` is true:
        where the cat is now, whatever it is doing. A piece that stands
        already stays where it is. When `on` is not true the piece is put
        away, and one that is put away already is left so: put out again, it
        stands beside the cat as the cat is then. Before start(), after
        quit() and for a loop without pieces nothing is done; a name that is
        no piece is refused all the same, as standing() refuses it.

        Only the piece is touched: not the cat, the window, the screen's
        pieces or the save file, and no random number is drawn.
        """
        piece = self._furniture.get(_piece(name))
        # No piece: a loop without pieces, one that has not started, or a
        # name the table got after the start.
        if not self._running or piece is None:
            return
        if on and not piece.standing:
            piece.place_beside(self._cat.x)
        elif not on and piece.standing:
            piece.put_away()

    def chase(self, on):
        """Send the cat after the dot when `on` is true, stop it when not, and
        show it at once. A loop without a pointer does nothing: a cat that
        cannot be told where the dot is, is not sent after it.

        What the cat itself ignores stays ignored: a busy cat is not sent, a
        chase that runs is not begun again and a cat that does not chase is
        not stopped. It is drawn anew all the same, and a window that cannot
        be drawn to raises here, as it does out of refresh(). Ask the rate
        again after it: a cat that slept is awake.
        """
        if not self._running or self._pointer is None:
            return
        if on:
            self._cat.chase()
        else:
            self._cat.stop_chase()
        # At once and not on the next tick, which for a cat that slept is a
        # second away.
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
