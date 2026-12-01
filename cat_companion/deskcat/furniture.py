"""The furniture: a bed, a box or a post that stands on the desktop for the cat.

A piece is plain data: a name, a place on the ground, and whether it stands
or is put away. The coordinate rule is the world's: x grows to the right and
is the left corner of the piece's box, and the ground is y = 0, which is
where a piece stands. A piece is drawn on the cat's own grid, so it may stand
where the cat may stand. Drawing it is the window layer's job; nothing here
knows of a window, a clock or a random number.

Nothing uses it yet.
"""

import sys


def _number(name, value):
    """The world's rule for a number, written again: refused early, since a
    nan would pass through every clamp unnoticed."""
    is_number = isinstance(value, (int, float)) and not isinstance(value, bool)
    if not is_number or not -sys.float_info.max <= value <= sys.float_info.max:
        raise ValueError(f"{name} must be a finite number, not {value!r}")
    return float(value)


class Piece:
    """One piece of furniture. It is made put away: it has no place then, and
    `x` is None. place() stands it on the ground, and put_away() takes it off
    again.

    `x_range` is (left, right), the places a piece may take: what
    World.x_range gives for the cat.
    """

    def __init__(self, name, x_range):
        try:
            left, right = x_range
        except (TypeError, ValueError):
            raise ValueError(f"x_range must be (left, right), not {x_range!r}") from None
        left, right = _number("x_range", left), _number("x_range", right)
        if left > right:
            raise ValueError(f"x_range must be (left, right) with left <= right, not {x_range!r}")
        self._name = name
        self._range = (left, right)
        self._x = None

    @property
    def name(self):
        return self._name

    @property
    def standing(self):
        """Whether the piece is out on the ground; False for one that is put away."""
        return self._x is not None

    @property
    def x(self):
        """Where the piece stands; None for one that is put away."""
        return self._x

    def place(self, x):
        """Stand the piece at x; one that stands already is moved there.

        A place outside the range counts as the nearest edge, as a cat's
        does. One that is no finite number is refused, and the piece is left
        as it was.
        """
        left, right = self._range
        self._x = min(right, max(left, _number("x", x)))

    def put_away(self):
        """Take the piece off the ground: it has no place from now on, and
        nothing is remembered of where it stood. One that is put away
        already, or never stood, is left as it is.
        """
        self._x = None
