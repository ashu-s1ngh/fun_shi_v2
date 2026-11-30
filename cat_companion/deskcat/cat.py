"""The cat itself: its brain, its place in the world, its energy and what it shows."""

import sys

from deskcat.animation import RIGHT, Player
from deskcat.brain import CHASE, IDLE, SLEEP, WANDER, Brain
from deskcat.needs import Energy


class Cat:
    """One tick() for the app to call, and the few things a hand can do to a cat.

    A cat that is held, in the air, landing or in the pounce of its win is
    busy: its brain waits, and a click, the menu's Sleep or being told to
    chase does nothing until it is standing or sitting again.

    A cat can be told to chase and to stop. The chase is the brain's, and
    its minute is too: here it is only asked for and asked about. Picking
    the cat up ends a chase; a click does nothing to one. A chasing cat runs
    toward the pointer that tick() is handed, and stands when it is there:
    it shows the run on a tick in which it ran and idle on one in which it
    stood, and never the walk.

    When the chase's minute is over the cat has won: it pounces once, where
    it stands, busy for it as it is for the land of a fall, and then sits, as
    any sitting cat does: until a click, a walk, sleep or a new chase has it
    up. Only the minute's end is a win: a chase that was stopped, or ended by
    a hand or by the menu's Sleep, shows no pounce and no land and sits no
    cat. A fall shows the land and never the pounce, and its land sits no
    cat, also not one that won before. A cat taken in the pounce of its win
    is put down standing, with nothing more of the pounce.
    """

    # How often a walk ends with the cat sitting down, since idle is "stand or sit".
    SIT_CHANCE = 1 / 3
    # The energy from which the cat walks at its full pace: half rested.
    RESTED_PACE_FROM = 50.0
    # The pace of a tired cat. 0.6 of the walk is 36 points a second, which
    # must stay above Brain.WANDER_PACE, or a walk across all of the ground
    # would not arrive in its time.
    SLOWEST_PACE = 0.6
    # A chase is this many times the walk: 180 points a second, and 108 for a
    # tired cat. A guess until the cat is seen on a PC.
    RUN_PACE = 3.0
    # As near to the dot as this, in points, the cat is at it: it stands and
    # does not turn, or a hand that trembles would flip it left and right.
    # A guess until the cat is seen on a PC.
    CHASE_REACH = 8.0

    def __init__(self, world, rng, energy=100.0, personality=None):
        self._world = world
        self._rng = rng
        # The brain is the one that keeps it, and the one that refuses a wrong thing.
        self._brain = Brain(rng, personality)
        self._energy = Energy(energy)
        self._player = Player()
        self._held = False
        # Busy with what plays once: the land of a fall, or the pounce of a win.
        self._landing = False
        # Which of the two: set, it is the pounce of a win, which ends with
        # the cat sitting; the land of a fall does not.
        self._won = False
        self._sitting = False
        # Whether the cat ran in the tick just gone: what a chasing cat shows.
        self._ran = False
        self._show()

    @staticmethod
    def pace_at(energy):
        """How fast a cat with this energy walks, as a share of the full walk:
        all of it when half rested or more, the slowest when tired, and a
        straight line between the two. Anything that is not a real number is
        refused, the way Energy refuses it.
        """
        energy = Energy(energy).value
        if energy >= Cat.RESTED_PACE_FROM:
            return 1.0
        if energy <= Brain.TIRED:
            return Cat.SLOWEST_PACE
        share = (energy - Brain.TIRED) / (Cat.RESTED_PACE_FROM - Brain.TIRED)
        return Cat.SLOWEST_PACE + (1.0 - Cat.SLOWEST_PACE) * share

    @property
    def frame(self):
        return self._player.frame

    @property
    def animation(self):
        return self._player.name

    @property
    def x(self):
        return self._world.x

    @property
    def y(self):
        return self._world.y

    @property
    def energy(self):
        return self._energy.value

    @property
    def personality(self):
        """Who this cat is, as its brain was told; None for a cat without one."""
        return self._brain.personality

    @property
    def asleep(self):
        return self._player.name == "sleep"

    @property
    def chasing(self):
        """Whether the cat is in a chase. Asked of the brain each time and not
        kept here, so the two cannot disagree: whatever ends the chase in the
        brain (its minute, the menu's Sleep) has ended it here too."""
        return self._brain.state == CHASE

    @property
    def held(self):
        return self._held

    @property
    def sitting(self):
        return self._sitting

    @property
    def _busy(self):
        return self._held or self._landing or not self._world.on_ground

    def tick(self, seconds, now, pointer_x=None):
        """Let time pass; `now` is the local date and time. Time going backwards is ignored.

        The time is first spent in the animation already showing and only then
        is the next one chosen, so a new animation starts on its first frame.

        `pointer_x` is where the dot is, as an x for the cat: the place of its
        left corner when it stands at the dot. Only a cat that is chasing and
        on its feet looks at it, and runs toward it; with None that cat stands.
        One that is no real number is refused then, with ValueError. Any other
        cat does not look at it at all, also not to refuse it.
        """
        if not seconds > 0:
            return
        self._player.advance(seconds)
        self._energy.tick(seconds, self.asleep)
        if self._landing and self._player.finished:
            self._landing = False
            # Here and not in _think, which is reached only when the pounce
            # is over: a cat that won sits down, and not before, so it is
            # never called sitting while it shows the pounce.
            if self._won:
                self._sitting = True
                self._won = False
        if self._held:
            pass
        elif not self._world.on_ground:
            self._landing = self._world.fall(seconds)
        elif not self._landing:
            self._think(seconds, now.hour + now.minute / 60 + now.second / 3600, pointer_x)
        self._show()

    def _think(self, seconds, hour, pointer_x):
        brain = self._brain
        walked = brain.state == WANDER
        chased = brain.state == CHASE
        # Asked anew on every tick: a cat that ran and now stands at the dot
        # shows that it stands on this very tick.
        self._ran = False
        brain.tick(seconds, self._energy.value, hour, self._world.x_range)
        if brain.state == WANDER:
            walked = True
            if self._world.walk_toward(brain.target_x, seconds, self.pace_at(self._energy.value)):
                brain.arrived()
        # After the brain: on the tick its minute ends the cat is no longer
        # chasing and does not run.
        elif brain.state == CHASE and pointer_x is not None:
            self._run_toward(pointer_x, seconds)
        # The win: in a chase before the brain's tick and idle after it is the
        # end of the chase's minute and nothing else here. The cat pounces
        # where it stands, and no random number is drawn for it. `_landing`
        # is the cat's "busy" for the pounce as well as for a land; `_won`
        # says that it is the pounce.
        if chased and brain.state == IDLE:
            self._landing = True
            self._won = True
        if brain.state != IDLE:
            self._sitting = False
        elif walked:
            self._sitting = self._rng.random() < self.SIT_CHANCE

    def _run_toward(self, pointer_x, seconds):
        """One tick of a chase: toward the dot, or standing when the cat is at it."""
        # Refused here, by the world's own rule for a number, and before the
        # pointer is brought inside the ground: a nan would pass through that
        # unnoticed, and the world is asked only when the cat runs.
        is_number = isinstance(pointer_x, (int, float)) and not isinstance(pointer_x, bool)
        if not is_number or not -sys.float_info.max <= pointer_x <= sys.float_info.max:
            raise ValueError(f"pointer_x must be a finite number or None, not {pointer_x!r}")
        # The nearest place the cat can stand: a dot beyond an edge is chased
        # to that edge, where the cat is then at it.
        left, right = self._world.x_range
        place = min(right, max(left, pointer_x))
        if abs(place - self._world.x) <= self.CHASE_REACH:
            return
        # Never past the place, and it turns the cat the way it runs. A tired
        # cat runs slower by the same share as it walks slower. Farther off
        # than its reach, the cat always moves here: it ran.
        self._ran = True
        self._world.walk_toward(place, seconds, self.RUN_PACE * self.pace_at(self._energy.value))

    def _show(self):
        if self._held:
            name = "dragged"
        elif not self._world.on_ground:
            name = "fall"
        elif self._landing:
            # Of a win or of a fall: a fall never shows the pounce, and a win
            # never the land.
            name = "pounce" if self._won else "land"
        elif self._brain.state == WANDER:
            name = "walk"
        elif self._brain.state == SLEEP:
            name = "sleep"
        elif self._brain.state == CHASE and self._ran:
            # The run's own frames; the walk is only a wandering cat's. Both
            # are asked: what is left of a run from a chase that has ended must
            # not show, so a cat stopped in mid-run shows what it then is, at
            # once.
            name = "run"
        else:
            # Also a chasing cat on a tick in which it stood: at the dot, at an
            # edge with the dot beyond it, or with no dot to run to. It is
            # never sitting.
            name = "sit" if self._sitting else "idle"
        self._player.play(name)
        # The "zzz" of sleep reads backwards when mirrored.
        self._player.facing = RIGHT if name == "sleep" else self._world.facing

    def pick_up(self):
        """Held from now on. It wakes the cat and ends its walk or its chase,
        so it is put down standing. A chase ended here stays ended: it is not
        taken up again when the cat is dropped."""
        if self._held:
            return
        self._held = True
        self._landing = False
        # A cat taken in the pounce of its win does not sit when it is put
        # down, and a fall later on shows the land and sits no cat.
        self._won = False
        self._sitting = False
        # Each one is ignored by the brain in any state but its own, so a cat
        # that was only standing is picked up with no random number drawn.
        self._brain.wake()
        self._brain.arrived()
        self._brain.end_chase()
        self._show()

    def drag_to(self, x, y):
        """Follow the pointer while held, kept on the screen. Ignored when not held."""
        if self._held:
            self._world.move_to(x, y)

    def drop(self, x, y):
        """Let go there: above the ground the cat falls, on it the cat just stands. Ignored when not held."""
        if not self._held:
            return
        self._world.move_to(x, y)
        self._held = False
        self._show()

    def nap(self):
        """The menu's Sleep. Ignored while busy."""
        if self._busy:
            return
        self._brain.nap()
        self._sitting = False
        self._show()

    def chase(self):
        """Start a chase: the cat is up and awake at once, from standing,
        sitting, a walk or sleep. Ignored while busy. In a chase already, its
        minute is not started again."""
        if self._busy:
            return
        self._brain.chase()
        self._sitting = False
        # A chase begins standing, whatever the last one ended with.
        self._ran = False
        # At once and not on the next tick: `asleep` is read from what is
        # shown, and a cat that slept is awake from this call on.
        self._show()

    def stop_chase(self):
        """End a chase at once: the cat stands. Ignored when it is not chasing."""
        self._brain.end_chase()
        self._show()

    def poke(self):
        """The click: wakes a sleeping cat, sits a walking one down, and turns
        sitting into standing and back. Ignored while busy, and in a chase."""
        if self._busy:
            return
        # A click is how one would try to get the pointer back from the cat,
        # not a wish to end the game: the chase goes on as if nothing was.
        if self.chasing:
            return
        if self._brain.state == SLEEP:
            self._brain.wake()
        else:
            # A walking cat is never sitting, so the switch sits it down.
            self._brain.arrived()
            self._sitting = not self._sitting
        self._show()

    def catch_up(self, seconds_away):
        """Time with the app closed counts as rest."""
        self._energy.catch_up(seconds_away)

    def set_bounds(self, bounds):
        """The screen changed; the cat is brought back onto it."""
        self._world.set_bounds(bounds)
        self._show()
