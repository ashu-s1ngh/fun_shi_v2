"""Launcher: python -m deskcat."""

import sys

from deskcat import __version__

NO_WINDOW_HERE = (
    f"Desktop cat {__version__}: the cat has no window for this system yet.\n"
    "It runs on macOS and on Windows."
)


NO_TKINTER = (
    "The cat could not start because this Python has no tkinter: install Python again "
    'with its "tcl/tk" option switched on, then start the cat again.'
)

LOG_NAME = "cat.log"


def log_to_file(clock=None):
    """Send what the cat prints, and any traceback, to cat.log next to the save file.

    For a Python with no console (pythonw on Windows), where both would vanish.
    `clock` gives the local date and time; None means the real clock.
    """
    # Here and not at the top: a cat with a console needs neither of them here.
    from datetime import datetime

    from deskcat import store

    try:
        # Asked for now and not when this file loads, so it is the save file's
        # folder of this moment.
        folder = store.DEFAULT_PATH.parent
        folder.mkdir(parents=True, exist_ok=True)
        # Added to, never wiped: the last start's lines may be the ones wanted.
        # A line at a time, so a cat that dies leaves its last line. A letter
        # the file cannot hold is written as its number instead of raising.
        log = open(folder / LOG_NAME, "a", buffering=1, encoding="utf-8", errors="backslashreplace")
    except OSError:
        # No log is no reason for no cat.
        return
    sys.stdout = sys.stderr = log
    now = datetime.now() if clock is None else clock()
    # The same line the macOS launcher writes before each start.
    print(f"--- started {now:%Y-%m-%d %H:%M:%S} ---")


def main(clock=None):
    """Start the cat with the window layer of this system; returns the exit code."""
    # Before any window layer is loaded, so that a layer that cannot even be
    # loaded still leaves its reason somewhere.
    if sys.stderr is None:
        log_to_file(clock)
    if sys.platform == "darwin":
        # Here and not at the top: this loads AppKit, which only a Mac has.
        from deskcat.macos import app

        return app.run()
    if sys.platform == "win32":
        # Here and not at the top: this loads tkinter and asks Windows through
        # ctypes, which the other systems cannot answer.
        try:
            from deskcat.windows import app
        except ImportError as error:
            # Only a Python installed without its "tcl/tk" option. Any other
            # import that fails is a fault in the cat and comes out as it is.
            if error.name not in ("tkinter", "_tkinter"):
                raise
            print(NO_TKINTER, file=sys.stderr)
            return 1

        # Outside the try: an import that fails while the cat is running is
        # never taken for a Python without tkinter.
        return app.run()
    # Not an error code: nothing broke, and both launchers would add "the cat
    # stopped with an error" under a message that already says what is so.
    print(NO_WINDOW_HERE)
    return 0


if __name__ == "__main__":
    sys.exit(main())
