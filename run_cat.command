#!/bin/bash
# Double-click this file in Finder to start the desktop cat.
# The first run sets up .venv inside this folder; later runs start at once.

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

if [ ! -x .venv/bin/python ]; then
    echo "First run: setting up (needs internet once)..."
    command -v python3 >/dev/null || stop "Python 3 was not found. Install Python 3.11 or newer first."
    python3 -m venv .venv || stop "Could not create .venv."
    .venv/bin/python -m pip install -r requirements.txt || stop "Could not install what the cat needs."
fi

.venv/bin/python -m deskcat || stop "The cat stopped with an error (see above)."
pause
