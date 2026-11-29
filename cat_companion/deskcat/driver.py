"""What the system calls while the cat runs: its timer, the mouse, the menu, a
screen change and the end of the app. Written once, for every system.

A window layer makes a Driver and hands its methods to the system as they
are. It knows nothing of AppKit or tkinter and makes no timer itself: the
window layer gives it `set_timer` for that.

An error must never go back out of such a call into the system that made it,
so each one is wrapped by _callback.
"""

import contextlib
import functools
import os
import sys
import traceback


def _callback(method):
    """For everything the system calls: no error goes back into the system."""

    @functools.wraps(method)
    def safe(self, *args):
        try:
            method(self, *args)
        except Exception:
            self._fail()

    return safe


class Driver:
    """`loop` is a started Loop, `hand` a Hand and `menu` a Menu. `clock()`
    gives the local date and time. `set_timer(rate)` is the window layer's:
    "call tick this many times a second from now on, in place of any timer
    before".

    No screen to put the cat on right now (an OSError from the window) stops
    nothing: the cat itself has moved on, and the next tick pushes it to the
    window again. Any other error is something broken in the cat: it is
    shown, the cat is saved, and the process ends with code 1.

    tick, screen_changed and quit ignore what the system hands them (its
    timer, its notification, its event).
    """

    def __init__(self, loop, hand, menu, clock, set_timer):
        self._loop = loop
        self._hand = hand
        self._menu = menu
        self._clock = clock
        self._set_timer = set_timer
        self._rate = None  # what the timer runs at; None until there is one

    @property
    def entries(self):
        """The menu's entries, to build a menu from each time one opens."""
        return self._menu.entries

    @_callback
    def tick(self, *ignored):
        with contextlib.suppress(OSError):
            self._loop.tick(self._clock())
        self.follow_rate()

    @_callback
    def press(self, x, y):
        self._hand.press(x, y)
        self._after_mouse()

    @_callback
    def move(self, x, y):
        self._hand.move(x, y)
        self._after_mouse()

    @_callback
    def release(self, x, y):
        self._hand.release(x, y)
        self._after_mouse()

    @_callback
    def choose(self, key):
        """The menu entry with this key was chosen."""
        # The menu itself shows the cat again where an entry changes what is
        # seen, which is where no screen can come from. It gets the clock and
        # not a time: see Menu.choose.
        with contextlib.suppress(OSError):
            self._menu.choose(key, self._clock)
        # Sleep changes it.
        self.follow_rate()

    @_callback
    def screen_changed(self, *ignored):
        with contextlib.suppress(OSError):
            self._loop.screen_changed()

    @_callback
    def quit(self, *ignored):
        """The app is ending: save."""
        self._loop.quit(self._clock())

    def follow_rate(self):
        """Have the timer run at the rate the loop asks for. The first call
        sets the first timer; after that one is set when the rate is another
        one, and only then. The window layer calls this once to start."""
        rate = self._loop.rate
        if rate != self._rate:
            self._set_timer(rate)
            self._rate = rate

    def _after_mouse(self):
        # At once, so a dragged cat follows the pointer between two ticks.
        with contextlib.suppress(OSError):
            self._loop.refresh()
        # A click or a pick-up wakes a sleeping cat.
        self.follow_rate()

    def _fail(self):
        """Something in the cat is broken. Say what, save, and end with an
        error code. Not sys.exit(): that is an exception too, and would go
        into the system. Whatever goes wrong on the way, the process ends:
        started without a console, there is not even a place to print to."""
        try:
            try:
                traceback.print_exc()
                sys.stderr.flush()
            finally:
                self._loop.quit(self._clock())
        finally:
            os._exit(1)
