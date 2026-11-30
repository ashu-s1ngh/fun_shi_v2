"""What the cat does next: stand about, walk somewhere or sleep."""

import math

from deskcat.personality import Personality

IDLE = "idle"
WANDER = "wander"
SLEEP = "sleep"


def _number(name, value):
    """Refused early: a nan would pass through every comparison unnoticed."""
    is_number = isinstance(value, (int, float)) and not isinstance(value, bool)
    if not is_number or (isinstance(value, float) and not math.isfinite(value)):
        raise ValueError(f"{name} must be a number, not {value!r}")
    return value


class Brain:
    """One state at a time; when its time is up the next is drawn by weight."""

    IDLE_SECONDS = (3.0, 10.0)
    SLEEP_SECONDS = (60.0, 300.0)
    # The least a walk is given before it ends by itself, in case the cat
    # never gets to its target. Wide ground gives more.
    WANDER_LIMIT = 30.0
    # Points a second: the slowest walk that still crosses all of the ground
    # in the time given.
    WANDER_PACE = 30.0

    TIRED = 20.0
    RESTED = 80.0
    DAY_STARTS = 7.0
    DAY_ENDS = 21.0
    IDLE_WEIGHT = 2.0
    WANDER_WEIGHT = 2.0

    def __init__(self, rng, personality=None):
        # Told once who it is, and refused here, before anything is drawn:
        # weights never meets a wrong thing in the middle of a tick.
        if personality is not None and not isinstance(personality, Personality):
            raise ValueError(f"personality must be a Personality or None, not {personality!r}")
        self._personality = personality
        self._rng = rng
        self._idle()

    @property
    def personality(self):
        """Who this cat is, for as long as the brain lives; None for a cat without one."""
        return self._personality

    @property
    def state(self):
        return self._state

    @property
    def target_x(self):
        """Where a wandering cat is heading; None in any other state."""
        return self._target_x

    @property
    def remaining(self):
        """Seconds left in the current state."""
        return self._remaining

    @classmethod
    def weights(cls, energy, hour, personality=None):
        """How strongly each state pulls. The edges are rules, not long odds:
        a tired cat has nothing but sleep to pick, and a rested cat by day
        gives sleep no weight at all.

        A personality pulls a lazy cat towards sleep and a playful one
        towards a walk, each from half to one and a half times. The two
        rules hold for every cat. Without one the weights are as they were.
        """
        energy = _number("energy", energy)
        if not 0 <= _number("hour", hour) < 24:
            raise ValueError(f"hour must be at least 0 and below 24, not {hour!r}")
        if energy < cls.TIRED:
            return {IDLE: 0.0, WANDER: 0.0, SLEEP: 1.0}
        day = cls.DAY_STARTS <= hour < cls.DAY_ENDS
        if day and energy > cls.RESTED:
            sleep = 0.0
        else:
            # 1 at energy 80, 4 at energy 20. Above 100 counts as 100, the
            # way Energy keeps it, so the weight never goes below zero.
            sleep = (100 - min(energy, 100)) / 20 * (1 if day else 2)
        wander = cls.WANDER_WEIGHT
        if personality is not None:
            # Times one at 0.5, the middle. A sleep weight of zero stays zero.
            sleep *= 0.5 + personality.lazy
            wander *= 0.5 + personality.playful
        return {IDLE: cls.IDLE_WEIGHT, WANDER: wander, SLEEP: sleep}

    def tick(self, seconds, energy, hour, bounds):
        """Let time pass. Time going backwards is ignored.

        At most one change per tick: time left over when a state ends is
        dropped, not carried into the next one. The app ticks every 0.1 s, and
        a long gap with the app closed is counted as rest elsewhere.
        """
        # Checked on every tick, so a bad value is reported at once and not
        # only on the tick where a state happens to end.
        weights = self.weights(energy, hour, self._personality)
        left, right = (_number("bounds", edge) for edge in bounds)
        if left > right:
            raise ValueError(f"bounds must run from left to right, not {bounds!r}")
        if not seconds > 0:
            return
        if seconds < self._remaining:
            self._remaining -= seconds
            return
        # A weight of zero is left out of the draw, so "never" does not rest
        # on how the generator rounds.
        choices = [state for state in weights if weights[state] > 0]
        state = self._rng.choices(choices, [weights[state] for state in choices])[0]
        if state == SLEEP:
            self.nap()
        elif state == WANDER:
            # Worked out as the walk begins and not again.
            limit = max(self.WANDER_LIMIT, (right - left) / self.WANDER_PACE)
            self._enter(WANDER, limit, self._rng.uniform(left, right))
        else:
            self._idle()

    def arrived(self):
        """The walk reached its target: wander is over. Ignored in other states."""
        if self._state == WANDER:
            self._idle()

    def wake(self):
        """End sleep at once. Ignored when the cat is not asleep."""
        if self._state == SLEEP:
            self._idle()

    def nap(self):
        """Sleep at once, from any state, for a fresh 1 to 5 minutes."""
        self._enter(SLEEP, self._rng.uniform(*self.SLEEP_SECONDS))

    def _idle(self):
        self._enter(IDLE, self._rng.uniform(*self.IDLE_SECONDS))

    def _enter(self, state, seconds, target_x=None):
        self._state = state
        self._remaining = seconds
        self._target_x = target_x
