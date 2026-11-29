"""Launcher: python -m deskcat."""

import sys

from deskcat import __version__

NO_WINDOW_HERE = (
    f"Desktop cat {__version__}: the cat has no window for this system yet.\n"
    "It runs on macOS; Windows comes with step W2 of TODO_CHECKLIST.md."
)


def main():
    """Start the cat with the window layer of this system; returns the exit code."""
    if sys.platform == "darwin":
        # Here and not at the top: this loads AppKit, which only a Mac has.
        from deskcat.macos import app

        return app.run()
    # Not an error code: nothing broke, and both launchers would add "the cat
    # stopped with an error" under a message that already says what is so.
    print(NO_WINDOW_HERE)
    return 0


if __name__ == "__main__":
    sys.exit(main())
