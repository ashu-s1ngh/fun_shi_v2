"""The cat as a Windows app: Tk's timers and its main loop, which drive the
loop. run() is the only way in. None of this has run on a Windows PC yet.

Tk calls back from its timers and when the window is asked to close. The
tick and the screen change go to the driver, which lets no error out; the
little that is done here around them is wrapped by `own` in run().
"""

import contextlib
import functools
import random
import signal
import sys
import traceback
from datetime import datetime

from deskcat import store
from deskcat.driver import Driver
from deskcat.hand import Hand
from deskcat.loop import Loop
from deskcat.menu import Menu
from deskcat.windows.window import CatWindow, tk_root

NO_START = "The cat could not start:"

# Milliseconds between two looks at the work area. Tk tells nobody when the
# taskbar moves or the screen changes size, so the app asks.
WATCH_MS = 1000

# Ctrl-C, the end request that Python has on every system (Windows itself
# hardly ever sends it), and Ctrl-Break or the console window being closed.
# By name: only a Windows Python has the last one.
_END_SIGNALS = tuple(getattr(signal, name) for name in ("SIGINT", "SIGTERM", "SIGBREAK") if hasattr(signal, name))


def run(path=None, clock=datetime.now):
    """Show the cat and stay until the app ends; returns the exit code.

    `path` is the save file (store.DEFAULT_PATH when None) and `clock` gives
    the local date and time: the only place the real clock is read.
    """
    window = CatWindow()
    root = tk_root(window)
    loop = Loop(window, store.DEFAULT_PATH if path is None else path, random.Random())
    try:
        # What watch() below compares with. Read before the start and not
        # after it: a taskbar that moves in between is then seen as a change
        # a second later, and not missed.
        bounds = window.bounds()
        loop.start(clock())
    except OSError as error:
        print(f"{NO_START} {error}.", file=sys.stderr)
        root.destroy()
        return 1

    code = 0
    waiting = None  # Tk's name for the `after` that brings the next tick
    delay = None  # milliseconds between two ticks

    def own(act):
        """For what Tk calls here that is not the driver's: no error goes
        back into Tk. As in the driver, an error is something broken in the
        cat: it is shown and the cat ends with code 1. Ending the main loop
        is enough for that, since the save comes after it. The end is asked
        for before the error is shown, and whatever goes wrong while it is
        shown (a log that cannot be written) stays in here too."""

        @functools.wraps(act)
        def safe():
            nonlocal code
            try:
                act()
            except Exception:
                code = 1
                root.quit()
                with contextlib.suppress(Exception):
                    traceback.print_exc()

        return safe

    def set_timer(rate):
        """The driver's: tick this many times a second from now on. An
        `after` fires once, so the one that is waiting is taken back and a
        new one set."""
        nonlocal waiting, delay
        if waiting is not None:
            root.after_cancel(waiting)
        delay = round(1000 / rate)  # a whole number: Tk takes no other
        waiting = root.after(delay, tick)

    @own
    def tick():
        nonlocal waiting
        # The next one first, so that one bad tick never stops the cat for
        # good. When this tick changes the rate (the cat falls asleep), the
        # driver calls set_timer, which takes back the one set here: there is
        # always exactly one waiting.
        waiting = root.after(delay, tick)
        driver.tick()

    @own
    def watch():
        nonlocal bounds
        root.after(WATCH_MS, watch)
        try:
            seen = window.bounds()
        except OSError:
            return  # no screen to ask right now; asked again in a second
        if seen != bounds:
            driver.screen_changed()
            # Only once the loop has taken them: a change it could not read
            # is handed over again in a second.
            if loop.screen_error is None:
                bounds = seen

    # No menu and no mouse on Windows yet, so there is nothing to ask for a
    # name with. Quit only ends the main loop: the save comes after it, as on
    # every other way out.
    menu = Menu(loop, lambda current: None, root.quit)
    driver = Driver(loop, Hand(loop.cat), menu, clock, set_timer)
    # Asked to close from outside (Alt-F4, `taskkill` without /F): the same
    # way out. Left alone, Tk would destroy the window before the save.
    root.protocol("WM_DELETE_WINDOW", root.quit)
    driver.follow_rate()
    root.after(WATCH_MS, watch)

    # Python runs a signal handler only when it is next running Python code,
    # which here is the next tick or the next look at the work area: a second
    # at most. Without a handler Ctrl-C would be raised inside that call, and
    # nothing would be saved.
    for number in _END_SIGNALS:
        signal.signal(number, lambda *_: root.quit())

    try:
        try:
            root.mainloop()
        finally:
            # Every way out comes through here: Quit, a close request, a
            # signal, an error in `own`, and a main loop that itself fails.
            driver.quit()
    except BaseException:
        # The main loop's own error goes on up, for Python to show and to
        # end with code 1. The window goes first if it still can; an error
        # from that must not take the place of the one that matters.
        with contextlib.suppress(Exception):
            root.destroy()
        raise
    root.destroy()
    return code
