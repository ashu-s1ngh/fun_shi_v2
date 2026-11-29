#!/bin/bash
# Double-click this file in Finder to start the desktop cat.
# The first run sets up .venv inside this folder; later runs start at once.
# A setup that did not finish is done again on the next run.
# The cat is started on its own, so this window can be closed afterwards.
# Double-click again while the cat is there to put it away.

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

# What the cat prints goes to data/cat.log and the number of its process to
# data/cat.pid, where the next start finds it.
mkdir -p data

# Prints the number in data/cat.pid if that process is alive and is a cat. An
# old number may belong to another program by now, so its command line is
# read too (-ww: in full, however narrow this window is).
running_cat() {
    local pid
    pid=$(cat data/cat.pid 2>/dev/null)
    [[ $pid =~ ^[0-9]+$ ]] || return 1
    ps -ww -p "$pid" -o command= 2>/dev/null | grep -q -- "-m deskcat" || return 1
    echo "$pid"
}

# One cat only: two would share one save file.
if pid=$(running_cat); then
    echo "The cat is already on the desktop."
    read -n 1 -s -r -p "Press S to put the cat away, or any other key to leave it there. " key
    echo
    [[ $key == [sS] ]] || exit 0
    # A plain kill: the cat saves before it ends.
    kill "$pid"
    for _ in {1..50}; do
        running_cat >/dev/null || break
        sleep 0.1
    done
    running_cat >/dev/null && stop "The cat did not go away. Start this again and press S once more."
    rm -f data/cat.pid
    echo "The cat was put away. Double-click this file again to bring it back."
    exit 0
fi

# Run by the venv's Python: start the command after the first argument in a
# session of its own, so that closing this window sends it nothing, and print
# the number of its process. Then wait that many seconds: exit code 0 if the
# cat is still running, 1 if it ended at once.
START_DETACHED='
import subprocess, sys
log = open("data/cat.log", "ab")
cat = subprocess.Popen(sys.argv[2:], stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True)
print(cat.pid, flush=True)
try:
    cat.wait(float(sys.argv[1]))
except subprocess.TimeoutExpired:
    sys.exit(0)
sys.exit(1)
'

# The cat is the folder deskcat in this one, and a Python that was told not
# to look in the current folder (PYTHONSAFEPATH) would not find it. So this
# folder goes first on the cat's path; what the path held already stays
# behind it.
export PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}"

echo "--- started $(date '+%Y-%m-%d %H:%M:%S') ---" >> data/cat.log
if .venv/bin/python -c "$START_DETACHED" 2 .venv/bin/python -m deskcat > data/cat.pid; then
    echo "The cat is on the desktop. You can close this window."
    echo "To put the cat away, right-click it (or click the cat face in the menu bar) and choose Quit."
    echo "Double-clicking this file again and pressing S does the same."
    exit 0
fi

rm -f data/cat.pid
echo
tail -n 15 data/cat.log
stop "The cat could not start. The lines above are the end of data/cat.log in this folder."
