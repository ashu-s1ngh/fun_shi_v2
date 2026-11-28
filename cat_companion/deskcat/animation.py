"""Which frame of which animation shows after some time has passed."""

import sys

from deskcat.sprites import ANIMATIONS, mirror

LEFT = "left"
RIGHT = "right"

# Ten ticks of 0.1 s add up to slightly less than 1.0; without this a frame
# change that falls on a whole step would come one tick late.
_ROUNDING = 1e-9


class Player:
    def __init__(self, name="idle", animations=ANIMATIONS):
        self._animations = animations
        self._facing = RIGHT
        self._start(name)

    def play(self, name):
        """Switch animation. Asking for the one already playing changes nothing."""
        if name != self.name:
            self._start(name)

    def _start(self, name):
        animation = self._animations[name]
        if not animation.frames or not animation.fps > 0:
            raise ValueError(f"animation {name!r} needs at least one frame and a speed above zero")
        self._animation = animation
        self.name = name
        self._elapsed = 0.0

    def advance(self, seconds):
        """Let time pass. Time going backwards is ignored."""
        if not seconds > 0:
            return
        animation = self._animation
        length = len(animation.frames) / animation.fps
        total = self._elapsed + min(seconds, sys.float_info.max)
        # Kept within one run of the animation: rounding errors stay tiny and
        # no amount of time can overflow the step count.
        self._elapsed = total % length if animation.loops else min(total, length)

    @property
    def facing(self):
        return self._facing

    @facing.setter
    def facing(self, side):
        if side not in (LEFT, RIGHT):
            raise ValueError(f"facing must be {LEFT!r} or {RIGHT!r}, not {side!r}")
        self._facing = side

    @property
    def _steps(self):
        return int(self._elapsed * self._animation.fps + _ROUNDING)

    @property
    def finished(self):
        """True once a play-once animation has shown its last frame in full."""
        return not self._animation.loops and self._steps >= len(self._animation.frames)

    @property
    def frame(self):
        """The frame to draw now, already mirrored when facing left."""
        frames = self._animation.frames
        index = self._steps % len(frames) if self._animation.loops else min(self._steps, len(frames) - 1)
        return mirror(frames[index]) if self._facing == LEFT else frames[index]
