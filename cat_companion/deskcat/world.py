"""Where the cat is, and how it walks and falls.

One coordinate rule for all the logic: x grows to the right and y is the
height above the ground, so the ground is always y = 0. Units are screen
points. The position is the bottom-left corner of the cat's box. Each window
layer converts this to its own screen coordinates; nothing here knows about
the Dock, the taskbar or which way a screen counts.
"""

import math
import sys

from deskcat.animation import LEFT, RIGHT


def _number(name, value):
    """Refused early: a nan would pass through every clamp unnoticed."""
    is_number = isinstance(value, (int, float)) and not isinstance(value, bool)
    if not is_number or not -sys.float_info.max <= value <= sys.float_info.max:
        raise ValueError(f"{name} must be a finite number, not {value!r}")
    return float(value)


def _checked(bounds):
    left, right, top = (_number("bounds", edge) for edge in bounds)
    if left > right or top < 0:
        raise ValueError(f"bounds must be (left, right, top) with left <= right and top >= 0, not {bounds!r}")
    return (left, right, top)


class World:
    """Keeps the cat inside the bounds: x from left to right, y from 0 to top.

    The bounds are the values the position itself may take; the caller has
    already taken the cat's own width and height off the usable screen area.
    """

    # Both are guesses until the cat is seen on a screen.
    WALK_SPEED = 60.0
    GRAVITY = 1500.0

    def __init__(self, bounds, x=None, y=0.0):
        """A start outside the bounds is clamped, not refused: a position
        saved on a bigger screen must still load."""
        self._bounds = _checked(bounds)
        self._facing = RIGHT
        left, right, _ = self._bounds
        self.move_to(left / 2 + right / 2 if x is None else x, y)

    @property
    def x(self):
        return self._x

    @property
    def y(self):
        return self._y

    @property
    def facing(self):
        return self._facing

    @property
    def on_ground(self):
        return self._y == 0

    @property
    def bounds(self):
        return self._bounds

    @property
    def x_range(self):
        """Where the cat may stand: what Brain.tick takes as its bounds."""
        return self._bounds[:2]

    def walk_toward(self, target_x, seconds, pace=1.0):
        """Walk along the ground, never past the target; True once the cat is there.

        A target outside the bounds counts as the nearest edge. A cat in the
        air does not walk, and time going backwards is ignored.

        The walk is multiplied by `pace`: 1.0 is the walk as it is, below it
        is slower and above it faster. It must be above 0, since a cat at pace
        0 would never arrive; a bad one is refused on every call, also when
        the cat does not walk.
        """
        left, right, _ = self._bounds
        target = min(right, max(left, _number("target", target_x)))
        if not _number("pace", pace) > 0:
            raise ValueError(f"pace must be above 0, not {pace!r}")
        if not seconds > 0 or not self.on_ground:
            return False
        distance = target - self._x
        if distance:
            self._facing = RIGHT if distance > 0 else LEFT
        step = self.WALK_SPEED * pace * min(seconds, sys.float_info.max)
        self._x = target if step >= abs(distance) else self._x + math.copysign(step, distance)
        return self._x == target

    def fall(self, seconds):
        """Drop under gravity; True on the one call that reaches the ground.

        The step uses the exact formula, so many small ticks and one large
        tick land at the same moment. Time going backwards is ignored.
        """
        if not seconds > 0 or self.on_ground:
            return False
        # Capped: endless time multiplied by a speed of zero would be a nan.
        seconds = min(seconds, sys.float_info.max)
        drop = self._speed * seconds + self.GRAVITY * seconds * seconds / 2
        if drop >= self._y:
            self._y = 0.0
            self._speed = 0.0
            return True
        self._y -= drop
        self._speed += self.GRAVITY * seconds
        return False

    def move_to(self, x, y):
        """Put the cat somewhere at once, at rest. Facing is kept."""
        self._place(_number("x", x), _number("y", y))
        self._speed = 0.0

    def set_bounds(self, bounds):
        """The screen changed. A cat left above the ground falls on later ticks."""
        self._bounds = _checked(bounds)
        self._place(self._x, self._y)

    def _place(self, x, y):
        left, right, top = self._bounds
        self._x = min(right, max(left, x))
        self._y = min(top, max(0.0, y))
