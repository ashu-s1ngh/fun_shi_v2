"""Launcher: python -m deskcat."""

import sys

from deskcat import __version__

NOT_BUILT_YET = (
    f"Desktop cat {__version__}: the cat has no window yet.\n"
    "It appears on screen at step 11 of TODO_CHECKLIST.md (step W2 on Windows)."
)


def main():
    print(NOT_BUILT_YET)
    return 0


if __name__ == "__main__":
    sys.exit(main())
