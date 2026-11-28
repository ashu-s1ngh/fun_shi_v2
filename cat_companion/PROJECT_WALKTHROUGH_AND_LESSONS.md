# Project walkthrough and lessons

How the desktop cat is built, why it is built that way, and what was learned.
Updated with every item.

## 1. What it is

A small pixel-art cat that lives on the macOS or Windows desktop in its own transparent
window. Full feature list: `CAT_COMPANION.md`. Work order: `TODO_CHECKLIST.md`.
History: `PROJECT_JOURNAL.md`. The owner's rules: `../PREFERENCES.md`.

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
animations), `deskcat/animation.py`, `deskcat/needs.py`, `deskcat/brain.py`,
`deskcat/world.py`, `deskcat/cat.py`, `deskcat/store.py`,
`deskcat/macos/window.py`, `deskcat/windows/window.py` and a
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
`python3` is older, name a newer one in the `venv` line. Run these from
inside `cat_companion/` (see section 17).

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

## 11. Launcher fixes (item 5c, 2026-11-28)

| Decision | Why |
|---|---|
| Setup is "done" when `.venv/setup_done` exists, not when the `.venv` Python exists | The Python appears before the install runs, so a first run without internet used to leave a half-made setup that was never tried again. The marker is written on the line after a successful install and nowhere else. |
| `-m venv` is simply run again when the marker is missing | Making it over an existing `.venv` is harmless and needs no extra branch. |
| The version is checked by the found Python itself (`sys.version_info < (3, 11)`), before `.venv` is made | No parsing of version text in bash or batch; an old Python is refused before it leaves anything behind. The message shows the version found. |
| Every check in the `.bat` reads `"%errorlevel%"=="0"` | `if errorlevel 1` means "1 or more", so a crash with a negative exit code looked like success. One spelling throughout, held by a test. |
| The `.bat` keeps labels and `goto`, no `( )` blocks | Inside a block `%errorlevel%` is read when the block is parsed, before the command ran. A test refuses blocks. |
| The bash launcher is tested by running a copy in a temp folder with a fake `python3` | A text check shows the lines are there; this shows a failed install really is tried again. The fake keeps it offline and inside the repo. |
| The bash tests skip on Windows even when `bash` is found | There it may only be the WSL starter, which cannot read Windows paths. |
| A failed `-m venv` says "Check that the folder is not read-only" in both launchers (item 5d) | The old `.bat` message told the user to install Python 3.11, but by then the version has already passed its check; the bash one gave no hint. |

## 12. Brain decisions (item 6, 2026-11-28)

| Decision | Why |
|---|---|
| The brain is given `energy` and `hour` as plain numbers | It needs no `Energy` object and no clock, so every rule can be tested with two numbers. Item 8 turns its clock value into the hour. |
| "Always" and "never" are rules, not long odds | Below 20 energy, sleep is the only entry in the table. A weight of zero is taken out before the draw, so "never" does not depend on how the generator rounds. Tests use a rigged generator that always takes the first or last choice. |
| Exactly 20 and exactly 80 fall under the sliding rule | "Below 20" and "above 80" are what the spec says; the edges are tested so they cannot drift. |
| Wander has a time limit (30 s) and `arrived()` ends it early | The world decides when the cat gets there; the limit is only for a cat that never does. |
| At most one change per tick; left-over time is dropped | The app ticks every 0.1 s, and a long gap with the app closed is counted as rest by `Energy.catch_up`, so replaying hours of states would be work for nothing. |
| Inputs are checked on every tick | A bad value is reported at once, not only on the rare tick where a state ends. |
| Energy above 100 counts as 100 | Otherwise the sleep weight goes below zero at night. Same clamp as `Energy`. |
| `weights(energy, hour)` is public | The night doubling and the slide are tested on the numbers themselves, not by counting lucky draws. |

## 13. The two agents (2026-11-28)

Two helper agents, and never more: `platform` (the launchers and the macOS
and Windows window layers) and `logic` (everything plain Python under
`deskcat/`). Each gets one checklist item at a time and only the files of
that item, so they can work at the same moment without touching the same
file. The three docs are written by the main chat after it has read the
change, run the suite and broken a few things on purpose to see the tests
fail. Reviews of one agent's work can go to the other, which has not seen
it. Lesson from the first round: giving each agent the design decisions in
its brief, and asking it to list every place it departed from them, made
the result quick to check.

## 14. World decisions (item 7, 2026-11-28)

| Decision | Why |
|---|---|
| x grows to the right, y is the height above the ground, in screen points | macOS counts up from the bottom of the screen and Windows down from the top. With the ground at y = 0 the logic never needs to know which, and neither does it know about the Dock or the taskbar; each window layer does that one conversion. |
| The position is the bottom-left corner of the cat's box | The art has its feet on the bottom row, so y = 0 is "standing on the ground". |
| The bounds are the values the position itself may take | The caller takes the cat's drawn size off the usable screen area once, so the world needs no sprite size and clamping is two `min`/`max` calls. |
| A start position outside the bounds is clamped, not refused | A position saved on a bigger screen must still load. |
| `walk_toward` returns true once the cat is at the target | Item 8 hands that straight to `Brain.arrived()`. It never steps past the target, so the cat does not jitter around it. |
| Facing turns only when the cat has to move | A cat already at its target keeps looking the way it was. |
| A cat in the air does not walk | Falling and walking at once would need rules nobody asked for. |
| `fall` uses the exact formula for each step and keeps its speed between calls | One big tick and many small ones land at the same moment, so nothing depends on how often the app ticks. |
| The landing is reported by exactly one call to `fall` | Item 8 plays the `land` animation once on that report. Being put on the ground by `move_to` is not a landing. |
| `move_to` sets the fall speed back to zero | A cat picked up in mid-fall and let go starts its new fall from rest. |
| The number check is repeated in `world.py` and `brain.py` | Each agent had only its own files in its round. Small enough to leave; a shared helper can come with item 8 if a third copy appears. |

Lesson from the second round: a deliberate break has to break only the rule
it is about. Taking the speed reset out of `move_to` also stopped a world
from being made at all, so 13 tests failed and proved nothing about the
rule; done again narrowly, exactly one test failed.

## 15. Cat decisions (item 8, 2026-11-28)

| Decision | Why |
|---|---|
| One order of priority: held, in the air, landing, free | Each tick asks the same four questions from the top, so there is no table of "from this state to that one" to keep right. |
| The brain waits while the cat is held, in the air or landing | Its timer is about what the cat chooses to do; being carried is not a choice. Clicks and the menu's Sleep are ignored for the same reason. |
| A tick first spends its time in the animation already showing, then picks the next | A new animation always starts on its first frame, and `land` is seen from first frame to last in full. |
| An action (`pick_up`, `drop`, `nap`, `poke`) shows at once, not on the next tick | A click should be answered now; while asleep the app ticks once a second. |
| `sleep` is always shown facing right | Its "zzz" reads backwards when mirrored. |
| `now` is a local `datetime` | The loop has one anyway for the save file; the cat takes the hour from it and the brain stays free of clocks. |
| `drag_to(x, y)` was added | While held, the cat's position follows the pointer through the world, so it is clamped to the screen and the loop can push it to the window like any other tick. Without it the window layer would have to move the window itself and fight the loop. |
| After a walk the cat sits down one time in three; a poke switches sit and stand | The spec's idle is "stand or sit", and the sit art would otherwise be seen only after a click. Sitting is dropped whenever the cat leaves idle. |
| Dropped exactly on the ground, the cat just stands | No fall, so no landing to play. |
| Energy for a tick is counted by what was showing before it | The time that passed was spent in that state. |

## 16. macOS window decisions (item 10, 2026-11-28)

| Decision | Why |
|---|---|
| `NSPanel` with the non-activating style, not `NSWindow` | A click on it does not bring this app to the front, so the app being typed in keeps the keyboard. |
| Hide-on-deactivate is switched off | A panel hides while its app is not the active one, and this app never is: the cat would vanish. |
| On all Spaces, stationary, out of the window cycle | The cat stays put in Mission Control and is not reached by the window-switching keys. |
| The view wipes itself before drawing | Otherwise the clear parts keep the frame drawn before. |
| The frame is drawn with interpolation off | Hard pixel edges at 2x; smoothing would blur the art. |
| `show_frame` does nothing for the frame already shown | Ten ticks a second, and most show the same frame. |
| `move_to` adds the bottom of the visible screen to y; `bounds()` takes the panel's own size off that screen | This is the one place that turns the logic's "height above the ground" into screen coordinates. Both read the visible frame on every call, so a Dock that moves is followed. |
| The screen is the one with the menu bar, not the "main" one | "Main" means the screen being typed on, so the cat would jump between monitors. |
| A test asks the real `AppKit` whether every name and method used exists | A fake accepts any name, so a misspelling would pass every other test. It runs in a child process that only looks names up. |

Unchecked until a real window is seen in item 11: that clicks pass through
the clear parts, that the panel leaves the keyboard with the app in front,
how it behaves in Mission Control, and that the drawing looks right. So
far `window.py` has only been imported under the real PyObjC; no panel has
been made.

## 17. One folder per project (2026-11-28)

The owner wants more companions and other small projects in this repo, each
in its own folder. The cat moved from the top of the repo into
`cat_companion/`, whole: code, tests, launchers, `pytest.ini`, the
requirements, the spec and the three living docs.

| Decision | Why |
|---|---|
| The folder is called `cat_companion` | It matches the spec's name and says what is inside; `deskcat` stays the name of the Python package. Easy to rename. |
| `PREFERENCES.md` stays at the top | The rules hold for every project. The docs here point to `../PREFERENCES.md`. |
| Each project has its own `.venv`, `pytest.ini`, requirements and living docs | A project can then be built, tested, copied or thrown away without touching its neighbours. |
| The top `.gitignore` keeps what every project shares (`.venv/`, caches); `/data/` moved to `cat_companion/.gitignore` | `/data/` is tied to one folder, and that folder is now the cat's. |
| `.gitattributes` stays at the top | Its line-ending rules for `.bat` and `.command` files go by file name and hold in every folder. |
| The `.venv` was made again, not moved | A `.venv` remembers the full path it was made in. |
| The files were moved with a plain move, with nothing staged or committed | Commits are the owner's. Git sees the old paths as removed and the new folder as new until the owner commits; then it shows them as moves. |
| `REPO_ROOT` in the tests became `PROJECT_ROOT` | It is the project's folder now, not the repo's, and the tests keep temp files inside it. |

Nothing inside the project had to change to keep working: the tests find
their folder from their own location, and both launchers change into the
folder they are in. 320 tests passed before the move and after it.

## 18. Save and restore decisions (item 9, 2026-11-28)

| Decision | Why |
|---|---|
| Every function takes the path; `DEFAULT_PATH` is only a name for the app to use | Tests never go near the real file, and a second companion can keep its own. It is worked out from the module's own place, not from the folder the app was started in. |
| `load` never fails on what is in the file | A save file can be cut short by a crash or edited by hand. A cat that will not start because of it is worse than a cat that forgot its name. |
| Each field is read on its own | One bad value costs one default, not the whole state. |
| `NaN`, `Infinity` and true/false are not numbers here | Python's `json` reads the first two, and `True` counts as 1; any of them would later poison the energy or the position. |
| Energy is checked by the cat's own `Energy` class | One rule for what an energy is, clamping included. |
| Written to `state.json.tmp`, flushed, then moved over the real file | The move is one step for the system, so a crash or a full disk leaves either the old file or the new one, never half of one. |
| A failed save removes the temp file and raises | The store cannot know whether that matters; the loop decides (item 11a: it must not stop a running cat). |
| `save` does not change the state it is given | The saved-at time belongs to the file; nothing changes behind the caller's back. |
| Written as plain ASCII, read as bytes | Any editor and any system reads it back the same; a hand-edited file in another encoding still loads. |
| `seconds_away` is never negative | A clock set back must not un-rest the cat. |
| The version is written and not yet acted on | There is one version. The number is there for the day there are two. |

## 19. Windows window decisions (item W1, 2026-11-28)

Nothing here has run on Windows. The decisions are what the code does; that
Windows then behaves as hoped is unchecked, and the list of what to look for
is under item W1 in the checklist.

| Decision | Why |
|---|---|
| The same class name and the same four methods as the macOS window, held by a test | The loop is written once against "a window". The test reads both source files, so neither system's libraries are needed to run it. |
| One key colour (`#ff00ff`) is made see-through | It is what a `tkinter` window on Windows offers: one colour, fully clear. This is why the art's alpha is 0 or 255 only. |
| A half-clear pixel and a solid pixel in the key colour are refused | The first cannot be shown at all; the second would be a hole in the cat. A test runs every frame of every animation through it. |
| The picture is built at sprite size and enlarged by whole pixels | Hard edges, the same as on macOS. |
| The image is kept on the object | Tk drops an image nobody holds and then shows nothing. |
| `move_to` takes the window's top-left corner to `(x, work bottom - y - side)` | Windows counts down from the top; the logic counts up from the ground. This is the one place that converts. |
| The work area is read through `ctypes` here, on every call | It belongs next to `move_to`, as on macOS, and a taskbar that moves is followed. A failed call raises rather than putting the cat at zero. |
| The name guard reads tkinter's own source file instead of importing it | This Mac's Python has no working `tkinter`. The file is part of the Python install, outside the project folder; it is only read, as importing it would. |

Lesson: when two layers must offer the same thing, a test that compares
them by name is cheap, and it already paid off once: it showed that the
Windows app will need a way to reach its window that the macOS one does not
have yet (see W1's note for W2 and W3).
