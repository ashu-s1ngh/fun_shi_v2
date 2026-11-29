"""The cat as a macOS app: the app object, the timer, the mouse and the menu
that drive the loop. run() is the only way in.

AppKit calls back from its timer, its mouse events, its menu and its
notifications. All of those calls go to the driver, which lets no error out.
"""

import random
import signal
import sys
from datetime import datetime

import AppKit

from deskcat import store
from deskcat.driver import Driver
from deskcat.hand import Hand
from deskcat.loop import Loop
from deskcat.macos.menu import CatMenu, ask_name, main_menu
from deskcat.macos.window import CatWindow
from deskcat.menu import Menu

NO_START = "The cat could not start:"

# Ctrl-C, a plain `kill`, and the Terminal window being closed.
_END_SIGNALS = (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)


def run(path=None, clock=datetime.now):
    """Show the cat and stay until the app ends; returns the exit code.

    `path` is the save file (store.DEFAULT_PATH when None) and `clock` gives
    the local date and time: the only place the real clock is read.
    """
    # Before the window. An accessory app has no Dock icon and is never the
    # app in front, so the cat never takes the keyboard.
    app = AppKit.NSApplication.sharedApplication()
    app.setActivationPolicy_(AppKit.NSApplicationActivationPolicyAccessory)
    # For the name window: macOS looks Cmd-V and its like up in the app's
    # main menu, and with none they only beep.
    app.setMainMenu_(main_menu())
    window = CatWindow()
    loop = Loop(window, store.DEFAULT_PATH if path is None else path, random.Random())
    try:
        loop.start(clock())
    except OSError as error:
        print(f"{NO_START} {error}.", file=sys.stderr)
        return 1

    timer = None

    def set_timer(rate):
        """The driver's: tick this many times a second from now on. A timer
        cannot change speed, so the one before is stopped and a new one made."""
        nonlocal timer
        if timer is not None:
            timer.invalidate()
        timer = AppKit.NSTimer.timerWithTimeInterval_repeats_block_(1 / rate, True, driver.tick)
        # The common modes, not only the default one: the cat keeps moving
        # while a mouse button is held down or a menu is open.
        AppKit.NSRunLoop.currentRunLoop().addTimer_forMode_(timer, AppKit.NSRunLoopCommonModes)

    # Quit only asks the app to end: the save hangs on the notification below.
    menu = Menu(loop, ask_name, lambda: app.terminate_(None))
    driver = Driver(loop, Hand(loop.cat), menu, clock, set_timer)
    window.set_hand(driver)
    # One menu, at a right click on the cat and in the menu bar.
    cat_menu = CatMenu(driver)
    window.set_menu(cat_menu.menu)
    cat_menu.add_to_menu_bar()

    centre = AppKit.NSNotificationCenter.defaultCenter()
    for name, act in (
        (AppKit.NSApplicationDidChangeScreenParametersNotification, driver.screen_changed),
        # Every way the app ends by itself comes through here: Quit, logging
        # out, and the signals below.
        (AppKit.NSApplicationWillTerminateNotification, driver.quit),
    ):
        centre.addObserverForName_object_queue_usingBlock_(name, None, None, act)
    driver.follow_rate()

    # Python runs a signal handler only when it is next running Python code,
    # which here is the next tick: a second at most. Without a handler Ctrl-C
    # would be raised inside that tick and go into AppKit, and nothing would
    # be saved. terminate_ saves through the notification above and then ends
    # the process itself, with code 0; it does not come back.
    for number in _END_SIGNALS:
        signal.signal(number, lambda *_: app.terminate_(None))

    app.run()
    # Only reached if something stopped the app without ending the process.
    driver.quit()
    return 0
