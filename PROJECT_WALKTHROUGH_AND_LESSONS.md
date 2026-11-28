# Project walkthrough and lessons

How the desktop cat is built, why it is built that way, and what was learned.
Updated with every item.

## 1. What it is

A small pixel-art cat that lives on the macOS or Windows desktop in its own transparent
window. Full feature list: `CAT_COMPANION.md`. Work order: `TODO_CHECKLIST.md`.
History: `PROJECT_JOURNAL.md`. The owner's rules: `PREFERENCES.md`.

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

Only `deskcat/__init__.py`, `deskcat/sprites.py` (all v1 art: 22 frames in 7
animations), `deskcat/animation.py`, `deskcat/needs.py` and a
placeholder `deskcat/__main__.py` exist so far; the rest are planned in the
checklist.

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

Needs macOS or Windows and Python 3.11 or newer (built and checked with 3.15.2
on macOS; nothing has been run on Windows yet); if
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
Two things make that hold even when `pytest` is run without the `TMPDIR`
prefix. `tests/conftest.py` points Python's temp folder at `.venv/tmp` itself,
and a test checks it. And `pytest.ini` sets `--capture=sys`: pytest's default
way of capturing output opens two temp files before `conftest.py` is loaded,
so they landed in the system temp folder; this way keeps captured output in
memory and opens none (checked by counting temp files opened in each mode:
2 before, 0 after). Still, use the prefix: it costs nothing.

## 5. Lessons

- Check the riskiest assumption before planning around it. The whole stack
  depended on PyObjC working on a very new Python, so it was installed and
  imported before the checklist was written.
- Sprites as text grids avoid an image library and an art tool, and make coat
  colours a palette swap. Cost: drawing by typing characters is slow for big
  frames, which is one reason the cat is 32x32.
- Look at the art, not only at its tests. The tests prove a frame is 32x32
  and uses known colours; only a picture shows whether it is a cat.
- Git stores the "can be run" mark of a file, and a commit can store it
  wrong. `run_cat.command` is in the last commit without the mark, so every
  fresh copy gets a launcher that cannot be double-clicked; the launcher test
  caught it before any work started. Setting the mark in the working folder
  only lasts once it is committed. Run the suite first in every new copy.
- Look at the art on a dark and a light background. The sleep letters were
  fine on light blue and nearly invisible on dark grey until their colour
  was changed.
- Mirroring is free for a cat and wrong for letters. Anything with text in
  it (the "zzz", later emote bubbles with "?" or "!") must not be mirrored.
- When breaking a file on purpose to prove a test can fail, run Python with
  `-B` (or delete `deskcat/__pycache__` afterwards). A change and its undo
  of the same size within one second leave Python using its saved copy of
  the broken file, and the suite fails for no visible reason.
- A deliberate mistake has to be checked too. One "break it" edit added a
  second entry for the same row, which changed nothing, so the suite passed
  and looked as if the test was weak. The test was fine; the edit was not.
- Small time steps do not add up exactly: ten times 0.1 is a hair under 1.
  Anything that asks "has a whole step passed?" needs a tiny allowance, and
  a test that ticks the way the app will (0.1 second at a time).
- A fixed allowance does not cover an error that grows. The first fix for
  the tick problem worked for 22 minutes of one animation and then failed.
  The reviewer found it by ticking for a long time; the test now does too.
- A blind reviewer finds what the author cannot. It was told nothing but
  the folder, the test command and the rules, and found 12 things, all real.
  The author checks what the code is meant to do; the reviewer tries what
  it was never meant to be given (endless time, a missing name, a huge
  number).
- A check that has to leave the repo to prove the repo is never left is not
  a check. Running the suite "without the `TMPDIR` prefix" was itself
  opening two temp files in the system temp folder each time, until pytest
  was told to capture in memory.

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

## 8. Sprite decisions (item 2, 2026-11-28)

| Decision | Why |
|---|---|
| A frame is a tuple of 32 strings | Cannot be changed by accident, can be compared and counted in tests, and prints as the picture it is. |
| All art faces right; `mirror` makes the left version | Half the drawing, and the spec already says left and right are mirrored. |
| Body seen from the side, face turned to the viewer | The side view makes walking readable later; the front face shows both eyes, so a blink is visible at this size. |
| Feet on the bottom row | The window's bottom edge is the ground, so the cat stands on it with no offset to remember. |
| Idle variants are the standing frame with a few rows replaced | The cat is drawn once; a fix to the body reaches every frame. Item 3 does the same where it can. |
| Idle order: stand, tail right, eyes shut, tail left | The tail passes through the middle each way, so the loop has no jump. |
| `to_rgba` fails with `KeyError` on an unknown character | A wrong character is a drawing mistake and should stop at once instead of showing as a hole. |
| 7 palette entries, alpha 0 or 255 | Enough for outline, fur, stripes, cream, eyes and pink; no half-clear colours because of the Windows window. |
| Walk changes only the lower legs (rows 28 to 31) | 24 short rows instead of 6 whole cats, and the body cannot drift between frames. Price: no head bob or tail sway while walking; add later if it looks stiff on screen. |
| Legs move in two pairs (outer, inner), half a cycle apart | Two feet are always on the ground, and each foot slides back one pixel a frame while it is down, which is what makes it read as walking and not as marching on the spot. |
| `ANIMATIONS` maps a name to `Animation(frames, fps, loops)` | One place for item 4 to read, and the tests walk the table, so a new animation is checked the moment it is added. |
| Idle 2 frames a second, walk 10 | Idle is a slow tail sway with a lazy blink; walk at 10 finishes a step cycle in 0.6 s. The app loop ticks 10 times a second, so every speed divides 10: each frame then shows for a whole number of ticks. (Walk was 8 until the review: at 8 every fifth tick repeated a frame.) Guesses until the cat is on screen in item 11. |
| Sit and sleep are whole new frames, not row changes to standing | The body is a different shape in each; only the head rows could be shared, and a full grid is easier to read and fix. |
| Sit moves only the tail tip | A sitting cat is still; one small movement shows it is alive without needing a third pose. |
| Sleep: back rises on every second frame, "zzz" grows over all four | Two things at two speeds from 4 frames: a breath every 2 seconds and a "zzz" every 4. |
| "zzz" in the stripe colour, 4, 5 and 6 pixels wide | The outline colour vanished on a dark desktop, and a 3-pixel "z" reads as an "I". |
| Sleep is shown facing right only | Its letters would read backwards mirrored. Price: a cat facing left turns round as it falls asleep. A way to mirror the cat and not the letters can come with the emote bubbles in phase 2. |
| Sit and sleep at 1 frame a second | Slow poses, and the app loop only ticks once a second during sleep. |
| "Fall and land" is two table entries: `fall` loops, `land` plays once | A fall lasts as long as the drop is high. With two entries the player needs only what it already has (looping and one-shot); one 4-frame entry would need a new "hold here until told" rule. Price: seven names in the table where the spec lists six rows. |
| Dragged is seen from the front, hanging | It is the one pose where the cat is not on the ground, and a front view shows the belly and four limp legs, which reads as "held up" at a glance. It looks the same facing either way except for the tail. |
| Fall and land are made from the standing frame | Fall changes the eyes and legs only; land moves the whole cat down and shortens the legs (`_crouched`). No new body to draw, and the cat cannot change shape between standing, falling and landing. |
| Land: down 3 rows with eyes shut, then down 1 | Reads as hit, then recover; the next frame is plain standing, so the rise slows as it ends. |
| Dragged 5 frames a second, fall and land 10 | A slow swing while held; quick legs in the air; a landing that is over in two ticks (0.2 s). All divide 10, as above. Guesses until item 11. |

## 9. Animation player decisions (item 4, 2026-11-28)

| Decision | Why |
|---|---|
| The player stores time spent, and works the frame out when asked | One number to keep; a big time step, a small one and many small ones all land on the same frame, so nothing depends on how often the app ticks. |
| The time spent is kept within one run of the animation | A looping animation wraps its clock; a play-once one stops it at its end. Rounding errors then stay tiny (0 late frames in 2,000,000 ticks of 0.1 s, about 55 hours, for every looping animation; before, the first late frame came after about 22 minutes), and no time step, however large, can break the step count. |
| An animation with no frames or no speed is an error | It could only divide by zero or run backwards later; better to stop when it is first played. |
| `finished` turns true after the last frame has had its full time | The landing's last frame is seen before the cat goes idle; ending the moment it appears would cut it to nothing. |
| `play` with the current name does nothing | The cat can ask for "walk" on every tick without the legs starting over each time. |
| The table is passed in, with the real one as the default | Tests use a tiny made-up table and stay valid when the art changes. |
| Unknown name or side is an error, and nothing changes | A misspelt name should stop at once, not show the wrong animation quietly. |
| Time going backwards is ignored | A clock change must not run an animation in reverse or make the step count negative. |
| `frame` returns the mirrored frame when facing left | The window layers never need to know about facing; they draw what they are given. |

## 10. Blind review of items 2 to 5 (2026-11-28)

One fresh agent, told nothing about the project: the folder, the test
command and the hard rules (read only, inside the repo, no network, no
window, no history changes). 12 findings. Each was run again before it was
accepted; all 12 were real.

| # | Finding | What was done |
|---|---|---|
| 1 | `run_cat.command` is committed without its "can be run" mark; the docs gave the wrong cause | Docs corrected. The mark is set in the working folder; keeping it needs a commit, which is the owner's call |
| 2 | Both launchers treat "`.venv` exists" as "setup finished" and check no Python version | Item 5c |
| 3 | The player broke on an endless or huge time step | Clock kept within one run of the animation; huge steps capped; tests |
| 4 | The 1e-9 allowance was outrun by rounding error after about 22 minutes | Same fix; a 50,000-tick test; 0 late frames in 2,000,000 ticks |
| 5 | `Player(None)` built a broken player without complaint | Now a `KeyError`, as for any unknown name; test |
| 6 | Idle and dragged art had no content test | Two tests added |
| 7 | Energy only checked its first value; a huge whole number raised the wrong error | `value` is checked every time it is set; huge steps capped; tests |
| 8 | An animation with no frames or a speed of zero or less was accepted; a row number outside the frame was ignored when drawing | Both refused; tests |
| 9 | Walkthrough said macOS only, missed `needs.py`, said a quarter second for landing; walk at 8 a second repeated a frame every fifth tick | Docs corrected; speeds now divide the 10 ticks a second, held by a test |
| 10 | The "no window libraries" test missed an import inside a function | A second test reads the source of every logic module; three more names banned |
| 11 | pytest opened temp files outside the repo before our setup ran | `--capture=sys` in `pytest.ini`; measured 2 before, 0 after |
| 12 | `run_cat.bat` reports a crash with a negative exit code as success; one launcher test needs `bash` | Item 5c |

Checked by the reviewer and found right: all 22 frames (size, palette, no
fur pixel without an outline beside it), the walk cycle, `_crouched`, the
sleep breathing and "zzz", `mirror` and `to_rgba`; the player's looping,
play-once, facing and unknown-name handling; energy's rates, clamping and
`catch_up`; both launchers' syntax, line endings and labels.
