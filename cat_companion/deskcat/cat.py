"""The cat itself: its brain, its place in the world, its energy and what it shows."""

from deskcat.animation import RIGHT, Player
from deskcat.brain import IDLE, SLEEP, WANDER, Brain
from deskcat.needs import Energy


class Cat:
    """One tick() for the app to call, and the few things a hand can do to a cat.

    A cat that is held, in the air or landing is busy: its brain waits, and a
    click or the menu's Sleep does nothing until it is standing again.
    """

    # How often a walk ends with the cat sitting down, since idle is "stand or sit".
    SIT_CHANCE = 1 / 3
    # The energy from which the cat walks at its full pace: half rested.
    RESTED_PACE_FROM = 50.0
    # The pace of a tired cat. 0.6 of the walk is 36 points a second, which
    # must stay above Brain.WANDER_PACE, or a walk across all of the ground
    # would not arrive in its time.
    SLOWEST_PACE = 0.6

    def __init__(self, world, rng, energy=100.0, personality=None):
        self._world = world
        self._rng = rng
        # The brain is the one that keeps it, and the one that refuses a wrong thing.
        self._brain = Brain(rng, personality)
        self._energy = Energy(energy)
        self._player = Player()
        self._held = False
        self._landing = False
        self._sitting = False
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
    def held(self):
        return self._held

    @property
    def sitting(self):
        return self._sitting

    @property
    def _busy(self):
        return self._held or self._landing or not self._world.on_ground

    def tick(self, seconds, now):
        """Let time pass; `now` is the local date and time. Time going backwards is ignored.

        The time is first spent in the animation already showing and only then
        is the next one chosen, so a new animation starts on its first frame.
        """
        if not seconds > 0:
            return
        self._player.advance(seconds)
        self._energy.tick(seconds, self.asleep)
        if self._landing and self._player.finished:
            self._landing = False
        if self._held:
            pass
        elif not self._world.on_ground:
            self._landing = self._world.fall(seconds)
        elif not self._landing:
            self._think(seconds, now.hour + now.minute / 60 + now.second / 3600)
        self._show()

    def _think(self, seconds, hour):
        brain = self._brain
        walked = brain.state == WANDER
        brain.tick(seconds, self._energy.value, hour, self._world.x_range)
        if brain.state == WANDER:
            walked = True
            if self._world.walk_toward(brain.target_x, seconds, self.pace_at(self._energy.value)):
                brain.arrived()
        if brain.state != IDLE:
            self._sitting = False
        elif walked:
            self._sitting = self._rng.random() < self.SIT_CHANCE

    def _show(self):
        if self._held:
            name = "dragged"
        elif not self._world.on_ground:
            name = "fall"
        elif self._landing:
            name = "land"
        elif self._brain.state == WANDER:
            name = "walk"
        elif self._brain.state == SLEEP:
            name = "sleep"
        else:
            name = "sit" if self._sitting else "idle"
        self._player.play(name)
        # The "zzz" of sleep reads backwards when mirrored.
        self._player.facing = RIGHT if name == "sleep" else self._world.facing

    def pick_up(self):
        """Held from now on. It wakes the cat and ends its walk, so it is put down standing."""
        if self._held:
            return
        self._held = True
        self._landing = False
        self._sitting = False
        self._brain.wake()
        self._brain.arrived()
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

    def poke(self):
        """The click: wakes a sleeping cat, sits a walking one down, and turns
        sitting into standing and back. Ignored while busy."""
        if self._busy:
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
