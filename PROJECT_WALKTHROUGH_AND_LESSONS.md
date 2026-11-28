# Project walkthrough and lessons

How the desktop cat is built, why it is built that way, and what was learned.
Updated with every item.

## 1. What it is

A small pixel-art cat that lives on the macOS desktop in its own transparent
window. Full feature list: `CAT_COMPANION.md`. Work order: `TODO_CHECKLIST.md`.
History: `PROJECT_JOURNAL.md`.

## 2. Stack decision

Chosen: **Python with PyObjC (AppKit)**.

| Option | For | Against |
|---|---|---|
| Python + PyObjC | Native transparent, floating, click-through window and menu bar item; one small dependency; logic is plain Python, easy to test with pytest | macOS only |
| Python + Qt (PySide6) | Works on Windows and Linux too | Large dependency; per-pixel click-through and hiding the Dock icon need macOS workarounds anyway |
| Python + tkinter | No dependency | Transparent windows on macOS are unreliable; no menu bar item |
| Swift app | Smallest and most native | Needs the Swift toolchain and a different test setup; slower to iterate |
| Electron or Tauri | Easy animation with web tools | Adds a web layer and a second language for a 64 px cat; Electron's memory use was expected to break the under-100 MB goal (not measured) |

Trade-off first accepted: macOS only. Changed the same day, when a Windows
launcher was asked for: the cat now targets macOS and Windows. The macOS layer
stays PyObjC. The Windows layer uses `tkinter`, which the table turns down for
macOS but which fits Windows: it ships with Python there and offers a
borderless, always-on-top window with one see-through key colour. That is
unchecked until it runs on a Windows PC. Qt would have covered both systems
with one layer, at the cost of a large install on both; two thin layers over
shared logic were preferred because the logic is where the work is.

## 3. Architecture

```
deskcat/            plain Python, no system imports, fully tested
  sprites.py        frames as text grids + palettes
  animation.py      which frame shows at a given time
  needs.py          energy
  brain.py          idle / wander / sleep state machine
  world.py          screen bounds, walking, falling
  cat.py            ties the above together: Cat.tick(seconds, now)
  store.py          save and restore as JSON
  loop.py           restore, tick, push to "a window", save (no system code)
  __main__.py       launcher: python -m deskcat, picks the layer by system
  macos/            the only place that imports AppKit
    __init__.py
    window.py       transparent floating panel, mouse events
    app.py          timer that drives loop.py
    menu.py         right-click menu and menu bar item
  windows/          the only place that imports tkinter or ctypes
    __init__.py
    window.py       borderless topmost window with a see-through key colour
    app.py          timer that drives loop.py
    menu.py         right-click menu
```

Only `deskcat/__init__.py` and a placeholder `deskcat/__main__.py` exist so
far; the rest are planned in the checklist.

Why this split: everything that decides behaviour can be tested without a
screen, and each system layer stays thin enough to test with a fake `AppKit`
or a fake `tkinter`. It is also what made adding Windows a matter of three
extra items instead of a rewrite.
`test_logic_modules_load_no_window_libraries` guards the boundary: in a child
process it imports every module under `deskcat/` except `macos/`, `windows/`
and `__main__.py`, then checks that AppKit, objc, Foundation, tkinter and
ctypes were not loaded.
A second test builds a small fake package that breaks the rule and checks
that the guard notices.

Time and randomness are passed in as arguments, so tests are instant and repeatable.

## 4. Setup and commands

Needs macOS and Python 3.11 or newer (built and checked with 3.15.2); if
`python3` is older, name a newer one in the `venv` line.

```bash
mkdir -p .venv/tmp
export TMPDIR="$PWD/.venv/tmp" PIP_CONFIG_FILE=/dev/null PIP_DISABLE_PIP_VERSION_CHECK=1 PIP_NO_CACHE_DIR=1
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
TMPDIR="$PWD/.venv/tmp" .venv/bin/python -m pytest
```

To start the cat without typing: double-click `run_cat.command` in Finder. It
does the setup above on the first run (runtime packages only), then runs
`python -m deskcat`. A `.command` file is what macOS offers in place of a
Windows `.bat`; it opens a Terminal window, which item 11 is to get rid of.

On Windows: double-click `run_cat.bat`. It does the same steps with Windows
paths (`.venv\Scripts\python.exe`, temp files in `.venv\tmp`) and needs Python
3.11 or newer from python.org. It has not been run yet: there is no Windows
machine here, so the tests only read its text (Windows line endings, every
`goto` has a label, it never closes without waiting for a key).
`.gitattributes` fixes the line endings of both launchers, because a `.bat`
with Unix line endings can fail to find its labels and a `.command` with
Windows ones will not start.

Everything, including temp files and the pytest cache, stays inside the repo.
`tests/conftest.py` points Python's temp folder at `.venv/tmp` itself, so this
holds even when `pytest` is run without the `TMPDIR` prefix; a test checks it.

## 5. Lessons

- Check the riskiest assumption before planning around it. The whole stack
  depended on PyObjC working on a very new Python, so it was installed and
  imported before the checklist was written.
- Sprites as text grids avoid an image library and an art tool, and make coat
  colours a palette swap. Cost: drawing by typing characters is slow for big
  frames, which is one reason the cat is 32x32.

## 6. Independent review (2026-11-28)

A second agent that was told nothing about the project read every file and
reported 13 findings. Each was re-run before being accepted; all held.

| Finding | Cause | Fix |
|---|---|---|
| Tests could write temp files outside the repo | `conftest.py` set `TMPDIR` after pytest had already asked Python for the temp folder, and Python caches the first answer | Set `tempfile.tempdir` directly and create the folder; test added |
| The boundary test could not fail for the thing it guarded | It imported only `deskcat/__init__.py`, so a logic module importing AppKit passed | Import every logic module; a second test proves the guard catches an offender |
| Boundary test failed under `PYTHONSAFEPATH=1` | The child process relied on the working directory being on the import path | Pass `PYTHONPATH` to the child; report the error text on failure |
| `data/` in `.gitignore` also hid `deskcat/data/` | Pattern not anchored | `/data/` |
| Setup could fail on an older `python3` or off macOS | No version stated; PyObjC required everywhere | Version note in section 4; `sys_platform == "darwin"` marker |
| Plan gaps | Restore was built but never called at start; the Sleep menu had no method behind it; the click reaction had no art; item 10's hand check needed the launcher from item 11 | Checklist items 6, 8, 9, 10, 11, 13 amended |
| Energy after time away was undefined | "Capping time away" does not give "settles at a mild low" | Time away counts as rest for energy; the mild-low floor is for the later needs |
| Brain tests depended on luck | "Always" and "never" need hard rules, not weights | Thresholds at 20 and 80 written into item 6 |
| Spec contradictions | Coat described as a sprite sheet and as a palette; "Hunger" that falls when hungry; v1 marks missing on saving, the Dock rule and focus | Spec sections 1, 2, 5, 6, 9, 10, 11 corrected; need renamed Fullness |
| Platform claims made from memory | Focus on click, Do Not Disturb, which permission perching needs | Reworded as unchecked; item 10 uses a non-activating panel; checked by hand in item 11 |

Lessons from the review:
- Setting an environment variable inside a test config file is too late for
  anything the test runner reads at startup. Check the effect, not the line.
- A guard test needs its own proof that it can fail. Here a one-line mutant
  (`import AppKit` in a logic module) passed the first version.
- A plan gets the same review as code: three of the findings were features
  that were built in one item and never connected in another.
- Statements about how the platform behaves must be marked as unchecked until
  they are run. A review with no background is good at spotting these.

## 7. Features added after the first spec (2026-11-28)

Five groups were added, all for after v1: a home (furniture, hiding, paw
prints), a cat of its own (personality, growth, bond), hunting (laser dot,
butterfly), reacting to the day (greeting, bedtime, quiet in calls, tap along,
sway) and keepsakes (diary, photo, achievements).

Trade-offs written down with them:
- They went into the existing spec sections instead of new ones, so section
  numbers quoted in the checklist stay valid.
- Bond only rises and personality is rolled once: both follow the earlier rule
  that the cat is never a chore and should feel like one particular cat.
- Growth is the costly one: a kitten needs its own 22 frames. Personality and
  the laser dot need no new art, so they come first in the suggested order.
- Tap along, sway and quiet in calls depend on what macOS exposes. The spec
  says so and sets the limit in advance: if a feature would need to see what
  is typed or heard, it is dropped instead of asking for that access.
