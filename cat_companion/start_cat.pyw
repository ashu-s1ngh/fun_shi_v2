"""Starts the desktop cat when the user logs in to Windows.

Windows runs this file at login when "Start at login" is on: the command it
was given names this file with its whole path. The file exists because
Windows does not start that command in this folder, so "-m deskcat" would
not find the cat. A file named with its whole path is found from anywhere,
and it finds the cat next to itself.

To start the cat by hand, double-click run_cat.bat: that one also does the
setup on the first run. This file does no setup and shows nothing. Run by
pythonw.exe it has no console, and the cat then writes what it has to say
to cat.log in the folder data.
"""

import sys
from pathlib import Path

# This file's own folder holds the cat (the folder deskcat), so it goes first
# on the path. Python puts a script's folder there itself, but not when it
# was told not to (-P or PYTHONSAFEPATH), and it must not be there twice.
_FOLDER = str(Path(__file__).resolve().parent)
if sys.path[:1] != [_FOLDER]:
    sys.path.insert(0, _FOLDER)

if __name__ == "__main__":
    # Here and not at the top: only now is the cat sure to be found.
    from deskcat.__main__ import main

    sys.exit(main())
