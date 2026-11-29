"""What the mouse does to the cat: a press and a small movement picks it up,
the cat then follows the pointer, and letting go drops it. A press and a
release without that movement is a click.

Every position is the pointer's, in the logic's coordinates: x to the right,
y the height above the ground. Each window layer converts its own mouse events
to that and calls press, move and release.
"""

import math

# How far the pointer must travel from where it went down before a press
# becomes a drag, in screen points. A hand is never perfectly still on a click.
DRAG_AFTER = 4.0


class Hand:
    """Only talks to the cat. Moving the window is the app's job: it pushes
    the cat's position to the window after each mouse event."""

    def __init__(self, cat):
        self._cat = cat
        self._down = None  # where the pointer went down; None while the button is up
        self._grab = None  # pointer minus the cat's corner; None until the cat is picked up

    def press(self, x, y):
        """The button went down. Nothing happens to the cat yet.

        A press while a drag is on means the release before it was lost: the
        drag carries on, so the next release still drops the cat.
        """
        if self._grab is None:
            self._down = (x, y)

    def move(self, x, y):
        """The pointer moved with the button down. Ignored without a press."""
        if self._down is None:
            return
        if self._grab is None:
            if math.hypot(x - self._down[0], y - self._down[1]) < DRAG_AFTER:
                return
            self._cat.pick_up()
            # Taken now and not at the press: a cat that walked on in between
            # is picked up where it is and does not jump.
            self._grab = (x - self._cat.x, y - self._cat.y)
        self._cat.drag_to(x - self._grab[0], y - self._grab[1])

    def release(self, x, y):
        """The button came up: a drop after a drag, otherwise a click. Ignored without a press."""
        if self._down is None:
            return
        grab = self._grab
        self._down = self._grab = None
        if grab is None:
            self._cat.poke()
        else:
            self._cat.drop(x - grab[0], y - grab[1])
