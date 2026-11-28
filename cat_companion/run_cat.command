#!/bin/bash
# Double-click this file in Finder to start the desktop cat.
# The first run sets up .venv inside this folder; later runs start at once.
# A setup that did not finish is done again on the next run.

cd "$(dirname "$0")" || exit 1

mkdir -p .venv/tmp
export TMPDIR="$PWD/.venv/tmp"
export PIP_CONFIG_FILE=/dev/null PIP_DISABLE_PIP_VERSION_CHECK=1 PIP_NO_CACHE_DIR=1

pause() {
    read -n 1 -s -r -p "Press any key to close."
    echo
}

stop() {
    echo
    echo "$1"
    pause
    exit 1
}

if [ ! -f .venv/setup_done ]; then
    echo "First run: setting up (needs internet once)..."
    command -v python3 >/dev/null || stop "Python 3 was not found. Install Python 3.11 or newer first."
    python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))' ||
        stop "Python 3.11 or newer is needed, but this Mac has $(python3 -V 2>&1). Install a newer one first."
    python3 -m venv .venv ||
        stop "Could not create .venv in this folder. Check that the folder is not read-only, then start this again."
    .venv/bin/python -m pip install -r requirements.txt ||
        stop "Could not install what the cat needs. Check the internet, then start this again."
    touch .venv/setup_done
fi

.venv/bin/python -m deskcat || stop "The cat stopped with an error (see above)."
pause
