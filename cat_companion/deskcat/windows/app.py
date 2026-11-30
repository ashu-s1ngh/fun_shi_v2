"""The cat as a Windows app: Tk's timers, its main loop and the menu, which
drive the loop. run() is the only way in. None of this has run on a Windows
PC yet.

Tk calls back from its timers, for the mouse, from the menu and when the
window is asked to close. The tick and the screen change go to the driver,
which lets no error out; the little that is done here around them is
wrapped by `own` in _stay(), and so is the opening of the menu. The mouse
goes from the window straight to the driver, and so does what is chosen
from the menu: the window that asks for a name opens inside that call.

The menu is handed the switch for "Start at login" from startup.py: the
menu asks it each time it opens, and turns it when its entry is chosen.

The loop is handed where the pointer is, as an x for the cat, from
window.py: for a cat that chases the laser dot. The dot, from dot.py, is
made here too, off the screen, and is out while the cat chases: it follows
the pointer and is shown from the tick that finds a chase to the tick that
finds none. A cat that is sent away, by an app that has the whole screen or
by a lock, takes its dot along, and the dot is out again when the cat is
back and still chases. The cat is sent chasing from the menu's "Laser dot".

The launcher starts the cat with no console and cannot ask Windows whether
a cat is there. Windows deletes no file that a program holds open, so the
cat holds one open, LOCK, for as long as it lives: "can I delete it?" is
the launcher's question, and the first thing a cat asks: where one is
there, a second one goes at once. And with no console there is no Ctrl-C:
the cat goes, with a save, when it finds a file STOP next to the lock.
"""

import contextlib
import functools
import os
import random
import signal
import sys
import traceback
import types
from datetime import datetime
from pathlib import Path

from deskcat import store
from deskcat.driver import Driver
from deskcat.hand import Hand
from deskcat.loop import Loop
from deskcat.menu import Menu
from deskcat.windows.dot import Dot
from deskcat.windows.fullscreen import app_is_full_screen, screen_is_locked
from deskcat.windows.menu import CatMenu, ask_name
from deskcat.windows.startup import LoginSwitch
from deskcat.windows.window import CatWindow, hide, pointer_x, tk_root

NO_START = "The cat could not start:"

# What a second cat says before it goes. No error: the launcher's words.
ALREADY_HERE = "The cat is already on the desktop."

# What a cat that runs without its lock says first; the lock's path follows.
NO_LOCK = "The cat could not make its lock file, so the launcher will not see this cat:"

# The file the cat holds open while it lives, in the folder of the save file.
LOCK = "cat.lock"

# The file that asks the cat to go, in the same folder. Looked for once a
# second, with the work area.
STOP = "cat.stop"

# Milliseconds between two looks at the work area. Tk tells nobody when the
# taskbar moves or the screen changes size, so the app asks. Whether an app
# has the whole screen, and whether the screen is locked, is asked with the
# same look.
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
    if path is None:
        path = store.DEFAULT_PATH
    folder = Path(path).parent
    # First of all, before anything left from before is cleared away: is a
    # cat there? Windows deletes no file that a program holds open, so a lock
    # that is still there after the try is held by a cat. Everything stays
    # that cat's, the stop file too, which may be meant for it, and this one
    # only says so and goes. A lock left by a cat that was killed is gone
    # with the try, and _here() makes a new one.
    if not _cleared(folder / LOCK):
        print(ALREADY_HERE)
        return 0
    stop = folder / STOP
    # A stop file left from before asks nothing of this cat. It goes next,
    # before the lock says that a cat is here: one written by whoever
    # has seen the lock is then never taken for an old one. Started with one
    # that stays, the cat would leave again within a second, every time,
    # with nothing said.
    if not _cleared(stop):
        print(f"{NO_START} {stop} is left from before and could not be deleted.", file=sys.stderr)
        return 1
    # Held from before the window is made until the save is done and the
    # window is gone, on every way out that comes back here. One does not:
    # an error in a driver call ends in Driver._fail, which saves and then
    # ends the process at once. The lock file is then left behind; Windows
    # frees it with the process (believed, not seen on a PC). The save came
    # first, so "the lock is free" still means "the cat has saved", as the
    # launcher reads it. The leftover file goes with the next cat's first
    # question above or the launcher's look: both delete a lock nobody holds.
    lock = _here(folder)
    if lock is None:
        # The cat runs all the same, and this is the only trace of why the
        # launcher finds none: said now, while there is still a cat to see.
        print(f"{NO_LOCK} {folder / LOCK}", file=sys.stderr)
    try:
        return _stay(path, clock, stop)
    finally:
        _leave(lock)


def _cleared(file):
    """Delete this file if there is one; True when none is left. The
    question is "is it still there?" and not "did the delete fail?": a
    delete fails too where there is no file, or no folder for one."""
    with contextlib.suppress(OSError):
        os.remove(file)
    return not os.path.exists(file)


def _here(folder):
    """Say "a cat is here": open LOCK in this folder, which is made if it is
    missing, and keep it open. Returns the open file, or None where none is
    to be had (a folder that cannot be written): the cat runs without one."""
    try:
        folder.mkdir(parents=True, exist_ok=True)
        lock = open(folder / LOCK, "w", encoding="utf-8")
    except OSError:
        return None
    # The process number, for whoever looks into the file. Nothing reads it,
    # so a disk too full for it changes nothing: the open file is the lock.
    with contextlib.suppress(OSError):
        lock.write(str(os.getpid()))
        lock.flush()
    return lock


def _leave(lock):
    """Let the lock go, and take the file away if it lets itself be taken: a
    leftover one does no harm, the next start opens it again. Nothing in
    here may take the place of the exit code or of an error on its way up."""
    if lock is None:
        return
    with contextlib.suppress(OSError):
        lock.close()
    with contextlib.suppress(OSError):
        os.remove(lock.name)


def _stay(path, clock, stop):
    """What run() is for, between taking the lock and letting it go. `stop`
    is the file that asks the cat to go."""
    window = CatWindow()
    root = tk_root(window)
    # The laser dot the cat is to run after: a window of its own that hangs
    # on the cat's root, made off the screen. Here, before the loop: an error
    # out of making it comes out as one out of making the cat's window does,
    # with nothing started and nothing to save. tick() below brings it out
    # while the cat chases and takes it back after, and watch() takes it
    # back with a cat that is sent away. Nothing is done for it at the end,
    # also when it is out then: destroying the root takes it along, also
    # where a start that fails destroys it.
    dot = Dot(root)
    # The fourth thing is what the loop calls, with nothing, to learn where
    # the dot is as an x for the cat: this window's own pointer. A partial
    # and not a lambda, as ask_name is handed to the menu: a test can look
    # into it.
    loop = Loop(window, path, random.Random(), functools.partial(pointer_x, window))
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
    waiting = None  # Tk's name for the `after` that brings the next tick; None while the cat is hidden
    delay = None  # milliseconds between two ticks
    hidden = False  # the window is off the screen while an app has all of it or the screen is locked
    dot_out = False  # the dot follows the pointer and is on the screen, as it is while the cat chases

    def own(act):
        """For what Tk calls here that is not the driver's: no error goes
        back into Tk. As in the driver, an error is something broken in the
        cat: it is shown and the cat ends with code 1. Ending the main loop
        is enough for that, since the save comes after it. The end is asked
        for before the error is shown, and whatever goes wrong while it is
        shown (a log that cannot be written) stays in here too. What Tk or
        the window calls it with is passed on."""

        @functools.wraps(act)
        def safe(*args):
            nonlocal code
            try:
                act(*args)
            except Exception:
                code = 1
                root.quit()
                with contextlib.suppress(Exception):
                    traceback.print_exc()

        return safe

    def set_timer(rate):
        """The driver's: tick this many times a second from now on. An
        `after` fires once, so the one that is waiting is taken back and a
        new one set. A hidden cat is not ticked, so none is set then: the
        rate is kept for the tick that brings the cat back."""
        nonlocal waiting, delay
        if waiting is not None:
            root.after_cancel(waiting)
            waiting = None
        delay = round(1000 / rate)  # a whole number: Tk takes no other
        if not hidden:
            waiting = root.after(delay, tick)

    @own
    def tick():
        nonlocal waiting, dot_out
        # The next one first, so that one bad tick never stops the cat for
        # good. When this tick changes the rate (the cat falls asleep), the
        # driver calls set_timer, which takes back the one set here: there is
        # always exactly one waiting.
        waiting = root.after(delay, tick)
        driver.tick()
        # The dot is out while the cat chases, and only then. The loop is
        # asked, once, and nothing about the chase is kept here: a chase
        # begins and ends between two ticks too, and by itself. After the
        # driver's tick and not before it: a chase whose minute ends in this
        # tick takes its dot along in this tick, and not in the next one.
        chasing = loop.chasing
        # Only on a change: the dot is asked nothing on the ticks in between.
        # Nothing is caught: an error out of the dot is something broken in
        # the cat, and `own` shows it and ends the cat.
        if chasing and not dot_out:
            # Started first: its first step puts the dot at the pointer, so
            # it is not seen where the last chase left it before it jumps.
            dot.start()
            dot.show()
            dot_out = True
        elif dot_out and not chasing:
            # Hidden first: nothing is seen of the dot from here on, whatever
            # comes of the stopping.
            dot.hide()
            dot.stop()
            dot_out = False

    @own
    def watch():
        nonlocal bounds, hidden, waiting, dot_out
        root.after(WATCH_MS, watch)
        if os.path.exists(stop):
            # Asked to go. Ending the main loop is enough, as for Quit: the
            # save comes after it. The file is taken away so that it does
            # not send the next cat away too; one that will not go is the
            # next start's to deal with, and this cat goes all the same.
            with contextlib.suppress(OSError):
                os.remove(stop)
            root.quit()
            return
        # No cat over a video, a game or a presentation, and none behind a
        # locked screen, where nobody sees it. The two are one thing here,
        # "away": from one straight to the other is no change, and the cat
        # stays away. Behind a lock nothing is seen either way; the window
        # goes all the same, so that there is one path and not two.
        # After the stop file: a cat asked to go, goes, hidden or not. Before
        # the work area: a screen that cannot be read just now (it may be
        # changing for that very app, or locked) keeps no cat on top of it,
        # and none away. Only on a change, so the window is not hidden or
        # shown again every second.
        away = app_is_full_screen() or screen_is_locked()
        # A cat that is held stays: its window would go from under the
        # pointer, and the letting-go would never arrive. It is asked about
        # again in a second, so it goes once it is put down.
        if away and not hidden and not loop.cat.held:
            hide(window)
            hidden = True
            # A hidden cat rests: nothing is worked out or drawn for nobody
            # behind a video, a game or a lock. Only its ticks stop; this look
            # goes on every second, to bring it back and to find the stop file.
            if waiting is not None:
                root.after_cancel(waiting)
                waiting = None
            # The dot goes with the cat. No tick comes now to take it back,
            # and it has a timer of its own: left out, it would follow the
            # pointer over the video, the game or the lock. Hidden and then
            # stopped, as in tick(), and only a dot that is out: one that is
            # not is asked nothing. Nothing is caught here either.
            # The chase is the loop's and is not ended: with no ticks its
            # minute stands still, and the tick that brings the cat back
            # brings the dot out again if the cat still chases.
            if dot_out:
                dot.hide()
                dot.stop()
                dot_out = False
        elif hidden and not away:
            # Before the tick: the driver may set a new timer during it, and
            # that one is to wait. The tick sets the next one itself, so one
            # is waiting again from here on. The loop takes a long time away
            # for rest and then puts the cat where it is, so the window is
            # right before it is seen and not a tick later.
            hidden = False
            tick()
            window.show()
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

    @own
    def popup(x, y):
        # The window's, at a right click on the cat. The menu lets an error
        # of Tk's out when it cannot open, and the window catches nothing.
        cat_menu.popup(x, y)

    # What the menu does. Name... asks in a small window of Tk's own over the
    # root, which is bound in here: the menu's logic knows of no root. No
    # `try` round it: it is asked inside the driver's choose, and the driver
    # lets no error out. Quit only ends the main loop: the save comes after
    # it, as on every other way out. Start at login is the switch from
    # startup.py, one made here and handed in: it keeps nothing and asks
    # Windows each time, so the menu shows what the registry says now.
    menu = Menu(loop, functools.partial(ask_name, root), root.quit, LoginSwitch())
    driver = Driver(loop, Hand(loop.cat), menu, clock, set_timer)
    # The mouse: the driver and not the hand. The window catches nothing, and
    # the driver lets no error out into Tk. It also shows the cat at once, so
    # a dragged cat does not wait for the next tick, and has the timer follow
    # a cat that a click woke.
    window.set_hand(driver)
    # The menu, at a right click on the cat: the window says where the click
    # was. What is chosen goes to the driver, like the mouse. The window is
    # handed only the opening, and that one wrapped: a menu that cannot open
    # is shown as an error and ends the cat, and nothing goes back into Tk.
    cat_menu = CatMenu(driver, root)
    window.set_menu(types.SimpleNamespace(popup=popup))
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
