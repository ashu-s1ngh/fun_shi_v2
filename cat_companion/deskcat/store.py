"""What the cat remembers between runs: one small JSON file."""

import json
import math
import os
import unicodedata
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

from deskcat.needs import Energy
from deskcat.personality import Personality

# Worked out from this file's own place, so it does not move with the folder
# the app happens to be started from.
DEFAULT_PATH = Path(__file__).resolve().parent.parent / "data" / "state.json"

# Written into the file for the future. With only one version in existence,
# load does not act on it.
VERSION = 1

NAME_LIMIT = 40


@dataclass
class State:
    name: str = "Mochi"
    energy: float = 100.0
    # None is the middle of the screen, which is what World makes of it.
    x: float | None = None
    y: float = 0.0
    first_run: date | None = None
    saved_at: datetime | None = None
    # None is a cat that has not been rolled yet: a first run, or a file from before there were traits.
    personality: Personality | None = None


def _number(value):
    """A finite float, or None. json reads NaN and Infinity, and True is an int."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        value = float(value)
    except OverflowError:
        return None
    return value if math.isfinite(value) else None


def clean_name(text):
    """The one rule for a name, for the file and for the menu alike: the name
    as it is kept, or None for one that is refused.

    A name is one line of text. Line breaks, tabs and runs of spaces become
    one space each and the ends are trimmed; characters that cannot be seen
    (control characters, and half of a broken character pair from a file
    edited by hand) are dropped. What is left must be 1 to NAME_LIMIT
    characters; a longer name is refused, not cut.
    """
    if not isinstance(text, str):
        return None
    kept = "".join(char for char in text if char.isspace() or unicodedata.category(char) not in ("Cc", "Cs"))
    name = " ".join(kept.split())
    return name if 0 < len(name) <= NAME_LIMIT else None


def _parsed(kind, text):
    try:
        return kind.fromisoformat(text)
    except (TypeError, ValueError):
        return None


def load(path, now):
    """The saved state, or the defaults for a first run. Never raises for what
    is in the file: each field is read on its own, and one that is missing or
    of the wrong kind falls back to its default while the good ones are kept."""
    try:
        found = json.loads(Path(path).read_bytes())
    except (OSError, ValueError, RecursionError):
        found = None
    if not isinstance(found, dict):
        found = {}
    state = State()
    state.name = clean_name(found.get("name")) or state.name
    try:
        # The cat's own rule for what an energy is, clamping included.
        state.energy = Energy(found.get("energy")).value
    except ValueError:
        pass
    state.x = _number(found.get("x"))
    state.y = max(0.0, _number(found.get("y")) or 0.0)
    state.first_run = _parsed(date, found.get("first_run")) or now.date()
    state.saved_at = _parsed(datetime, found.get("saved_at"))
    # The three traits are one roll: one that is missing or bad drops them all.
    state.personality = Personality.from_dict(found.get("traits"))
    return state


def save(path, state, now):
    """Write the state, stamped with `now`; the state handed in is not changed.

    The whole text goes to a temp file beside the real one and is then moved
    over it in one step, so a crash or a full disk leaves the old file as it
    was. A failure is raised to the caller.
    """
    path = Path(path)
    temp = path.with_name(path.name + ".tmp")
    record = {
        "version": VERSION,
        "name": state.name,
        "energy": state.energy,
        "x": state.x,
        "y": state.y,
        # A state that was never loaded is on its first run.
        "first_run": (state.first_run or now.date()).isoformat(),
        "saved_at": now.isoformat(),
    }
    # Left out and not written as null when there is none: the file of a cat
    # without a personality stays what it was before there were traits.
    if state.personality is not None:
        record["traits"] = state.personality.to_dict()
    text = json.dumps(record, allow_nan=False, indent=2)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with open(temp, "wb") as file:
            file.write(text.encode("ascii"))
            file.flush()
            os.fsync(file.fileno())
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def seconds_away(state, now):
    """Seconds since the state was saved; 0.0 for a first run or a clock that went backwards."""
    try:
        return max(0.0, (now - state.saved_at).total_seconds())
    except TypeError:
        # No saved time, or one that cannot be compared with `now` (a time
        # zone in one and not in the other).
        return 0.0
