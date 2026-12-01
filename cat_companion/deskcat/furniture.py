"""The furniture: a bed, a box or a post that stands on the desktop for the cat.

A piece is plain data: a name, a place on the ground, and whether it stands
or is put away. The name is one the table of drawings has, sprites.PIECES,
since a piece is drawn by its name. The coordinate rule is the world's: x
grows to the right and is the left corner of the piece's box, and the ground
is y = 0, which is where a piece stands. A piece is drawn on the cat's own
grid, so it may stand where the cat may stand. Drawing it is the window
layer's job; nothing here knows of a window, a clock or a random number.

The loop, loop.py, keeps one piece for each name of the table and stands it
beside the cat or puts it away; nothing shows one on a screen yet.
"""

import sys

from deskcat.sprites import PIECES

# How far from the cat a piece comes out, in points: one cat's width as the
# cat is drawn today, the window's 32 pixels at scale 2. It is a distance of
# the logic, as the cat's CHASE_REACH is, so nothing here knows of the window
# layer. A cat drawn at another scale gets its piece a little nearer or
# further, and nothing worse.
BESIDE = 64.0


def _number(name, value):
    """The world's rule for a number, written again: refused early, since a
    nan would pass through every clamp unnoticed."""
    is_number = isinstance(value, (int, float)) and not isinstance(value, bool)
    if not is_number or not -sys.float_info.max <= value <= sys.float_info.max:
        raise ValueError(f"{name} must be a finite number, not {value!r}")
    return float(value)


class Piece:
    """One piece of furniture. It is made put away: it has no place then, and
    `x` is None. place() stands it on the ground, place_beside() stands it
    next to the cat, and put_away() takes it off again.

    `name` is a key of sprites.PIECES, exactly as it is written there: a
    piece with any other name could be placed and never drawn, so it is
    refused here, before the range is looked at. The table is asked when the
    piece is made, so a name it gets later is taken.

    `x_range` is (left, right), the places a piece may take: what
    World.x_range gives for the cat.
    """

    def __init__(self, name, x_range):
        # The str check comes first: a list is no key and cannot even be asked for.
        if not isinstance(name, str) or name not in PIECES:
            raise ValueError(f"name must be a piece that can be drawn, one of {sorted(PIECES)}, not {name!r}")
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

    def place_beside(self, x):
        """Stand the piece next to a cat that is at x: BESIDE to its right,
        or BESIDE to its left when the right would be past the range's right
        edge. The edge itself is still inside.

        The rest is place()'s: what is still outside the range is the nearest
        edge, a piece that stands already is moved, and an x that is no
        finite number is refused with the piece left as it was.
        """
        # Looked at before the sum: True + BESIDE would be a fine number.
        x = _number("x", x)
        self.place(x + BESIDE if x + BESIDE <= self._range[1] else x - BESIDE)

    def put_away(self):
        """Take the piece off the ground: it has no place from now on, and
        nothing is remembered of where it stood. One that is put away
        already, or never stood, is left as it is.
        """
        self._x = None
