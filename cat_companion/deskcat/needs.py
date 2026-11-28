"""The cat's needs. The first version has one: energy."""

import math
import sys


class Energy:
    """0 (worn out) to 100 (rested): falls while awake, rises while asleep."""

    LOWEST = 0.0
    HIGHEST = 100.0
    FALL_PER_MINUTE = 2.0
    RISE_PER_MINUTE = 10.0

    def __init__(self, value=HIGHEST):
        self.value = value

    @property
    def value(self):
        return self._value

    @value.setter
    def value(self, new):
        """Kept inside 0 to 100. Anything that is not a real number is refused."""
        is_number = isinstance(new, (int, float)) and not isinstance(new, bool)
        if not is_number or (isinstance(new, float) and not math.isfinite(new)):
            raise ValueError(f"energy must be a number, not {new!r}")
        self._value = float(max(self.LOWEST, min(self.HIGHEST, new)))

    def tick(self, seconds, asleep):
        """Let time pass. Time going backwards is ignored."""
        if not seconds > 0:
            return
        per_minute = self.RISE_PER_MINUTE if asleep else -self.FALL_PER_MINUTE
        change = per_minute * min(seconds, sys.float_info.max) / 60
        self._value = max(self.LOWEST, min(self.HIGHEST, self._value + change))

    def catch_up(self, seconds_away):
        """Time with the app closed counts as rest, never as a penalty."""
        self.tick(seconds_away, asleep=True)
