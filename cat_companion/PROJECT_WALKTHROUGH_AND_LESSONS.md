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
  sprites.py        frames as text grids + palettes; the table of animations (v1's seven; "run", which the chasing cat plays; "pounce", five frames played once, which the cat that has won plays); the furniture's palette, the bed, and the table of pieces (the bed alone), read by nothing yet
  animation.py      which frame shows at a given time
  needs.py          energy
  personality.py    three traits (lazy, playful, shy), rolled once and kept
  brain.py          idle / wander / sleep state machine; a chase for a minute when asked (the menu's "Laser dot" asks)
  world.py          screen bounds, walking, falling
  furniture.py      a piece of furniture as plain data: a name, a place on the ground, standing or put away; made put away, can be placed and put away again (used by nothing yet)
  cat.py            ties the above together: Cat.tick(seconds, now, pointer_x=None); a chasing cat runs to the pointer it is handed and shows the run while it runs; when its minute is over it pounces once and sits
  store.py          save and restore as JSON
  loop.py           restore, tick, push to "a window", save (no system code); takes a pointer for the laser dot, starts and stops a chase and asks the pointer on each tick of one
  hand.py           drag or click, worked out from pointer positions (no system code)
  menu.py           what the menu holds and what each entry does; an entry can carry a tick, and "Start at login" is one, shown and turned, when a switch is handed in; "Laser dot" is one too, shown for a loop that can chase; choosing it starts and stops the chase (no system code)
  driver.py         what the system calls: timer tick, mouse, menu choice, quit (no system code)
  __main__.py       launcher: python -m deskcat, picks the layer by system
  macos/            the only place that imports AppKit
    __init__.py
    window.py       transparent floating panel, mouse events
    app.py          the app object and its main menu; makes the timer for driver.py
    menu.py         right-click menu, menu bar item, the name window, the main menu for paste
  windows/          the only place that imports tkinter or ctypes
    __init__.py
    window.py       borderless topmost window with a see-through key colour; says where the pointer is on the screen, and as an x for the cat (app.py hands that to the loop)
    app.py          the Tk main loop; makes the timer for driver.py, wires in mouse, menu and name window; hands the loop the pointer, makes the laser dot, brings it out while the cat chases and takes it along when the cat is sent away
    menu.py         right-click menu (a switch is drawn with its tick), the name window
    fullscreen.py   asks Windows whether an app has the whole screen or the screen is locked; app.py sends the cat away on a yes
    startup.py      asks Windows whether it starts the cat at login, switches that on and off (the user's Run key), and builds the command for it; `LoginSwitch` is those as the one switch the menu takes; app.py makes one and hands it to the menu
    dot.py          the laser dot: a small window with a red disc; made, shown, hidden, put at a place, sent once to the pointer, and a timer of its own that follows the pointer can be started and stopped (app.py makes one)
    piece.py        a piece of furniture's window: as large as the cat's, with a label for its picture; made hidden, and no more yet (app.py makes none)
```

Only `deskcat/__init__.py`, `deskcat/sprites.py` (all v1 art: 22 frames in 7
animations), `deskcat/animation.py`, `deskcat/needs.py`, `deskcat/brain.py`,
`deskcat/world.py`, `deskcat/furniture.py`, `deskcat/cat.py`,
`deskcat/store.py`, `deskcat/loop.py`, `deskcat/hand.py`, `deskcat/menu.py`,
`deskcat/driver.py`, `deskcat/macos/window.py`, `deskcat/macos/app.py`,
`deskcat/macos/menu.py`, `deskcat/windows/window.py`,
`deskcat/windows/app.py`, `deskcat/windows/menu.py`,
`deskcat/personality.py`, `deskcat/windows/fullscreen.py`,
`deskcat/windows/startup.py`, `deskcat/windows/dot.py`,
`deskcat/windows/piece.py`, `start_cat.pyw` and
`deskcat/__main__.py` exist so far. On Windows the app uses the mouse
(W3g), the menu (W3h) and the name window (W3p); none of it has run
on a PC.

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
the cat on its own, so the Terminal window it opened can be closed (a
`.command` file is what macOS offers in place of a Windows `.bat`, and it
always opens one). A second double-click while the cat is there offers to
put it away. What the cat prints goes to `data/cat.log`.

From a Terminal, `.venv/bin/python -m deskcat` starts the cat in that
window; Ctrl-C ends it, with a save. On Windows
`.venv\Scripts\python.exe -m deskcat` starts the Windows layer (written,
never run on a PC). On any other system it only says that the cat has no
window there.

On Windows: double-click `run_cat.bat`. It does the same steps with Windows
paths (`.venv\Scripts\python.exe`, temp files in `.venv\tmp`) and needs Python
3.11 or newer from python.org. It starts the cat on its own with
`pythonw.exe`, which has no console window, and waits up to about ten
seconds for the cat's lock file: when it is seen the launcher says "The
cat is on the desktop." and closes by itself after about five seconds,
otherwise it shows the last 15 lines of `data\cat.log`, says "The cat
could not start." and waits for a key. A cat
started by hand while one is there says so and ends. `start_cat.pyw` next to it is not for the hand: Windows runs it at login once "Start at login" is on (section 63; not wired yet). A second double-click while a cat is running
says "The cat is already on the desktop." and asks: S and Enter tells the
cat to go (it saves and ends within about a second), Enter alone leaves it
there. After S the launcher waits up to about ten seconds and says "The
cat was put away." or "The cat did not go away." The launcher is
complete in code (item W2b, ticked 2026-11-29).
It has not been run yet: there is no Windows
machine here, so the tests only read its text (Windows line endings, every
`goto` has a label, it never closes without waiting).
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

The agents belong to the chat that started them; a new chat cannot reach
the old ones, so it starts its own two once, with the same names and
roles, and reuses them (done again on 2026-11-29 in the checkout
`fun-shi-work`). When no plain-Python item is open, `logic` reviews
`platform`'s work read only (section 29).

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

## 20. Loop decisions (item 11a, 2026-11-28)

`deskcat/loop.py` is everything about running the cat that does not depend
on the system. A window layer adds a timer and calls `start(now)` once,
`tick(now)` at the rate the loop asks for, `refresh()` after a mouse event,
`screen_changed()` when the screen does, and `quit(now)` at the end.

| Decision | Why |
|---|---|
| Time comes only from the `now` handed to each call | Tests never sleep, and how often the timer really fires does not matter: the loop takes the difference between two `now` values. |
| A gap of more than 2 seconds (`LONGEST_TICK`) is not played as one step | That is the computer asleep, an open menu or a stalled app. Hours fed into one step would walk and tire the cat for a time it stood still on screen. |
| Such a gap counts as rest, then one ordinary tick follows | Time away counts as rest everywhere else too. The ordinary tick means a timer the system slows down gives a slow cat, not a frozen one. |
| A clock that stands still or goes back moves nothing, and both clocks (tick and save) restart from the new time | Otherwise the cat would stand still until the old time came round again. |
| `rate` is worked out from `cat.asleep` on every read | A poke or a pick-up wakes the cat between two ticks. |
| `refresh()` pushes frame and position with no time passing | The app calls it after a mouse event, so a dragged cat follows the pointer between ticks. `start` and `tick` use it too. |
| The window is shown only after the first frame and position | It never shows up empty or in the wrong spot. |
| A failed save is kept in `save_error` and tried again a minute later | A full disk must not stop the cat, and trying on every tick would hammer it. |
| `quit` never raises | It runs while the app is closing, where an error has nowhere to go and could leave the app half closed. The last good save is still on disk. |
| Calls in the wrong order do nothing; a quit before a start never writes | A quit that wrote defaults over a good file would lose the cat. |
| Only `OSError` and `ValueError` are caught, for saves and screen reads | Those are what a disk and a screen can do. Anything else is a bug and should show. |
| A screen that cannot be read leaves the cat inside the old bounds (`screen_error`) | Better a cat in yesterday's screen than no cat. A `start` that cannot read the screen does raise: there are no old bounds yet. |

Known and left alone: at a daylight-saving jump forward the cat gets one
hour of rest. A window whose `move_to` raises inside a tick is not caught
by the loop (see W2 and item 10b).

## 21. Hand and mouse decisions (item 12, 2026-11-28)

Nothing here has been tried on a real window; the list of what to look for
is under item 11d.

| Decision | Why |
|---|---|
| The drag-or-click rules are plain Python in `deskcat/hand.py` | They are the same on both systems, so they are written and tested once; W3 only converts Tk's pointer and calls the same three methods. |
| `Hand` gets the pointer's position, in the logic's coordinates | Each window layer converts its own events at one place, as it does for `move_to`. |
| A press becomes a drag after 4 points of travel from where it went down | A hand is never perfectly still on a click. |
| The grab offset is taken at pick-up, not at the press | A cat that walked on in between is picked up where it is and does not jump. The cost: the cat lags the pointer by the first movement, a few points. |
| A second press during a drag is ignored | It means a release was lost; the next release still drops the cat. |
| `Hand` only talks to the cat and never moves the window | One place pushes the cat to the window: the loop. The app wraps the hand and calls `Loop.refresh()` after each event. |
| The window has one new method, `set_hand(hand)`, taking anything with `press`, `move`, `release` | The app can hand over a wrapper, and tests a recorder. |
| The pointer is read from the screen, not from the mouse event | An event counts from the window, and the window itself moves during a drag. |
| A press on a fully clear pixel of the shown frame is ignored | macOS is believed to pass such clicks to what is underneath by itself; if it does not, at least the empty corners of the square cannot grab the cat. |
| `acceptsFirstMouse_` is true | The panel is never the key window; without it the first click could be spent on choosing the window. |
| The Windows window does not get `set_hand` yet; the twin test lists it in `WAITING_FOR_W3` | W3 cannot be checked here. The list cannot go stale: the test fails while it holds a name the Windows window has. |
| The name test sets aside only calls written as `.hand.<name>(...)`, and demands they are exactly `press`, `move`, `release` | They are not AppKit's. Every other name, the new `NSEvent` ones included, is still asked of the real AppKit. |

Lessons from this round:
- Check what the agents could not. Loading the view under the real PyObjC
  (no window, no app) showed that the four mouse methods are accepted. The
  same check found something older: this session has no screen, and
  `NSScreen.screens()[0]` on an empty list ends the whole process instead
  of raising. A fake that always has a screen would never have shown it.
  It is item 10b.
- A check script must use the thing the way a person would. A first try
  moved the pointer 300 points in one step and the cat seemed not to
  follow; that was the grab-offset rule, not a fault. With small steps the
  cat was carried, dropped, fell, landed and was saved.
- A full disk stops everything at once, the agents included. Both had only
  read by then. Before the retry the tree was checked for files cut short.

## 22. No screen (item 10b, 2026-11-28)

| Decision | Why |
|---|---|
| Count the screens with `len()` before taking the first one | Asking macOS's empty list for its first entry ends the whole process at once; there is nothing to catch. `len()` is the one call seen to work on it. |
| No screen is an `OSError` from `bounds()` and `move_to()` | The loop already keeps the cat inside its old bounds on an `OSError` from a screen change, and the Windows window raises the same. |
| A mouse event with no screen does nothing | It runs inside a method AppKit calls, where an error has nowhere to go. A lost release is already handled by `Hand`. |
| The loop is not changed; each system's timer catches `OSError` around tick and refresh | The cat's own state has moved on, only the push failed, and the next tick pushes again. |
| The fake's empty screen list fails the test on anything but `len()` | A Python list raises a catchable error where the real one kills the process, so an honest fake has to be stricter than Python. |
| One test asks the real AppKit, in a child process | It is the only test that meets the real empty list (here) or a real screen (on the owner's Mac). |

## 23. macOS app decisions (item 11b, 2026-11-28)

Nothing here has run with a screen; the list of what to look for is under
item 11d.

| Decision | Why |
|---|---|
| One way in: `run(path=None, clock=datetime.now)` | The save file and the clock are the two things a test must replace. The real clock is read nowhere else. |
| An accessory app, made before the window | No Dock icon and never the app in front, so the cat never takes the keyboard. |
| The driver is a plain Python class; AppKit gets its methods as blocks | No class of AppKit's is derived, so the "every method name is an Objective-C one" rule does not arise, and the driver is tested without AppKit's help. |
| The window gets the driver, not the hand | After each mouse event the driver calls `loop.refresh()` (a dragged cat follows the pointer between ticks) and looks at the rate again (a click wakes a sleeping cat). |
| A block timer in the common run loop modes, re-made only when the rate changes | A timer cannot change speed. The common modes keep the cat moving while a button is held or a menu is open. |
| `OSError` around tick, refresh and screen change is swallowed | It means there is no screen right now (item 10b). |
| Any other error in a callback prints its traceback, saves and ends with code 1 | It must not go into AppKit, and swallowing it would hide a bug behind a cat that looks fine. |
| The save hangs on the will-terminate notification | Every way the app ends by itself comes through there: Quit (item 13), logging out, and the signals. |
| Ctrl-C, `kill` and a closed Terminal window ask the app to terminate | Otherwise none of them would save. Python runs the handler at the next tick, a second at most. |
| No screen at the start: one plain sentence, code 1, the app is not run | There are no old bounds to fall back on. |
| Another system gets the message with code 0 | Nothing broke, and both launchers would add "stopped with an error" under a message that already says what is so. |

Lessons:
- The one real run that was possible here was worth doing: with no screen,
  `python -m deskcat` made the real app and panel and ended with the plain
  sentence and code 1. It was done in a child process with a time limit,
  and only after counting the screens (zero), so nothing could appear on
  the owner's screen.
- Proving the no-screen test means crashing a child process on purpose.
  macOS may write a crash report for that outside the project folder.
  That happened four times today (finding it, the agent's proof, two of
  my own checks).

## 24. Launcher decisions (item 11c, 2026-11-28)

| Decision | Why |
|---|---|
| One file, no `.app` bundle | A sync commit has dropped the launcher's "can be run" mark before. A bundle's inner script would break the same way, and silently. |
| The cat is started in a session of its own, by the venv's Python | The app re-installs its own handler for "the Terminal closed", so `nohup` alone would not keep it alive. macOS has no `setsid` command; Python's `start_new_session` does the same. |
| Output goes to `data/cat.log`, the process number to `data/cat.pid` | A cat with no Terminal has nowhere else to say why it stopped, and the next start must be able to find it. Both are inside the project folder and git-ignored. |
| The launcher waits up to 2 seconds for an early end | A cat that cannot start ends at once; that is the one moment the window is still there to show why. |
| One cat only, found by its process number and its command line | Two cats would share one save file. A stale number may belong to another program by now, so the command line is read too, in full (`ps -ww`). |
| A second double-click offers "Press S to put the cat away" | Until the menu's Quit exists (13b) there is no other way to stop a cat that has no Terminal. S is a plain `kill`, which saves. |
| The launcher does not close its own Terminal window | It cannot be made certain to hit only this window. With exit code 0, Terminal's own setting closes it, if the owner has set "close if the shell exited cleanly"; otherwise the window stays with "[Process completed]" (put right 2026-11-29, section 29). |
| Messages say "the cat" | Its name can change (item 13). |

## 25. Menu and name decisions (item 13a, 2026-11-28)

| Decision | Why |
|---|---|
| What the menu holds and does is plain Python in `deskcat/menu.py` | The macOS and the Windows menu must be the same. One list and one `choose` make it so; each system only builds its own menu from the list and hands back a key. |
| `Menu` is given the two things only a window layer can do: ask for a name, end the app | Everything else is the loop's and the cat's. Tests pass in two recorders. |
| The Settings entry reads "Name...", its key stays `settings` | In v1 it sets the name only, so the title says what it does; the key is ready for when it grows. |
| `entries` is read each time the menu opens | A later entry may depend on what the cat is doing. |
| An entry that is not enabled does nothing; an unknown key raises | The first is the user's click on a grey line, the second a mistake in the window layer. |
| One rule for a name, `store.clean_name`, used by the file and the menu | They cannot disagree. A name is one line: breaks, tabs and runs of spaces become one space, unseen characters are dropped, 1 to 40 characters are left. A longer name is refused, not cut. |
| `rename` saves at once; a failed save keeps the name and does not raise | The owner just typed it. It goes into the file with the next save, and `save_error` holds the reason. |
| Quit only calls `end()` | The save on the way out belongs to the window layer's will-terminate path, as on every other way out. |

Lessons from this round:
- A test can pass for the wrong reason. "A greyed-out entry does nothing"
  passed with the check removed, because Feed and Play have nothing to do
  yet anyway. Removing the check on purpose showed it; a test that greys
  out Sleep, Name and Quit now holds it.
- The launcher could be run for real here, whole, because with no screen
  the cat ends at once: setup, start, the "could not start" path and the
  exit code were all seen, not only faked.

## 26. Driver decisions (item W2a, 2026-11-28)

`deskcat/driver.py` is what the system calls while the cat runs. It began
as `_Driver` inside the macOS app (section 23) and moved out when it turned
out to use nothing of macOS except the timer.

| Decision | Why |
|---|---|
| One `Driver(loop, hand, menu, clock, set_timer)` for both systems | The timer tick, the mouse, the menu choice and the quit behave the same on macOS and Windows because they are the same code. |
| The window layer supplies `set_timer(rate)`; the driver makes no timer | Making a timer is the one thing that differs (`NSTimer` there, `root.after` here). |
| `follow_rate()` sets a timer the first time and on a change only | A timer cannot change speed, and re-making it on every tick would drift. |
| No screen (`OSError`) is swallowed; any other error prints, saves and ends with code 1 | As in section 23. Nothing may go back into the system that called. |
| The process ends whatever goes wrong while reporting | Started without a console (`pythonw`) there is nowhere to print to, and printing itself can fail. The save is still tried. |
| The exit is `os._exit`, looked up when called | Tests replace it, and the constructor stays at five arguments. |
| The menu gets the clock, not a time | A name is saved after the owner has typed it, which can be a minute after the menu was opened. |
| The driver does not refresh after a menu choice | `Menu` does where an entry changes what is seen (Sleep). After Quit the window may be gone. |

## 27. macOS menu decisions (item 13b, 2026-11-29)

Nothing here has been seen on a screen; the list of what to look for is
under item 11d.

| Decision | Why |
|---|---|
| One `NSMenu`, used at the right click and in the menu bar | Two menus could drift apart. |
| The entries are read again each time the menu opens (`menuNeedsUpdate_`) | 13a's rule: a later entry may depend on what the cat is doing. |
| AppKit's own enabling is switched off and each item is set from its entry | Left on, AppKit decides by itself which items can be chosen, and Feed and Play would not be grey. |
| A small target object with two methods is the only class derived from AppKit's | A menu item needs a target and an action. Everything else stays plain Python. The `CatMenu` keeps the target and the menu bar item alive; `run()` keeps the `CatMenu`. |
| The right click uses the view's own menu, and returns none on a clear pixel | AppKit opens it in the right place by itself; the clear corners behave as for the left button. |
| The menu bar shows a cat face, not the name | A name can be 40 characters, and a fixed sign needs no update after a rename. |
| The name window is a standard alert with a text field | The least code that gives a field, OK and Cancel. |
| The app comes to the front for the name window and gives the keyboard back after | Only the app in front gets the keyboard, and the cat's app otherwise never is. |
| A refused name gets a beep and the window again, with the text kept | `Menu` gives no sign that a name was refused; this way what comes back is always kept. |
| `set_menu` is on the macOS window only for now | As with `set_hand`: W3 adds both to the Windows window. |

Lessons from this round:
- A real menu can be checked without a screen. A real `NSMenu` built by
  `CatMenu` had the right items greyed out, and choosing Sleep through it
  reached the driver. The first try showed nothing chosen: a menu sends
  its action through the app object, and the check had made none. That
  was a fault in the check, not in the menu.
- When a second caller appears, move the code, do not copy it. The driver
  was 60 lines in the macOS app; moved before the Windows app was begun,
  it cost one small item and took six tests with it.

## 28. Windows app decisions (item W2, 2026-11-29)

`deskcat/windows/app.py` is the twin of the macOS app (section 23): it
makes the window, the loop, the hand, the menu and the driver, supplies
`set_timer`, and runs Tk's main loop. Nothing here has run on a Windows
PC, and this Mac's Python has no tkinter, so every test uses a fake Tk
main loop with its own clock.

| Decision | Why |
|---|---|
| The app gets the Tk root from `tk_root(window)`, a function of the window's module | Tk's timers and main loop hang on the root, but the two `CatWindow` classes must keep the same public methods (a test holds them to it). |
| One `after` brings the next tick, and it is set before the tick runs | An `after` fires once. Set first, one bad tick never stops the cat for good. |
| A change of rate takes back the `after` that is waiting and sets a new one | The tick itself can ask for another rate (the cat falls asleep); taking back exactly the one just set leaves one timer, never two and never none. |
| The work area is read once a second by a second chain of `after` | Tk tells nobody when the taskbar moves. Counting ticks would need the rate to know what a second is, and the tick timer is re-made at every change of rate. |
| What is compared is `window.bounds()`, read once before the start | It is what the loop uses. Read before the start, a change in between shows as one extra call, never a missed one. |
| New bounds are remembered only once the loop has taken them | A change the loop could not read is handed over again a second later. |
| Quit, a request to close, Ctrl-C, SIGTERM and SIGBREAK only end the main loop; the one save comes after it | One way out, so the save cannot be forgotten or done twice. |
| `WM_DELETE_WINDOW` is answered with the same way out | Left alone, Tk destroys the window itself on Alt-F4 or a plain `taskkill`, before the save. With `pythonw` (W2b) there is no Ctrl-C, so this is the way to put the cat away. |
| What Tk calls here that is not the driver's is wrapped by `own` | No error may go back into Tk. As in the driver, such an error means something is broken: it is shown, the cat is saved, the exit code is 1. |
| The mouse, the menu and the name window came later | W3g (section 47), W3h and W3p (section 48). Until then `ask_name` gave None and the other menu choices reached the cat through the driver alone. |
| `app.py` imports neither tkinter nor ctypes | It only holds the root the window made. |

Lesson from this round: a test helper that plays a script against a fake
main loop must fail when the script is cut short. One switched-off line
("the next `after` is not remembered") first passed every test, because
an unexpected `quit()` ended the script early and the checks after it
were skipped without a word. The helper now demands that the script
reaches its last line unless the test says it ends early.

## 29. Item 11d's list checked without a screen (item 11e, 2026-11-29)

The owner's first look (11d) holds 43 separate claims about a real
screen. The agent `logic`, which had not written that code, went through
all of them read only. "Ran" means the real AppKit with no screen (the
panel never shown or moved, no status item, no alert) or the real logic;
"memory" means what is known of macOS, not something run here.

How the real app was run with no screen: `deskcat.macos.app.AppKit`
replaced by a stand-in whose app object has its own bounded `run()`,
`CatWindow` by a subclass with its own `bounds`, `move_to` and `show`,
and `add_to_menu_bar` doing nothing. That reaches the real timer in
three run-loop modes, the real menu, real mouse events and the signals.

| # | Claim | Mark | Basis |
|---|---|---|---|
| 1a | wanders | backed: first 5 minutes at noon are 120 s idle, 121 s walk, 59 s sit | ran |
| 1b | naps | not as said: no nap by day before minute 10 (energy must fall to 80 first; a restart counts as rest) | ran |
| 2 | clicks pass through the clear parts | needs a screen: nothing sets `ignoresMouseEvents`; the guard in the view only swallows the click | memory |
| 3 | clicking the cat takes no typing | backed: the panel cannot become key, the app is an accessory | ran, memory |
| 4 | on every Space | not as said: every desktop Space, not over a full-screen app (as the spec asks) | ran, memory |
| 5 | restart brings it back | backed: quit at x 699, next start moves the window to (699, 0) | ran |
| 6 | a click sits it down or stands it up | backed, with a real mouse event | ran |
| 7 | a click wakes it | backed; the timer goes back to 10 a second | ran |
| 8 | the first click already works | backed: the view accepts the first mouse | ran, memory |
| 9 | press and small move picks it up | backed, with real events | ran |
| 10 | follows smoothly | backed: one refresh for each mouse event costs 59 µs; the feel needs a screen | ran |
| 11 | held by the spot it was taken by | backed: pointer minus corner stayed (35, 15) over 40 moves | ran |
| 12 | let go in the air: falls and lands | backed: fall, land, idle; 195 points in 0.60 s | ran |
| 13 | clear corners cannot be grabbed | backed | ran |
| 14 | also on Retina | backed: drawn into a 2x bitmap, 0 wrong pixels | ran |
| 15 | also with the Dock at the side | backed by the arithmetic; what `visibleFrame` gives is memory | memory |
| 16 | normal speed | backed: 180.7 points in 3.02 s on the real timer | ran |
| 17 | no Dock icon | backed; an icon may flash at the start | ran, memory |
| 18 | keeps moving while held | backed: 10 ticks a second while the mouse is tracked | ran |
| 19 | still normal speed after minutes | needs a screen (App Nap) | memory |
| 20 | Ctrl-C ends it within a second | backed: saved, exit 0, 0.05 s; asleep 0.79 s | ran |
| 21 | then back where it was | backed, as 5 | ran |
| 22 | the same after closing the Terminal window | backed: saved, exit 0; Terminal asks first | ran, memory |
| 23 | Dock moved: cat back on screen | needs a screen: whether the notice is posted for a Dock move | memory |
| 24 | screen size changed: back on screen | backed: notice posted by hand, bounds read again | ran, memory |
| 25 | double-click: the cat appears | backed by the fake tests | memory |
| 26 | the cat stays when the window is closed | backed: its own session, no terminal | ran |
| 27 | second double-click: already there | backed: the real Python keeps its number and "-m deskcat" in `ps` | ran |
| 28 | S puts it away | backed: saved, exit 0 | ran |
| 29 | next start back where it was | backed, as 5 | ran |
| 30 | what is left of the Terminal window | not as said: it stays, with "[Process completed]" | memory |
| 31 | right click on the cat opens the menu | backed: the real event gets the menu | ran, memory |
| 32 | right click on a clear corner does not | backed | ran |
| 33 | cat face in the menu bar, same menu | needs a screen | memory |
| 34 | Feed and Play grey | backed, on the real menu | ran |
| 35 | Sleep puts it to sleep | backed, through the real menu | ran |
| 36 | the name field takes typing at once | needs a screen | memory |
| 37 | a new name is kept after a restart | backed | ran |
| 38 | an empty name beeps | backed by the fake tests | memory |
| 39 | typing goes back afterwards | needs a screen | memory |
| 40 | moves while the menu is open | backed: 10 ticks a second | ran |
| 41 | moves while the name window is open | backed: 10 ticks a second | ran |
| 42 | Quit ends it, restart brings it back | backed: through the real menu | ran |

Faults found on the way, each now an open item: "Hide Others" may hide
the cat (10c); one launcher path has no test and `PYTHONSAFEPATH=1` stops
the start (11f); the guard for "no app in front" is held by no test
(13c); no paste in the name window (13d). The main chat ran these again:
the guard removed, 31 tests still pass; `canHide()` True and `mainMenu()`
None on the real objects; "No module named deskcat" with
`PYTHONSAFEPATH=1`; no test names "did not go away".

Lessons from this round:
- A list of things to look at by hand is worth checking before the look.
  Three of its lines would have looked like faults and were only wrong
  wording, and four real gaps were found without a screen.
- Much of a real app can be run with no screen if the three calls that
  need one are replaced and the rest is left real.
- A venv made by hand has no `.venv/setup_done`, so the first
  double-click would set everything up again. One real run of
  `run_cat.command` here (no screen: it says so and ends) wrote the mark.

## 30. Review of the Windows app, and a guard given its test (items W2c and 13c, 2026-11-29)

Item 13c added the one test that holds the "no app in front" guard in
the macOS name window (section 29). With the guard removed it is the only
test that fails.

Item W2c: the agent `logic` read the Windows app (section 28) without
having written it, and ran the real `Driver` and `Loop` under it against
the tests' fake Tk. Nothing in it has met a real Tk, so half of the
findings are "from memory", with how sure the agent was.

| Finding | Basis | What was done with it |
|---|---|---|
| Timers: over 4000 random steps always exactly one tick timer and one watch; no path saves twice; three seconds without a work area stop nothing | ran | Nothing to do. |
| The read of the work area before the start is held by no test | ran, and again by the main chat | Item W2d. |
| "Ask to quit first, then show the error" is held by no test; an error while the error is shown gets out of `own`, and on a real Tk the save may then be skipped | ran on the fake; the real Tk part is memory | Item W2e. |
| Under `pythonw` every message is lost, nothing breaks | ran, with `sys.stderr` set to None | W2b's log file. |
| Closing the console window most likely does not save | memory, about 75% | No code (below). The claim under W2 is put right. |
| `taskkill` without `/F` and Alt-F4 are not sure to reach the save | memory, about 65% | Lines to try on a PC. W2b depends on the first. |
| A blurred cat with display scaling; about 9 ticks a second | memory, about 60% | Lines to try on a PC. |
| SIGTERM never arrives from outside on Windows | memory, about 90% | Harmless; left. |

| Decision | Why |
|---|---|
| No code for "the console window was closed" | The launcher will start the cat with `pythonw` (W2b), which has no console to close. Only someone running `python.exe -m deskcat` by hand meets it, and the save every minute covers them. A console handler through `ctypes` would be code that can only be tried on a PC, for a case the owner's way of starting never reaches. |
| W2d and W2e are two items, not one | W2d is one test. W2e changes code. The owner's rule (made stricter today): a task that is even a little too big is split, and one is done at a time. |

Lessons from this round:
- A review by the agent that did not write the code found two defences
  that 41 switched-off lines by the writer had not: the writer switches
  off what it thought of defending, and a reader swaps the lines the
  writer took for granted.
- While checking a suspicion ("is the `finally` in `ask_name` held by a
  test?") the check script itself failed for its own reason. A check
  that fails for a reason of its own proves nothing either way; what was
  kept is only what was seen: no test makes the name window fail, and 32
  tests pass with the reset limited to the path without an error (13e).

## 31. Two small follow-ups from the reviews (items W2e and 13e, 2026-11-29)

| Decision | Why |
|---|---|
| W2e was cut in two before it went out; the save after a failed main loop is W2f | The owner's rule: a task that is even a little too big is split and one part is done at a time. The two parts touch different ends of `run()`. |
| In `own` (Windows app) the error is shown inside `contextlib.suppress(Exception)`, after quit is asked | Showing can itself fail (a log that cannot be written). The driver's `_fail` has the same rule: whatever goes wrong while reporting, the rest still happens. Quit first, so a failed showing cannot stop the way out. |
| 13e is a test only; `ask_name` is unchanged | Its `finally` was right, it was only held by no test. |
| 13e went to `logic`, though the file is `platform`'s | `platform` was busy in the Windows app. What matters is that the two never touch the same file in the same round. |

Lesson: to show that a `finally` is needed, the break has to keep the
path without an error the same (here: `return` in the loop becomes
`break`, `finally` becomes `except ... raise` and `else`). A check added
inside the `finally` instead tripped another test, the one that holds
every name against the real AppKit, and so proved nothing about this one.

## 32. The save after a failed main loop, and a launcher path given its test (items W2f and 11f, 2026-11-29)

| Decision | Why |
|---|---|
| On Windows `driver.quit()` stands in a `finally` after the main loop | The save is the one thing that must happen on every way out, also when Tk's main loop itself fails. |
| The main loop's error goes on up out of `run()`; nothing new reports it | Python shows it and ends with code 1 by itself. A second way of reporting would be more code that can only be tried on a PC. |
| On that path the root is destroyed inside a guard | A window that cannot be closed any more must not take the place of the error that matters. On the normal way out nothing changed. |
| No item for `root.quit()` failing inside `own` | It only sets a mark in Tk; it can fail only when Tk is already gone. |
| 11f was cut in two before it went out; the `PYTHONPATH` line is 11g | The owner's rule on tasks that are a little too big. One half is a test only, the other changes the launcher. |
| The test for "the cat did not go away" puts a fake `sleep` on its path | The launcher waits 50 times a tenth of a second. The fake returns at once and writes down what it was asked for, so the test takes half a second and still checks the 5 seconds. |

Lesson: a fake for a wait should count the waiting, not just skip it.
The count (50 times `0.1`) is what caught the launcher's wait cut down
to half a second.

## 33. "Hide Others", and the start on Windows given its test (items 10c and W2d, 2026-11-29)

| Decision | Why |
|---|---|
| The macOS panel is told it cannot be hidden (`setCanHide_(False)`) | "Hide Others" in any app would, as far as is known, hide the cat too, and an app with no Dock icon has no plain way to bring it back. Done before the owner's first look because it is one line and can do no harm; whether it works is seen there. |
| No new test for it; three existing ones were widened | The panel's settings are already held by a table of settings, by a list of every call made on the panel, and by the names checked against the real AppKit. |
| W2d's test moves the taskbar inside `show()` | `show()` is the last step of `Loop.start`: the one moment at which the loop has read the old work area and the app has not yet looked again. The test first proves the change fell there (the cat stands at the old centre). |

Lesson: a test that lists every call made on an object fails for any
new call. That is what it is for, and it is the first place to look when
a small change breaks a test that seems unrelated.

## 34. The Windows launcher: a file held open and a file to ask with (items W2g and 11g, 2026-11-29)

Item 11g: `run_cat.command` now puts its own folder first on the cat's
`PYTHONPATH` and keeps what was there behind it, so a shell with
`PYTHONSAFEPATH=1` still finds the cat. Only the cat gets it, not the
setup.

Item W2g: the agent `logic` went through what the macOS launcher does,
step by step, and what the Windows way of each step would be. None of it
can be run here; every Windows fact below is from memory, with how sure
the agent was. From that list the launcher item W2b was cut into nine
small ones (W2h to W2p).

| Decision | Why |
|---|---|
| On Windows no process number and no `taskkill` | `start` gives no number. A number taken from outside is most likely (85%) that of the venv's small starter, not of the Python that owns the window. `tasklist` shows no command line, so "is it really a cat" cannot be asked the macOS way. A plain `taskkill` is only about 55% sure to reach a borderless Tk window. |
| The cat says "I am here" by keeping `data\cat.lock` open | Windows does not let a file be deleted while a program holds it open (90%). So the launcher tries to delete it: still there means a cat lives. A cat that died leaves a file that can be deleted, so there is no stale mark to clean up. |
| The cat is asked to go with `data\cat.stop`, which it looks for once a second | The once-a-second look exists already (section 28). Ending the main loop is the one way out, so the save follows. |
| A cat with no console opens its own log | A `.bat` cannot surely send the output of `pythonw` to a file (60%). Opened by the cat itself, first thing in `main()`, it also catches a failed import. |
| What can be Python is Python, the `.bat` stays simple | Python is tested for real here; batch is only read as text. Four of the nine parts are Python. |
| S needs Enter on Windows (`set /p`) | `choice` needs no Enter but answers 1 or 2, never 0, and the `.bat` tests hold every check to `"%errorlevel%"=="0"`. |
| Nine parts, the batch ones one at a time | The owner's rule on tasks that are a little too big. Four parts need nothing else; the four batch parts change the same file. |

Lesson: before cutting a big item up, list what the finished thing on
the other system does, step by step, and ask of each step whether the
obvious way carries over. Here the obvious way (copy the macOS
launcher's process number) would have failed on a PC in three places.

## 35. The Python half of the Windows launcher (items W2i, W2j, W2k and W2l, 2026-11-29)

Four small pieces, so that the `.bat` can stay simple (section 34).

| Piece | Where | How it works |
|---|---|---|
| Own log (W2i) | `deskcat/__main__.py`, `log_to_file(clock=None)` | Started with `pythonw` there is no console and `sys.stderr` is None. Then, first thing in `main()` and before a window layer is loaded, `cat.log` next to the save file is opened for adding, a line at a time, and both streams point at it. The first line is the same "--- started ... ---" the macOS launcher writes. With a console nothing happens. A log that cannot be opened stops nothing. |
| No tkinter (W2j) | `deskcat/__main__.py`, `NO_TKINTER` | In the `win32` branch an `ImportError` named `tkinter` or `_tkinter` gives one sentence and code 1. Any other import error comes out as it is, and `app.run()` is outside the `try`. |
| "I am here" (W2k) | `deskcat/windows/app.py`, `run`, `_here`, `_leave`, `LOCK` | `run()` is now a wrapper: open `cat.lock`, call `_stay()` (the old body), let the lock go in a `finally`. So the lock is held until after the save and after the window is gone, whichever way out. No lock is no reason for no cat. |
| "Please go" (W2l) | `deskcat/windows/app.py`, `_cleared`, `STOP`, `watch` | The once-a-second look asks for `cat.stop` first; found, it is deleted and the main loop ends, so the save follows. One left from before is deleted before the lock is opened; one that will not go means the cat does not start, and says why. |

Decisions:

| Decision | Why |
|---|---|
| `datetime` and `store` are imported inside `log_to_file` | A test holds the top of `__main__.py` to two imports, so that starting the cat loads nothing early. |
| The old stop file goes before the lock is opened | Whoever writes a stop file has seen the lock first. Cleared before the lock exists, a fresh one is never taken for an old one. |
| "Cannot be deleted" means "still there after trying" | A delete also fails where there is no file or no folder; that must not stop the cat. |
| The lock file is deleted after it is closed, quietly | Tidy, and harmless when it fails: the next start opens a leftover one again. |
| A full disk after the log is open is not guarded | Rare, and guarding every `print` is more code than the case is worth. |

Lessons:

- A test that holds code to its exact lines stops the next honest
  change. The `win32` branch test was loosened to its purpose before the
  round, with a break to show it still bites.
- pytest with `--capture=sys` puts its own streams back when a test body
  starts, so "no console" set in a fixture is lost. The tests in
  `tests/test_main.py` set it inside the body, with `no_console()`.
- A break that makes the cat always write its log made other tests
  write a real `data/cat.log` in the project folder. Breaks belong in a
  scratch copy under `.venv/tmp`.
- Still only believed, for the owner's first look on a PC: Windows
  refuses to delete a file that a program holds open.

## 36. The `.bat` starts the cat on its own; a review; W3 cut up (items W2h, W2m, W2r and W3a, 2026-11-29)

**The launcher (W2h, W2m).** Under `:run`, `run_cat.bat` now puts its
folder first on `PYTHONPATH` (two one-line `if` checks, because the
`.bat` rules allow no `( )` block; the order of the two matters), looks
for `.venv\Scripts\pythonw.exe`, starts the cat with `start ""`, says
that the cat is on the desktop, waits about five seconds with `ping`
(`timeout` fails in a window with no keyboard) and closes. `start`
gives no exit code, so the launcher no longer knows whether the cat
came up; item W2n will ask the lock file. The rule "the window never
closes without a key" is now "every `exit /b 1` follows a `pause`".

**The review of the lock and the stop file (W2r).** No fault in the
code. 46 breaks, 40 failed a test. What the other 6 showed, each run
again by the main agent:

| # | Finding | Kind | Now |
|---|---|---|---|
| 1 | Close and delete of the lock can be swapped unseen; on Windows the delete would then fail every time | test gap | W2s |
| 2 | The lock may be let go for `Exception` only; Ctrl-C out of the main loop is not held by a test | test gap | W2t |
| 3 | The "full disk" test never checks that its fake was met | test gap | W2u |
| 4 | No test writes a stop file in the cat's first second | test gap | W2v |
| 5 | "Whichever way out": an error in a driver call ends the process at once (`Driver._fail`), after the save, and never lets the lock go itself | comment | W2w |
| 6 | A lock that cannot be had is silent: the launcher would start a second cat | a few lines | W2x (decided: say it, still start) |
| 7 | While a name window is open, Tk is in a loop of its own and the stop file is answered only when it closes (believed, 75%) | for the PC | W3k, line 14 |

**W3, step by step (W3a).** Where the Windows way is not the macOS way:

| Step | macOS | Windows (from memory, how sure) |
|---|---|---|
| Pointer | asks the screen, because the window moves during a drag | the event carries screen coordinates: `x_root`, and the work area's bottom minus `y_root` (90%) |
| Clear pixel | rows flipped, the view counts upward | no flip, Tk counts from the top-left (90%); Windows is believed to pass clicks on the key colour through by itself (85%) |
| First click | `acceptsFirstMouse_` | not needed (90%) |
| Menu filled | when AppKit asks | just before `tk_popup`; `tearoff=0` or a dashed line comes first (95%) |
| Cat moves while the menu is open | yes, the timer is in the common modes | may not: the Windows menu runs a loop of its own (50%); the loop plays a long gap as one step, so nothing breaks |
| Name window | `NSAlert` with a text field | `simpledialog.askstring` with the root as parent (90%); it places itself by its parent, the cat at the bottom edge (65% that it stays on screen) |
| Keyboard after the name window | handed back to the app before | Windows gives it to the cat; handing it back needs `ctypes` (60% that it is needed) |
| A click does not take typing away | non-activating panel | a Tk window is activated by a click (75%); `WS_EX_NOACTIVATE` cures it (80%) but may break the menu's closing (60%) |
| Display scaling | points | believed consistent, the cat may look soft at 125% or 150% (70%) |

Decisions for W3:

| Decision | Why |
|---|---|
| `set_menu(menu)` takes anything with `popup(x, y)`; all Tk menu calls live in `deskcat/windows/menu.py` | The window file and the menu file can then be written at the same time by the two agents, and the window stays thin. |
| `ask_name(root, current)` on Windows, the app binds the root in | The dialog needs a parent; `Menu` still gets a function of one argument. |
| The no-activate style and the keyboard hand-back are parked (W3j, W3i) | Both rest on guesses about Windows, and the style may break the menu. The owner's look on a PC decides. |
| Ten parts (W3b to W3k), three groups of shared files | The owner's rule on tasks that are a little too big; items that share a file never go out together. |

Lessons:

- A reviewer who did not write the code found four tests that pass with
  their defence off, after the writer's 24 breaks and the main agent's
  6. Breaks chosen by the writer follow the writer's idea of what can
  go wrong.
- A test that swaps in a fake must hold that the fake was met, or it
  passes when the code takes another road.
- "On every way out" in a comment is a claim to check against
  `os._exit`.

## 37. The first two pieces of the Windows mouse and menu (items W3b and W3d, 2026-11-29)

Both are pieces that nothing uses yet; W3l, W3c, W3m, W3f and the app
items join them up.

| Piece | Where | How it works |
|---|---|---|
| Clear pixel (W3b) | `deskcat/windows/window.py`, `_is_clear(rgba, size, scale, x, y)` | `x`, `y` are a Tk event's place in the window, from the top-left, y downward, as the frame's rows run. Column `x // scale`, row `y // scale`. No frame, or outside the picture, is clear. The outside check is written out: a negative index would count from the other end and find a pixel that is not there. |
| The menu (W3d) | `deskcat/windows/menu.py`, `CatMenu(driver, root)`, `.menu`, `fill()` | A `tkinter.Menu` with `tearoff=0`. `fill()` builds label, state and command of every entry first, then empties the menu and adds them. Each command holds its own key (`functools.partial`). |

Decisions:

| Decision | Why |
|---|---|
| W3b and W3d were each cut in two before they went out (W3l, W3m) | The owner's rule: a little too big is already enough to split. Each held two things ("this and that"). |
| `fill()` reads everything before it changes anything | Entries that cannot be read then leave the old menu whole; showing the error is `popup`'s job (W3m). |
| `functools.partial`, not a `lambda` in the loop | A function that looks the entry up when chosen sends the last entry's key for every item. A test picks the first item. |
| The menu's test file has a fake tkinter of its own | The window's fake has no `Menu`, and the two files are written by different agents at the same time. |

Lesson: a sum that is easy to get wrong in four ways (row and column
swapped, rows flipped, the scale forgotten, an edge off by one) is best
tested by asking every place of a small window, with one solid pixel
off the diagonal, and saying which places may answer "on the cat".

## 38. A press reaches the hand, the menu opens, the name is asked (items W3l, W3c, W3m and W3e, 2026-11-29)

Still nothing in the app uses these; W3n, W3o, W3f and the app items
(W3g, W3h) join them up.

| Piece | Where | How it works |
|---|---|---|
| The pointer (W3l) | `deskcat/windows/window.py`, `_pointer(event)` | `(event.x_root, work bottom - event.y_root)`: `move_to` backwards. Read from the event, whose root coordinates count from the screen's corner, so they stay right while the window moves in a drag. None when Windows gives no work area; never raises for that. |
| The press (W3c) | same file, `CatWindow.set_hand(hand)`, `_press(event)` | The label is bound to `<ButtonPress-1>` once, in `__init__`. `_press` does nothing with no hand or on a clear pixel (`_is_clear` with the event's place in the label), else hands `_pointer(event)` to `hand.press`. |
| Showing the menu (W3m) | `deskcat/windows/menu.py`, `CatMenu.popup(x, y)` | `fill()`, `tk_popup(x, y)`, `grab_release()` in a `finally`. An error from reading the entries is printed and the menu opens as it was. |
| The name window (W3e) | same file, `ask_name(root, current)` | A loop of `simpledialog.askstring(...)` over the root, starting with the name the cat has. The text as typed when `store.clean_name` takes it, None at Cancel, a bell and the window again for a refused one. |

Decisions:

| Decision | Why |
|---|---|
| W3c and W3e were each cut in two before they went out (W3n, W3o) | The owner's rule: a little too big is already enough to split. The press is the one mouse event that looks at the pixel; the "asking" flag is a second fence of its own. |
| The label is bound in `__init__`, and `set_hand` only keeps the hand | A hand handed in twice would otherwise be pressed twice, and None stops it without unbinding. The macOS view works the same way. |
| No `try` around `hand.press` | The app hands in the driver, whose methods let no error out. |
| Only the reading error is caught in `popup` | The menu as it was is still a good menu. A menu that cannot open at all is for whoever binds the right click (W3f, W3h) to answer. |
| `from tkinter import simpledialog` | The real tkinter loads that part this way, and a fake only has to carry the name. A test holds it to this one spelling. |
| The typed text comes back, not the cleaned one | As on macOS: `Menu` in the logic cleans and keeps it; the window only makes sure it will be kept. |

Lesson: a test that asks the real library whether a name exists only
covers what it was written for. `askstring` is a function of a module
beside tkinter, not a method of a class, so the old check could not
see it; the menu's test file reads that module's source in a child
process of its own. What it still cannot see are option names
(`initialvalue`, `parent`): those wait for the look on a PC.

## 39. The whole left button, and one name window at a time (items W3n and W3o, 2026-11-29)

| Piece | Where | How it works |
|---|---|---|
| Move and release (W3n) | `deskcat/windows/window.py`, `_move(event)`, `_release(event)` | Bound on the label in `__init__` next to the press (`<B1-Motion>`, `<ButtonRelease-1>`). Both hand `_pointer(event)` to the hand wherever the pointer is; nothing with no hand or no work area. |
| One name window (W3o) | `deskcat/windows/menu.py`, `_asking` | A flag of the module. `ask_name` gives None at once while it is up; it goes up before the first window and comes down in a `finally` round the whole loop. |

Decisions:

| Decision | Why |
|---|---|
| Only the press looks at the pixel | The pointer leaves the cat during a drag, and a release must arrive wherever it happens. The hand itself ignores a move or a release that no press came before. |
| The flag is the module's, not the root's | As on macOS. There is one cat and one name window in a process. |
| The `finally` is round the loop, not round one window | A refused name opens the window again; the flag stays up in between, so no second one can slip in there. |

Lesson: a break that passes is not always a missing test. Taking away
one of two fences (the test module is dropped before loading and after)
changes nothing while the other stands; say so and leave it.

Still unused by the app: `set_hand`, `CatMenu` and `ask_name`. W3f adds
the right click, W3g and W3h wire them in.

## 40. The right click, and a test that knows the order (items W3f and W2s, 2026-11-29)

| Piece | Where | How it works |
|---|---|---|
| The right click (W3f) | `deskcat/windows/window.py`, `CatWindow.set_menu(menu)`, `_right_click(event)` | `<Button-3>` is bound on the label in `__init__`, after the left button's three. On a solid pixel, `menu.popup(event.x_root, event.y_root)`: the place as the event gives it, since Tk's menu counts the way Tk's events do. No work area is asked. |
| Closed, then deleted (W2s) | `tests/test_windows_app.py`, the `locks` fixture, `let_go_last` | The fixture wraps `os.remove` and notes, for each lock, whether it was closed when its file was to be deleted. `let_go_last` wants exactly one delete, after the close. |

Decisions:

| Decision | Why |
|---|---|
| The window catches nothing from the hand or the menu, and a test holds it to that | One place decides what an error means: the driver for the hand, the app for the menu (W3h). A window that swallowed one would hide a broken cat. |
| `WAITING_FOR_W3` is gone; the two windows are compared whole | Both now have `set_hand` and `set_menu`. A public method only one has, or an argument spelt otherwise, fails the twin test. |
| The order of close and delete is noted at the delete, not read off afterwards | The Mac the tests run on deletes an open file without complaint, so "the file is gone" says nothing; Windows would refuse. |

Lesson: a test can only catch what the machine it runs on would mind.
Where the real system is stricter than the test machine (an open file
cannot be deleted on Windows), the test has to write the order down
itself.

Still unused by the app: `set_hand`, `set_menu`, `CatMenu` and
`ask_name` (W3g, W3h).

## 41. The Windows launcher asks first; Ctrl-C lets the lock go (items W2o and W2t, 2026-11-29)

| Piece | Where | How it works |
|---|---|---|
| "Is a cat here?" (W2o) | `run_cat.bat`, `:run` and `:already` | Right before the `start` line: `if exist "data\cat.lock" del ...`, then `if exist "data\cat.lock" goto :already`. A running cat holds the lock open and Windows deletes no open file, so "still there" means a cat. `:already` says so, waits for a key and ends with 0. |
| Ctrl-C and exit (W2t) | `tests/test_windows_app.py` | The "main loop failed" lock test runs for `RuntimeError`, `KeyboardInterrupt` and `SystemExit`, and wants the very error raised to come out. |

Decisions:

| Decision | Why |
|---|---|
| The file is looked for again; `errorlevel` is not asked | `del` does not set it when it fails. |
| The question is the last thing before `start` | Nothing that could fail or take time lies between asking and starting. |
| `:already` ends with 0 and does not use `:stop` | A cat that is there is no error; `:stop` ends with 1. W2p puts its question where the `pause` is. |
| Three errors in one test, not three tests | The same path is walked; only what is raised differs. The two new cases also hold the save and the destroy for errors that are not an `Exception`. |

Lesson: "it cleans up when something fails" was only shown for one kind
of failure. `finally` and `except Exception` look alike until Ctrl-C;
one test case per kind of error is cheap and tells them apart.

Known and left: two double-clicks close together can still start two
cats, since the second launcher looks before the first cat has made
its lock. The cat's own check at its start is item W2q.

## 42. The Windows launcher asks "put the cat away?"; a fake that is really met (items W2p and W2u, 2026-11-29)

| Piece | Where | How it works |
|---|---|---|
| The question (W2p) | `run_cat.bat`, `:already` | `set "ANSWER="`, then `set /p` with the question. No answer: `exit /b 0`. Else the quote marks are taken out and `if /i not "%ANSWER%"=="S" exit /b 0`. Only S gets to `type nul > "data\cat.stop"`, one sentence, `pause`, `exit /b 0`. The cat finds the file at its once-a-second look, saves and ends. |
| The full disk is met (W2u) | `tests/test_windows_app.py` | The fake `flush` that raises "disk full" notes each call. The test wants exactly two: for the process number, and inside the closing. |

Decisions:

| Decision | Why |
|---|---|
| W2p was cut in two before it went out (W2y) | The owner's rule: a little too big is already enough to split. Asking and telling is one thing, waiting and saying what happened is another. |
| The answer is emptied before it is asked | `set /p` leaves the name as it was when Enter alone is pressed; one left over would be taken for an answer. |
| "Not set" is asked before the quote marks are taken out | On a name that is not set, `%ANSWER:"=%` gives back its own text (the same trap as `PYTHONPATH` in `:run`). |
| The quote marks are taken out | One in the answer would break the line that compares it. Everything else typed stays inside the quotes of that line. |
| An answer that is not S closes the window at once, with no `pause` | The owner has just answered; nothing is left to read. A window with no keyboard gets no answer and leaves the cat alone. |
| Code 0 on every way out of `:already` | A cat that is there, or one that was asked to go, is no error. |
| The test notes where each call came from, not just how many | "Twice" alone would also be met by two calls from one place. |

Lesson: a fake only proves something if the code really runs into it.
The full-disk test passed with both defences off as soon as the lock was
opened another way, because then nothing met the fake. A test that
swaps something in should also hold that the swapped-in thing was used.

Known and left: after S the launcher does not yet wait or say whether
the cat went (W2y). Nothing of this has run on cmd.exe (W3k, lines 17
and 18).

## 43. The Windows launcher waits and says what happened; the first second (items W2y and W2v, 2026-11-29)

| Piece | Where | How it works |
|---|---|---|
| The wait (W2y) | `run_cat.bat`, `:waiting` | After the stop file: `set "TRIES=0"`, then the loop: `ping -n 2` (about a second), the lock deleted and looked for, `goto :gone` if it is not there, `set /a TRIES+=1`, back to `:waiting` unless the count is 10. Falling out of the loop says "The cat did not go away." and leaves through `:stop` (a key, code 1). |
| Gone (W2y) | `run_cat.bat`, `:gone` | "The cat was put away.", "closes by itself", `ping -n 6`, `exit /b 0`: the same way out as a good start. |
| The first second (W2v) | `tests/test_windows_app.py` | A stop file written as the main loop begins ends the cat at its first look, 1000 ms, with one save and code 0. |

Decisions:

| Decision | Why |
|---|---|
| The wait comes before the first look | The cat looks for the stop file once a second; a look at once would always find it still there. |
| Ten tries, about ten seconds (macOS waits five) | Up to a second until the cat sees the file, then the save, and a PC may be slow. |
| The same two lock lines as before a start: delete, then look | A lock left by a cat that ended without deleting it is deleted here and counts as gone. |
| "Put away" closes by itself, "did not go away" waits for a key | As everywhere in the file: good news needs no key, bad news stays on screen. |
| The stop file is left when the cat did not go | The owner asked for the cat to go. A cat that is only busy still goes at its next look, and a file left by a dead cat is cleared by the next cat's start. |
| The count is a plain `if` on `"%TRIES%"` | No `( )` block in the file, so each line reads the value fresh. |

Lesson: a test that only says "an old stop file is cleared" leaves the
other half open: a fresh one must not be cleared. Rules that draw a
line ("old ones go, new ones count") want a test on each side of it.

Known and left: W2n is the last open part of the Windows launcher. A
cat with a name window open for longer than the wait gets "did not go
away" and then goes all the same (W3k, line 19). Nothing of this has
run on cmd.exe.

## 44. The launcher waits for the cat it started; a second cat goes at once (items W2n and W2q, 2026-11-29)

| Piece | Where | How it works |
|---|---|---|
| Waiting for the cat (W2n) | `run_cat.bat`, `:starting` | After `start`: "Starting the cat...", `set "TRIES=0"`, then the loop: `ping -n 2`, the lock deleted and looked for, `goto :started` if it is still there (a cat holds it), `set /a TRIES+=1`, back unless the count is 10. Falling out says "The cat could not start." and leaves through `:stop`. |
| The good start (W2n) | `run_cat.bat`, `:started` | The two sentences, `ping -n 6`, `exit /b 0`, as before, now said only after the lock was seen. |
| A second cat (W2q) | `deskcat/windows/app.py`, `run()` | First of all `_cleared(folder / LOCK)`: delete the lock, is it still there? Then a cat holds it: print `ALREADY_HERE`, return 0, touch nothing else. |

Decisions:

| Decision | Why |
|---|---|
| W2n was cut in two before it went out (W2z) | The owner's rule. Asking the lock is one thing, showing the log another. |
| A counted loop, not one fixed wait | A quick PC hears "on the desktop" after a second; a slow one is given ten before "could not start". |
| "Still there after the delete" is the cat | A lock left by a cat that broke is deleted by the look and never counts. A cat that breaks at once has let its lock go by the first look. |
| The cat asks the lock before it clears the old stop file | A stop file next to a held lock is meant for the cat that is there. |
| The second cat's sentence goes to stdout, code 0 | It is no error, as "no window for this system" is none. Under `pythonw` both streams are the log. |
| The same helper for the lock and the stop file | Both ask "delete it; is it still there?". One answer to keep right. |
| W2q went to `logic` | `platform` was on the launcher, and `logic` had no open item of its own. |

Lesson: one fact can be asked from two sides. The launcher asks the
lock before it starts a cat, and now the cat asks it too, so a start
that does not come through the launcher keeps the same promise.

Known and left: a cat that breaks later than the look that saw it is
not noticed; a cat that runs without a lock (W2x) gets "could not
start" although it is there; two cats started in the same instant can
both find no lock; a folder named `cat.lock` reads as a cat. Nothing
of this has run on a PC (W3k, lines 20 to 22).

## 45. The launcher shows why a cat did not start; an honest comment (items W2z and W2w, 2026-11-29)

| Piece | Where | How it works |
|---|---|---|
| The end of the log (W2z) | `run_cat.bat`, end of `:starting` | `echo.`, then `".venv\Scripts\python.exe" -c "..."`: the last 15 lines of `data/cat.log`, read as UTF-8 with bad bytes replaced, or "The cat wrote no log."; then the macOS sentence with a backslash, then `:stop`. |
| The code is run for real (W2z) | `tests/test_launcher.py` | `log_code(lines)` takes the code out of the `.bat` line; the test runs it with the suite's own Python in `tmp_path` for five kinds of log. |
| The comment on the lock (W2w) | `deskcat/windows/app.py`, `run()` | Says which way out skips `_leave` (`Driver._fail`), what is left behind, what is only believed, and who clears it. |

Decisions:

| Decision | Why |
|---|---|
| Only single quotes and no percent sign in the code | cmd.exe ends the argument at a double quote and reads a percent sign everywhere in a batch file. |
| A forward slash in the path | Python on Windows takes it; a backslash in a Python string starts an escape. |
| `is_file()` and no `try` | Statements split by `;` on one line cannot hold a `try`. |
| The code never shows an error of its own | It runs when something is already wrong; a second error on top would hide the first. Missing log: one plain line. Bad bytes and letters the window cannot show: replaced. |
| `python.exe`, not `pythonw.exe` | This one must print into the launcher's window. |
| No check round the line or after it | Whatever it does, the sentence and the key follow. |
| W2b ticked "in code" | All its parts are done; what a PC must show is in the list of W3k. |

Lesson: the `.bat` cannot be run here, but the Python inside it can.
Taking the code out of the file and running it for real turned one
line of unchecked text into five checked cases. Where a part of
something that cannot be run is runnable, run that part.

Known and left: the log is added to at each start, so the lines shown
may be an older start's when this cat wrote nothing; the "--- started"
lines tell them apart. "Saved" in the lock's comment means "tried to
save". Nothing of this has run on cmd.exe (W3k, line 21).

## 46. A main menu for paste, built; a cat without a lock says so (items 13d and W2x, 2026-11-29)

| Piece | Where | How it works |
|---|---|---|
| The main menu (13d) | `deskcat/macos/menu.py`, `main_menu()`, `EDIT_ENTRIES` | A new `NSMenu` each time: an item with an empty submenu, then "Edit" with Cut, Copy, Paste and Select All (`cut:`, `copy:`, `paste:`, `selectAll:`; keys x, c, v, a). No target on the four. Nothing calls it yet (13f). |
| No lock, said (W2x) | `deskcat/windows/app.py`, `run()`, `NO_LOCK` | When `_here(folder)` gives None: one sentence with the lock's path on `sys.stderr`, before the window is made. The cat runs all the same. |

Decisions:

| Decision | Why |
|---|---|
| 13d was cut in two before it went out (13f) | The owner's rule. Building the menu is one thing, giving it to the app another; they are in different files. |
| No target on the four items | With none, AppKit sends the action to whatever has the keyboard: the name field. A target would send it somewhere that cannot paste. |
| "Which can be chosen" is left to AppKit | It asks the field. In the cat's own menu it is switched off, because there the driver decides. |
| An item with an empty submenu goes first | macOS takes the first item of a main menu for the app's own menu (believed); Edit must not land there. |
| The key is the small letter alone | AppKit adds Cmd by itself; the real-AppKit test holds that it did. |
| The sentence about the lock is said in `run()`, on `sys.stderr`, before the window | `_here` only answers "lock or None". Something is wrong though the cat goes on, and under `pythonw` stderr is the log the launcher shows. Said early, while the launcher is still looking for the cat. |

Lesson: a fake checks what the code asks for, the real library checks
what comes of it. The fake could not know that AppKit puts Cmd on a
key by itself, or that an item with a submenu gets an action of its
own; asking the real AppKit in a child process showed both, with no
screen needed.

Known and left: the menu is not on the app yet (13f), and whether
paste then works is a line for the owner's first look (11d). A cat
without a lock still gets "could not start" from the launcher; the
log lines it shows now say why.

## 47. The app holds its main menu; the Windows mouse reaches the cat (items 13f and W3g, 2026-11-29)

| Piece | Where | How it works |
|---|---|---|
| The main menu, on the app (13f) | `deskcat/macos/app.py`, `run()` | `app.setMainMenu_(main_menu())`, after the app is made an accessory and before the window. Set once, never changed. |
| The mouse, wired in (W3g) | `deskcat/windows/app.py`, `_stay()` | `window.set_hand(driver)` right after the driver is made. The label's three bindings (section 39) now end in `Driver.press`, `move` and `release`. |

Decisions:

| Decision | Why |
|---|---|
| Neither item was cut | Each is one line and its tests; the size was looked at before it went out. |
| The menu is set before the window is made | With the other things that make the app what it is, before anything can be on screen or ask for a name. |
| The window gets the driver, not the `Hand` | As on macOS. The window catches nothing; the driver lets no error out into Tk, shows the cat at once after a mouse call (a dragged cat does not wait for the next tick) and has the timer follow a cat that a click woke. |
| The tests send the mouse through what the label was bound to | It is what Tk would call. The event's place in the window is worked out from where the window was last put, so a press lands on a solid pixel of the frame shown. |
| W3g went to `logic` | The owner's word for this round; `platform` had 13f, and the two items share no file. |

Lesson: a wiring line is small, but it is the first time the pieces
meet. The tests for it are worth writing with the real loop and the
real driver: handing in a `Hand` of its own in place of the driver
passes every test of the window and fails both new ones.

Known and left: neither has been seen. Whether Cmd-V pastes in the
name window is for the owner's first look (11d); the Windows mouse is
lines 1 to 5 of the PC list (W3k). The Windows menu is still not on
the app (W3h).

## 48. The Windows menu and the name window reach the cat (items W3h and W3p, 2026-11-29)

| Piece | Where | How it works |
|---|---|---|
| The menu, wired in (W3h) | `deskcat/windows/app.py`, `_stay()` | `cat_menu = CatMenu(driver, root)`, then `window.set_menu(cat_menu)`. A right click on a solid pixel of the cat calls `cat_menu.popup` with the place on the screen; each item's command is `driver.choose` with its key. |
| The name window, wired in (W3p) | `deskcat/windows/app.py`, `_stay()` | `Menu(loop, functools.partial(ask_name, root), root.quit)`: the logic's menu asks with the current name, and the root is bound in here. |
| The fakes, shared | `tests/test_windows_menu.py`, `add_menu_fakes(fake)`; `tests/test_windows_app.py`, `loaded_app()`, `pick`, `asked` | The menu's fake `Menu` and `simpledialog` are added to the app's fake tkinter, and `deskcat.windows.menu` is loaded bound to it and taken away afterwards. `pick(win, real, title)` right-clicks the real cat and calls that item's command, as Tk would. |

Decisions:

| Decision | Why |
|---|---|
| W3h was cut in three before it went out (W3p, W3q) | The owner's rule. The menu, the name window and "a menu that cannot open" are three things in one file, so they go one after the other. |
| The `CatMenu` itself is handed to `set_menu` for now | The smallest step that works. Keeping an error of Tk's out of Tk while the menu opens is W3q; the code says so in a comment. |
| The root is bound in with `functools.partial` in the app | The logic's `Menu` knows `ask_name(current)` and no root; the app is the one place that holds the root. |
| No `try` round `ask_name` in the app | It runs inside `Driver.choose`, and the driver lets no error out: shown, saved, the cat ends. |
| The fake's name window went into the app's fake with W3h, not W3p | `deskcat/windows/menu.py` asks for `simpledialog` when it loads, so the module cannot be loaded without it. |
| W3p went to `logic` | The owner's word; it went out only after W3h was checked, because both are in the same two files. |

Lesson: two items in one file are done one after the other, each
checked before the next goes out. The second agent then starts from
code that is known to be right, and its brief can name what the first
one built (`real.menu`, `pick`).

Known and left: nothing here has run on a PC (W3k, lines 6 to 14, 16
and 19). A menu that fails to open still sends its error into Tk
(W3q). No test lets time pass while the name window is open (W3r).

## 49. A menu that cannot open; ticks under the name window (items W3q and W3r, 2026-11-29)

| Piece | Where | How it works |
|---|---|---|
| The opening, wrapped (W3q) | `deskcat/windows/app.py`, `_stay()`: `own`, `popup` | `own` now passes on what it is called with. `popup(x, y)` under `@own` calls `cat_menu.popup(x, y)`, and the window is handed `types.SimpleNamespace(popup=popup)`: only the opening, and that one wrapped. |
| Ticks under the name window (W3r) | `tests/test_windows_app.py` | A test only. The fake name window's answer is a function that lets three seconds pass before it gives the name: the ticks and the looks at the work area come in while `Driver.choose` is still asking. |

Decisions:

| Decision | Why |
|---|---|
| A menu that cannot open ends the cat: shown, saved once, code 1 | One rule for everything Tk calls in this file. A cat that ends with a line in its log is noticed; a menu that silently never opens is not. |
| The window gets a holder with `popup` alone, not the `CatMenu` | The window needs nothing else of it, and nothing unwrapped can be reached through what it holds. |
| `own` takes arguments instead of a second wrapper | One place that says what happens to an error of the app's own. |
| No test for an end request under the name window | The fake ends the script at once; Tk is believed to wait until the name window closes. Such a test would hold the fake's answer. It is on the PC list (W3k, lines 14 and 19). |
| The two went out one after the other | Both use `tests/test_windows_app.py`. |

Lesson: a test that finds no fault is still worth its lines when it
holds something nothing else did: here that the save carries the time
the name was given, with thirty ticks in between, and that one timer
is left. It was written to look for a fault, with the order "do not
mend it, write it down" given beforehand.

Known and left: with these two, every part of W3 that can be built
here is built. What is open in W3 waits for a PC: the list (W3k), and
W3i and W3j, which the list decides.

## 50. The v1 lines of the spec, read against the code (items 14a and 14b, 2026-11-29)

Item 14 was cut in four before it went out: 14a and 14b are the read
through the spec by the two agents (no file changed), 14c ticks the
spec's summary, 14d is the owner's run by hand for CPU and memory.

| Spec line | Verdict | Open |
|---|---|---|
| Window: transparent, borderless, on top | Met on both; Windows believed | Seen by nobody (11d, W3k 23) |
| Clicks pass through the clear parts | Only a screen can say | 11d, W3k 1 |
| Inside the screen, above Dock or taskbar | Met on both; Windows believed | W3k 24 |
| No Dock, no switcher; no taskbar button | Met on macOS; Windows only on a PC | W3k 15, 26 |
| Drag, click | Met on both | W3k 2 to 4 |
| Right-click menu | Met, but "Name..." where the spec says "Settings" | 14e |
| Never takes the keyboard | Met on macOS; not built on Windows | W3i, W3j (parked), W3k 5, 12, 25 |
| Idle | Partly: no "look around"; idles follow one another | 14e, 14g |
| Wander | Met; a walk stops short on ground wider than 1800 points | 14h |
| Sleep 1 to 5 minutes | Met per nap; naps follow one another at low energy | 14f |
| Energy, the save file, the sprites | Met | The speeds are pinned by no number: 14i |

Decisions:

| Decision | Why |
|---|---|
| Two read-only items, one for each agent, at the same time | Eight lines are the window layers', five the logic's; nothing is written, so no file is shared. |
| Where words and cat differ in name only, the words follow the cat (14e) | "Name..." was decided in 13a; the idle animation is "blink, tail flick" in the spec's own section 3. The looking around moves to the later list, so nothing is dropped. |
| Naps and idles in a row are meant; they get a test, not a cap (14f, 14g) | "Energy under 20 always sleeps" is an older decision; a tired cat sleeps on. |
| The walk limit stays but follows the ground's width (14h) | The guard against an endless walk is worth keeping; the spec's "walk to a random spot" should hold on a wide screen. |

Lesson: reading the spec's own words against measured numbers found
what no test could: every test of a single nap passes, and a cat at
energy 0 still sleeps for eleven minutes. A check of "does it do what
it says" has to run the thing for a made-up day, not only read its
tests.

Known and left: 14c (tick the spec's summary), 14e to 14i, and the
owner's 14d. Nothing was changed in code this round.

## 51. The spec says what the cat does; naps in a row and the walking speed are held (items 14e, 14f and 14i, 2026-11-29)

Three small things from the read of section 50, none of which changed
the cat.

| Item | What changed | Where |
|---|---|---|
| 14e | Idle is "stand or sit for a few seconds, blinking and flicking its tail"; "Look around" is a later behaviour; the menu line says "Name..." | `CAT_COMPANION.md` sections 4 and 5, the checklist's phase 2 list |
| 14f | A worn-out cat takes nap after nap, each a fresh 1 to 5 minutes, and gets up once energy is at 20 or more: one test, one sentence in the spec | `tests/test_brain.py`, `CAT_COMPANION.md` section 4 |
| 14i | 60 points a second, written as a number, in one tick or in ten, both ways | `tests/test_world.py` |

Decisions:

| Decision | Why |
|---|---|
| 14i was cut in two before it went out (14j: the animation speeds) | Two tests in two files, and the second holds a decision: idle (2), sit (1) and dragged (5) are slower than the spec's "8 to 12 fps". The test will hold what the cat has; the spec's line waits for 14c. |
| "Name..." stays, and the spec says it becomes Settings later | The entry's key is still `settings` (item 13a's choice); the title says what it does today. |
| The 14f test starts from a nap, not from the first idle | Every older test looked at the draw after the first idle only, so "a nap never follows a nap" passed the whole suite. |
| The speed test compares with `==` | 60 times 0.1 is exactly 6 in floating point, so ten ticks sum to exactly 60. With another speed this would need `pytest.approx`. |
| No item for "what follows a nap at night" | The draw after a nap uses the same `weights` as the draw after an idle, and the night tests hold those. |

Lesson: a test that writes `World.WALK_SPEED` on both sides proves the
code agrees with itself, not that the cat walks at the speed that was
chosen. A number that matters is written once as a number.

Known and left: 14g, 14h, 14j, 14c, and the owner's 11d, 14d and W3k.

## 52. Runs of idles and the animation speeds are held (items 14g and 14j, 2026-11-29)

Two more tests from the read of section 50; the cat is unchanged.

| Item | What the test holds | Where |
|---|---|---|
| 14g | A rested cat by day stands through idle after idle, four or more for at least 20 of 200 seeds, each a fresh 3 to 10 s, and the run ends in a walk | `tests/test_brain.py` |
| 14j | The frames a second of all seven animations: idle 2, walk 10, sit 1, sleep 1, dragged 5, fall 10, land 10 | `tests/test_sprites.py` (`V1_SPEEDS`) |

Decisions:

| Decision | Why |
|---|---|
| 14g is about a run, not about one idle after another | The break was tried before the item went out: one idle after an idle was already held by ten tests. A cap ("no more than two in a row") is the change someone would make to shorten a long standing spell, and nothing held against it. |
| The floor is 20 seeds where 32 were measured | Far enough under to survive a change of the weights' fine detail, far enough over zero to fail under a cap of three. |
| The speeds are compared as one whole table | A new animation without a chosen speed fails the test, as a new one without a frame count already does. |
| No item for `fps` being marked a float | It holds whole numbers that divide 10; the player divides by it either way. |

Lesson: try the item's own "fails when" before handing it out. Twice
this round it changed the task: for 14g the break as written already
failed, and for 14j it showed which three of seven numbers were truly
loose.

Known and left: 14h, 14c, and the owner's 11d, 14d and W3k.

## 53. A walk gets time by the width of the ground; the spec's summary is ticked (items 14h, 14k and 14c, 2026-11-29)

The only change to the cat in this chat: a walk no longer stops short
on a wide screen.

| Piece | What it is | Where |
|---|---|---|
| `Brain.WANDER_PACE = 30.0` | The slowest pace, in points a second, at which a walk across all of the ground still arrives in time | `deskcat/brain.py` |
| The limit of a new walk | `max(WANDER_LIMIT, (right - left) / WANDER_PACE)`, worked out as the walk begins; `WANDER_LIMIT` (30 s) is now the least | `Brain.tick` |
| The brain's tests | The time given for ground 0 to 4000 wide, wherever it begins; a walk that never arrives still ends by itself | `tests/test_brain.py` |
| Brain and world together | 200 walks on ground 4000 wide, all arrive; the pace is under the walking speed | `tests/test_world.py` (`walks`) |
| The spec's summary | Seven of eight lines ticked, with what a tick means; the click that passes through stays open | `CAT_COMPANION.md` section 14 |

Decisions:

| Decision | Why |
|---|---|
| The brain gets a pace of its own and no speed handed in | The brain knew nothing of the world before and still does not: no new argument, no import. The price is two numbers that must agree, and a test that compares them. |
| The pace is half the walking speed | The limit is then twice the longest walk: room for a slow tick, and still an end for a walk that never arrives. |
| 30 s stays as the least | Ground up to 900 points wide behaves exactly as before. |
| The cat test uses one long tick, not a slower cat | With the real world a walk now runs out of time only when a tick is longer than the time left (the machine slept). That is the case worth holding; and no test changes the speed that 14i pinned. |
| The first line of the spec's summary is not ticked | "Click-through" has a half no fake can show: that the click arrives underneath. Ticking it would say more than is known. |
| 14h and 14c were each cut in two | 14h: a code change and a test across two classes, for two agents. 14c: ticking eight lines and rewording another section's line are two things. |

Lesson: a guard that "never fires" still had a test resting on it.
Changing a number found the test that used the guard as a way to stop
a cat; the agent stopping to ask, in place of bending the test, kept
the meaning of that test.

Known and left: 14l; the owner's 11d, 14d and W3k. Bounds near the
largest float give a walk endless time; no screen is that wide.

## 54. The spec's line on speeds says what the cat does (item 14l, 2026-11-29)

Section 11 of the spec promised "8 to 12 fps, about 1 while sleeping".
Two different things hid in that line, and the cat has both:

| What | Number | Where |
|---|---|---|
| How often the cat is worked out and drawn | 10 times a second awake, once asleep | `AWAKE_RATE`, `ASLEEP_RATE` in `deskcat/loop.py` |
| How fast each animation changes its frame | walk, fall, land 10; dragged 5; idle 2; sit, sleep 1 | `ANIMATIONS` in `deskcat/sprites.py`, held by `V1_SPEEDS` |

Decision: the words follow the cat (as in section 51). A blink and a
tail flick at 10 frames a second would flicker; the slow idle is on
purpose.

With this, every part of the v1 check that needs no screen is done.
Known and left: the owner's 11d, 14d and W3k.

## 55. Windows only; phase 2 begins: a personality, and "is an app full screen?" (items P1, P2, P3 and F1, 2026-11-30)

The owner set two rules on 2026-11-30: Windows only (nothing more is
done for macOS; its code and tests stay as they are, untouched), and
no other directory is ever read, listed or searched. Both are in
`../PREFERENCES.md` (sections 11 and 4). The macOS items 11d and 14d
are parked in the checklist. Sections above that speak of macOS
describe what was built and are left as written.

With v1 waiting only for the owner's look on a PC (W3k), phase 2 was
opened with two features, each cut small. Round 34:

| Item | What it holds | Where |
|---|---|---|
| P1 | `Personality(lazy, playful, shy)`, each 0.0 to 1.0, frozen; `Personality.roll(rng)` draws three numbers in that order; `to_dict()`; `Personality.from_dict(found)` gives None for anything bad and never raises | `deskcat/personality.py`, `tests/test_personality.py` |
| P2 | `Brain.weights(energy, hour, personality=None)`: sleep times (0.5 + lazy), wander times (0.5 + playful); idle and shy as they were; the tired rule and the rested-by-day rule are not scaled | `deskcat/brain.py`, `tests/test_brain.py` |
| P3 | `State.personality`; the file's `"traits"` read through `from_dict`, written only when there is one; `VERSION` stays 1 | `deskcat/store.py`, `tests/test_store.py` |
| F1 | `app_is_full_screen()`: asks `SHQueryUserNotificationState`; True for the states 2, 3 and 4; False when it cannot ask; never raises | `deskcat/windows/fullscreen.py`, `tests/test_windows_fullscreen.py` |

Decisions and why:

- 0.5 is the cat as it was. So a cat without a personality and a cat
  in the middle act the same, and not one test that existed had to
  change (735 tests before, 881 after, none edited).
- The three traits are one roll. One bad number in the file drops all
  three, and the cat is rolled again, rather than half a cat kept.
- A file without `"traits"` is an old file, and it loads as before. A
  cat without a personality is saved without the key, not with null.
- The rules stay rules for every cat: the laziest cat by day, rested,
  still gives sleep no weight, and the least lazy one, worn out, has
  only sleep to pick.
- Full screen is asked of Windows in one call and not measured from
  the window in front: no other app's window is looked at, and
  several screens cannot get it wrong. The meaning of the seven
  numbers was read on Microsoft Learn on 2026-11-30 by the main agent
  and written into the checklist before the item went out; the agents
  work offline.

Not wired in yet: nothing rolls a personality, the brain does not
carry one from tick to tick, and nothing acts on full screen. A cat
started today behaves as it did (items P4, P5a, P5b, F2a and F2b in
the checklist).

Lessons:

- Two agents, four items, no file shared: each item named its two
  files, and the one item that needed another's work (P3 needs P1) was
  sent only after that work was checked. Each agent saw one test of
  the other red for a moment, mid-edit, and each said so and left it.
- A fresh checkout has no `.venv`, and `run_cat.command` comes out of
  Git without its "can be run" mark, which one test asks for. The mark
  was set by hand (`chmod +x`); the file's text is unchanged.

Known and left: F1 has never run on Windows. A misspelt name of the
call would give False for ever with no error; what Windows leaves in
the number after a failed call is not known; state 2 may also come
from a full-screen window that cannot be seen. All three go into the
owner's list (W3k) with F2b.

## 56. The brain carries its personality; the Windows cat hides for a full-screen app (items P4, P5a, F2a and F2b, 2026-11-30)

Round 35, two items for each agent, no file shared:

| Item | What it holds | Where |
|---|---|---|
| P4 | `Brain(rng, personality=None)`: kept, read as `brain.personality`, handed to `weights` on every tick; anything that is neither None nor a `Personality` is refused as the brain is made, before a number is drawn | `deskcat/brain.py`, `tests/test_brain.py` |
| P5a | `Cat(world, rng, energy=100.0, personality=None)` hands it to its brain; `cat.personality` reads the brain's | `deskcat/cat.py`, `tests/test_cat.py` |
| F2a | `hide(window)` takes the cat's window off the screen; `show()` brings it back; frame, place, hand and menu are kept, and can be set while it is away | `deskcat/windows/window.py`, `tests/test_windows_window.py` |
| F2b | Once a second, after the stop file and before the work area, the app asks `app_is_full_screen()`; it hides on a yes and shows on a no, only on a change, and never a cat that is held | `deskcat/windows/app.py`, `tests/test_windows_app.py` |

Decisions and why:

- One keeper. The brain keeps the personality and the cat reads it
  from there, so the two can never disagree.
- Refused where it is handed in, not where it is used: a wrong thing
  would otherwise show up in the middle of a tick, inside a callback.
- `hide` is a function of the file and not a method of the window. A
  test that exists holds the Windows window to the same public methods
  as the macOS one, and the macOS window is not touched any more.
  `tk_root(window)` set the pattern. The agent found this and stopped
  to say so instead of editing the old test.
- A held cat is not hidden: the window would go from under the
  pointer and the letting-go would never arrive. It goes a second
  after it is put down.
- The hidden cat goes on living: ticked, saved, and back where it has
  walked to. Resting while hidden is its own item (F3).
- The question comes before the look at the work area, which can fail
  and return early: a screen that is changing for that very app must
  not keep the cat on top of it.

How the full-screen path runs: `watch` (every `WATCH_MS`, 1000 ms) ->
stop file? then go -> `app_is_full_screen()` -> `hide(window)` or
`window.show()` on a change -> the work area as before.

Still not wired: nothing rolls a personality at the first start
(P5b), so a cat started today has none.

Lesson: an item that says "add a method" can run into a rule that
came later (Windows only). The check that the two windows match is
still right to keep: it is what stopped a quiet drift.

Known and left, all in the owner's list (W3k lines 27 to 31): whether
the cat coming back takes the keyboard; whether it is still on top
and see-through; whether Windows says "busy" with nothing to see;
what an open menu or name window does when the cat is hidden.

## 57. The saved personality reaches the cat; a hidden Windows cat rests (items P5b and F3, 2026-11-30)

Round 36, one item for each agent, the two the owner named.

| Item | What it holds | Where |
|---|---|---|
| P5b | `Loop.start` hands the loaded `state.personality` to the cat. Nothing is rolled: a file without traits gives a cat without one | `deskcat/loop.py`, `tests/test_loop.py` |
| F3 | While the window is hidden no tick is waiting; `set_timer` keeps the rate and sets none; on the way back one tick, then `show()` | `deskcat/windows/app.py`, `tests/test_windows_app.py` |

Decisions and why:

- "The first start rolls a personality" was cut in two before it went
  out. The main agent tried the roll first, on a copy put back
  afterwards: six tests that exist compare a whole saved state and
  fail once a personality is in it. Changing old tests is its own
  piece of work (P5c); handing the saved one over needed none.
- The roll (P5c) will use a generator of its own, seeded from a twin
  of the loop's: the loop's own draws stay where they were, a seed
  still gives the same cat, and the traits are not the numbers the
  first idle is drawn from.
- Resting needed nothing new in the loop. `Loop.tick` already takes a
  gap longer than `LONGEST_TICK` (2 s) for time away and counts it as
  rest. The app only stops its timer and ticks once before the window
  is shown, so the cat is drawn where it is.
- This reverses one sentence of section 56 ("the hidden cat goes on
  living"): it now stands still and gains energy. The F2b test that
  held the old behaviour was rewritten, by name, and no other.

Where a personality stands now: kept in the file (P3), handed to the
cat (P5b), carried by the brain (P4), heard by the weights (P2). The
one thing missing is the roll: a file gets traits only when someone
writes them in by hand.

Lesson: try the risky half on a copy before cutting the item. Two
minutes of trying showed which six tests the roll touches, and that
the other half touches none.

Known and left: a cat hidden for under two seconds has not rested.
F3 has never run on Windows (W3k line 27).

## 58. The first start rolls a personality; "is the screen locked?" (items P5c and F4a, 2026-11-30)

Round 37, one item for each agent, the two the owner named. The
second was cut in two before it went out: the question now (F4a), the
app acting on it next (F4b).

| Item | What it holds | Where |
|---|---|---|
| P5c | In `Loop.start` a state without a personality gets one from `_rolled(rng)` before the cat is made; the next save writes it. Nothing is saved in `start` | `deskcat/loop.py`, `tests/test_loop.py`, one line in `tests/test_menu.py` |
| F4a | `screen_is_locked()`: True for state 1 (locked, screen saver, another user's session). The asking is in one `_state()` that both questions read | `deskcat/windows/fullscreen.py`, `tests/test_windows_fullscreen.py` |

How a cat gets its personality, start to end:

1. `store.load` reads `"traits"`; missing or bad gives None (P3).
2. `Loop.start`: None is rolled by `_rolled` (P5c); one that is there
   is kept (P5b).
3. `Cat` hands it to its `Brain` (P5a), which keeps it (P4).
4. On every tick `Brain.weights` scales sleep by 0.5 + lazy and wander
   by 0.5 + playful (P2).
5. The next save writes it; from then on step 2 finds it.

Decisions and why:

- The roll has a generator of its own. A twin of the loop's generator
  is made from its state, one number is taken from the twin, and a
  fresh generator seeded with it rolls. So the loop's own generator
  stands where it stood: every draw after the start is what it was
  before there were traits. The same seed still gives the same cat.
  And the traits are not the numbers the first idle is drawn from,
  which rolling with the twin itself would have made them.
- No save inside `start`. The roll goes out with the next save. A cat
  that dies in its first minute is rolled again; nobody has met it.
- Bad traits in the file are rolled over whole, and nothing else in
  the file is lost.
- Locked is a question of its own and not a wider "full screen":
  `app_is_full_screen()` keeps its meaning and its 21 tests.

Lesson: the list of tests an item will change goes stale. The try in
round 36 named six; by round 37 the item before it had added two
more that held the old behaviour. The agent was told to stop at a
test not on the list, did, took its change back out, and said which.
That cost one message. Run the try again right before the item goes
out, not a round earlier.

Known and left: "adopt a new cat" is not built. F4a is not wired;
state 1 is more than a lock (for W3k with F4b).

## 59. The Windows cat rests behind a locked screen; the world can walk at a pace (items F4b and E1a, 2026-11-30)

Round 38, one item for each agent, the two the owner named. "A tired
cat walks slower" was cut in two before it went out: the world can
walk at a pace now (E1a), the cat picks the pace from its energy next
(E1b).

| Item | What it holds | Where |
|---|---|---|
| F4b | `watch` asks `app_is_full_screen() or screen_is_locked()`; a yes to either is "away": the window hidden, no ticks, one tick and `show()` on the way back | `deskcat/windows/app.py`, `tests/test_windows_app.py` |
| E1a | `World.walk_toward(target_x, seconds, pace=1.0)`: the step is `WALK_SPEED * pace * seconds`; a pace that is not a real number above 0 is refused on every call | `deskcat/world.py`, `tests/test_world.py` |

Decisions and why:

- One path for "away", not two. A locked screen and a full-screen app
  end in the same three things (F2b, F3), so the lock added one
  question and no new machinery. From one straight to the other is no
  change.
- The pace is a multiplier, with 1.0 as the walk that exists, so no
  test moved. Above 1 is allowed (a run, a kitten); 0 is refused, a
  cat that never arrives.
- For E1b, written down before it is built: full pace from energy 50
  up, falling evenly to 0.6 at energy 20 and below. The floor is not
  free: 0.6 x 60 = 36 points a second must stay above
  `Brain.WANDER_PACE` (30), or a walk across all of the ground runs
  out of time (section 53).

Lessons:

- A mutation check can pass for the wrong reason. One of
  `platform`'s passed on a compiled file left from the run before:
  the source was edited twice within a second and Python ran the old
  one. Done again, it failed as it should. A check that "passes" when
  it should fail is worth one more run before it is believed.
- Where the next half will move old tests, say so in the checklist
  and find out which right before it goes out (section 58).

Known and left: nothing uses the pace yet. F4b has never run on
Windows; a cat held while the screen is locked may stay held (W3k
lines 32 and 33).

## 60. The rule for a tired cat's pace; "does the cat start at login?" (items E1b and S1a, 2026-11-30)

Round 39, one item for each agent. The owner named E1b and S1; both
were a little too big and were cut before they went out, and each
agent took the first part.

| Item | What it holds | Where |
|---|---|---|
| E1b | `Cat.pace_at(energy)`: 1.0 from `Cat.RESTED_PACE_FROM` (50) up, `Cat.SLOWEST_PACE` (0.6) at `Brain.TIRED` (20) and below, a straight line between; what is not a real number is refused | `deskcat/cat.py`, `tests/test_cat.py` |
| S1a | `starts_at_login()`: True when the user's Run key holds a text value `DeskCat` that is not empty; False when it cannot tell; never raises. `RUN_KEY` and `VALUE_NAME` are the module's two names | `deskcat/windows/startup.py`, `tests/test_windows_startup.py` |

Decisions and why:

- E1b is the rule alone. A try before it went out (the hand-over put
  into `cat.py`, the suite run, the file put back) showed that
  handing the pace to the walk moves three tests in
  `tests/test_loop.py`, whose cat has energy 40. That is E1c, with
  the three named in the checklist.
- The rule lives on the cat: it is the one place that knows both the
  energy and the brain's `TIRED`.
- Windows is told to start the cat through one text value, `DeskCat`,
  under the user's own Run key in the registry, with Python's own
  `winreg`. Chosen over a shortcut in the Startup folder (no way in
  Python itself to write one, and a file outside the cat's folder)
  and over the Task Scheduler (a second program, more to get wrong):
  one value, this user only, no administrator rights, and Windows
  shows it under "Startup apps". Written from what is known of
  Windows; nothing was looked up, and none of it has run on a PC.
- The question opens the key for reading only, so asking can change
  nothing, and `winreg` is loaded inside the function, so the module
  loads on any system. A switch that cannot tell stands at off.
- S1 is six items (S1a to S1f in the checklist): the question, the
  switch on, the command, the switch off, the menu entry with its
  tick, the wiring with the lines for W3k.

Lessons:

- A named item is looked at for its size before it goes out, also
  when the owner named it: both of this round's were two things or
  more.
- The try for moved tests costs a minute and names the files of the
  next item exactly; without it E1b would have gone out with a third
  file nobody had named.

Known and left: nothing uses `pace_at` or `starts_at_login` yet. When
the cat is switched off in Task Manager, Windows may leave the value
in place and the question would still say yes; to be seen on a PC
(goes into W3k with S1f).

## 61. A tired cat walks slower; "start at login" can be switched on (items E1c and S1b, 2026-11-30)

Round 40, one item for each agent, the two the owner named.

| Item | What it holds | Where |
|---|---|---|
| E1c | `Cat._think` hands `self.pace_at(self._energy.value)` to `walk_toward`, on every tick | `deskcat/cat.py`, `tests/test_cat.py`, three tests in `tests/test_loop.py` |
| S1b | `start_at_login(command)`: looks at the command, then writes it as the text value `DeskCat` under the user's Run key; True when written, False when Windows refuses or is not there; `ValueError` for a bad command | `deskcat/windows/startup.py`, `tests/test_windows_startup.py` |

Decisions and why:

- The pace is read on every tick, from the energy of that tick: the
  energy falls first, the walk comes after. A cat that tires on its
  way slows on its way; there is no "pace of this walk" to keep.
- The three tests of the loop that moved keep their cat (energy 40)
  and expect each distance times `Cat.pace_at(loop.cat.energy)`.
  They are tests of the loop's time; giving them a rested cat would
  have hidden that the loop now carries a slower cat too.
- The switch writes with `CreateKeyEx` and the right `KEY_SET_VALUE`
  alone: it opens the Run key or makes it, and can do nothing there
  but set a value.
- The command is looked at before Windows is touched: text, not
  blank, no control character, at most 260 characters. Windows runs
  that text at every login, so it is the one place where the cat
  writes something that is run later, and only what the cat built
  goes in. A bad one is the cat's own mistake and raises; a refusal
  by Windows is not, and gives False.

Lessons:

- The try right before the item went out named the same three tests
  as the round before, so the item went out with its files exact
  and no question came back.
- An agent's note can show what a rule means in practice: a cat
  below 20 never starts a walk (its brain has only sleep), so the
  slowest pace is seen only in a cat that tires on its way. The
  rule's floor is a floor for the end of a walk, not a walk of its
  own.
- Two agents in one suite: a run in the middle can show the other's
  half-made tests failing. Both were told so beforehand and neither
  stopped for it.

Known and left: `start_at_login` and `starts_at_login` are called by
nothing. The 260 and the fake `winreg` are from memory, not from a
PC. Next for the switch: the command (S1c), off (S1d), the menu
entry (S1e), the wiring (S1f).

## 62. The command for the login; a menu entry can carry a tick (items S1c and S1e, 2026-11-30)

Round 41, one item for each agent, the two the owner named.

| Item | What it holds | Where |
|---|---|---|
| S1c | `login_command(folder=None)`: the text `"<folder>\.venv\Scripts\pythonw.exe" "<folder>\start_cat.pyw"`, or None where no good one can be built; `LOGIN_SCRIPT`; `_own_folder()` | `deskcat/windows/startup.py`, `tests/test_windows_startup.py` |
| S1e | `Entry.checked`, the fourth field: None is an entry with no tick, True and False a switch that is on or off | `deskcat/menu.py`, `tests/test_menu.py` |

Decisions and why:

- The cat's own Python without a console, and a script named with
  its whole path. `run_cat.bat` would show its window for seconds at
  every login; `-m deskcat` would not find the cat, because Windows
  does not start a Run command in the cat's folder. The launcher can
  be passed by: the cat refuses to be a second cat by its own lock,
  and finds its save file from its own place.
- The script, `start_cat.pyw`, is an item of its own (S1g). The
  command names a file that is not there yet; nothing calls the
  command yet either.
- Only the text is built: nothing on the disk is looked at, so the
  function can be tested whole on a Mac. `PureWindowsPath` gives the
  text a PC would give.
- None, not an error, where no command can be built: the folder is
  where the user put the cat, not a mistake in the code. The menu
  entry will be greyed out for it (S1f).
- The tick is a third state, not a second flag: None, True, False.
  One field says both "is this a switch?" and "which way?", and
  every entry that exists stays as it is.

Lessons:

- A test asked for in the item could not exist: "the longest folder
  gives exactly 260". The folder is in the text twice, so the length
  is always odd. The agent said so and tested the true edge (259
  taken, 261 refused). Numbers in an item are worth a moment's sum
  before they go out.
- `checked=False` and None are both "not ticked" to an `if`. Where a
  third state is added to a yes or no, the reader must ask `is
  None`; written into the item that will read it (S1i).

Known and left: nothing calls `login_command`; `start_cat.pyw` does
not exist; a `%` in the folder's name and a mapped drive are to be
seen on a PC (into W3k with S1f).

## 63. The script the login runs; the menu holds "Start at login" (items S1g and S1h, 2026-11-30)

Round 42, one item for each agent, the two the owner named.

| Item | What it holds | Where |
|---|---|---|
| S1g | `start_cat.pyw`: its own folder first on Python's path, then, as the main program only, `sys.exit(main())` with the cat's own `main` | `start_cat.pyw`, `tests/test_start_script.py` |
| S1h | `Menu(loop, ask_name, end, login=None)`: with a switch, `entries` gives `Entry("login", "Start at login", enabled, checked)` before Quit, from `login.available()` and `login.starts()`, asked on every read | `deskcat/menu.py`, `tests/test_menu.py` |

Decisions and why:

- The script sets no temp folder. `run_cat.bat` sets one for pip;
  the cat makes no temp file, so there is nothing to point
  anywhere.
- The script's name is held to `startup.LOGIN_SCRIPT` and its place
  to `startup._own_folder()` by a test: the command and the file
  cannot be renamed apart.
- The switch reaches the menu as one thing with two questions,
  `starts()` and `available()`. The logic knows nothing of a
  registry; the Windows layer will make the thing from its three
  functions (S1f). A menu given none is the menu as it was, which
  is how macOS stays untouched.
- Both answers are asked on every read and made plain yes or no.
  The user can switch the cat off in Task Manager; a tick that was
  remembered would lie.
- S1h shows the switch and S1j will turn it. An entry that is
  shown and does nothing is safe in between, because no window
  layer hands a switch in yet.

Lessons:

- A mutation that passes is a test that is missing. The agent's
  own extra check (the script setting `TMP`) passed, so it wrote
  the test and saw it fail. The item had said "sets no temp
  folder" in words only.
- Reading what an agent "noticed, not changed" pays: `choose`
  reads the entries for every key, so a switch that raised would
  stop Quit. Nothing raises today; it became item S1k before the
  switch is wired, not after.

Known and left: no window layer hands the menu a switch, so the
entry is seen nowhere yet. Choosing it does nothing (S1j). Quit
asks the switch on its way (S1k).

## 64. "Start at login" can be switched off; Quit does not wait on the switch (items S1d and S1k, 2026-11-30)

Round 43, one item for each agent, the two the owner named.

| Item | What it holds | Where |
|---|---|---|
| S1d | `stop_at_login()`: deletes the value `DeskCat` from the user's Run key; True when it is not there afterwards, False when Windows refuses or is not there; never raises | `deskcat/windows/startup.py`, `tests/test_windows_startup.py` |
| S1k | `Menu.choose`: with a switch, every key but "login" is looked up in `ENTRIES`, so the switch is asked only for its own entry | `deskcat/menu.py`, `tests/test_menu.py` |

Decisions and why:

- Off is the value gone. The key is opened, never made: switching
  off leaves nothing behind that was not there. A value or a key
  that is missing is a yes: off is off, however it came about.
- `FileNotFoundError` is caught before `OSError`, which it is one
  of; the other way round "nothing to delete" would read as "Windows
  refused".
- Quit, Sleep and Name do not ask the switch. A switch that raised
  would otherwise have stopped Quit, and a cat that cannot be put
  away is the worst fault a desktop pet can have.
- The look-up has two ways, not one. Looking every key up in
  `ENTRIES` would have moved a test that exists (a menu with
  entries of its own in place); a menu without a switch therefore
  reads `entries` as it always did.

Lessons:

- Two tries before one item: the wide change failed three cases,
  the narrow one none. The try is cheap enough to do for each way
  that is being weighed, and the item then says which and why.
- Things written from memory are marked as such where they are
  built and collected for the owner's look: the 260, the right
  that deletes a value, what Task Manager keeps.

Known and left: nothing calls the four functions of `startup.py`.
The menu's entry is shown by no window layer and does nothing when
chosen (S1j). Then the Windows menu draws the tick (S1i) and the
app hands the switch in (S1f).

## 65. The Windows menu draws the tick; a choice turns the switch (items S1i and S1j, 2026-11-30)

Round 44, one item for each agent, the two the owner named.

| Item | What it holds | Where |
|---|---|---|
| S1i | `CatMenu.fill`: an entry whose `checked` is not None is added with `add_checkbutton` and a `tkinter.BooleanVar` on the root; the variables are kept in `CatMenu.ticks` until the next fill | `deskcat/windows/menu.py`, `tests/test_windows_menu.py` |
| S1j | `Menu.choose("login", clock)`: `login.set(not entry.checked)`; not when greyed out; also before the cat has started; nothing saved, nothing refreshed | `deskcat/menu.py`, `tests/test_menu.py` |

A switch, as the menu knows it, is now three things: `starts()`,
`available()`, `set(on)`.

Decisions and why:

- Tk's own checkbutton item, so the tick is the one Windows draws.
  Its tick comes from a variable, and Tk keeps only the variable's
  name: the Python object must be held by the menu or the tick is
  gone. Hence `ticks`.
- Tk turns the variable over at the click by itself. Nothing is
  done about it: the menu is shut by then, and every opening fills
  it again from the entries. So the tick is never what Tk guessed
  but what the switch says.
- The choice asks for the other way of what the entry was just
  read with, and does not look at the answer. If the turn did not
  work, the next opening shows the switch where it still stands;
  there is no second place that could disagree.
- The switch turns before the cat has started too. It asks nothing
  of the cat and saves nothing: where the cat starts is Windows'
  to remember, not the save file's.

Lessons:

- A fake can be made to feel what the real thing does: the fake
  menu holds its variables weakly, so "the variables are not kept"
  fails in a test as it would fail on a screen.
- A test that says "nothing yet" is a note to the next item. S1h's
  was found by the try, named in S1j and rewritten in place; its
  two cases that stayed true (greyed out) stayed tested.

Known and left: the app hands the menu no switch, so none of this
is seen yet (S1f). On a PC: whether a greyed-out switch shows its
tick, and whether the tick's place moves the other titles.

## 66. The login switch; what the laser dot needs (items S1l and LZ0, 2026-11-30)

Round 45, one item for each agent, the two the owner named; both
were cut first and only the first part of each went out.

| Item | What it holds | Where |
|---|---|---|
| S1l | `LoginSwitch`: `starts()` is `starts_at_login()`; `available()` is `starts_at_login() or login_command() is not None`; `set(on)` writes `login_command()` or deletes the value, False where there is no good command; keeps nothing, never raises | `deskcat/windows/startup.py`, `tests/test_windows_startup.py` |
| LZ0 | A report, no code: what the laser dot can stand on, what is missing, 13 proposed picks, about 16 small items | written down in `TODO_CHECKLIST.md`, round 45 |

Decisions and why:

- S1f was three things (the switch, the handing in, the lines for
  the owner's look), so it is three items: S1l, S1m, S1n.
- The switch can be turned whenever the menu's next ask can work.
  A cat that starts at login can always be switched off, even from
  a folder that gives no good command; otherwise a value would sit
  in the registry behind a greyed-out entry for good.
- A class with nothing in it and not three loose names: the menu
  takes one thing, and the app will hand over one thing.
- The laser dot's plan is two steps: the facts by the agent that
  knows the logic, then the plan by the main agent. The picks in
  the report are proposals until the plan is written.

Lessons:

- "Reuses run and pounce" in the list of phase 2 was a wish: v1
  drew neither. A plan starts by reading what is there.
- A mutation check run with its own bytecode folder cannot meet
  the stale `.pyc` trap.

Known and left: the app hands the menu no switch yet (S1m), so on
a PC nothing of "start at login" is seen. `LoginSwitch` counts on
`login_command()` never raising. No laser dot item is cut yet.

## 67. "Start at login" is joined; the brain can chase (items S1m and LZ1, 2026-11-30)

Round 46, one item for each agent, the two the owner named.

| Item | What it holds | Where |
|---|---|---|
| S1m | `Menu(loop, ask_name, root.quit, LoginSwitch())` in `_stay`; the tests' `loaded_app` puts a fake switch in for every app and keeps the real class as `real_switch` | `deskcat/windows/app.py`, `tests/test_windows_app.py`, one sentence in `deskcat/windows/startup.py` |
| LZ1 | `CHASE = "chase"`, `Brain.CHASE_SECONDS = 60.0`, `chase()`, `end_chase()`; in `tick` a chase whose minute is up goes to idle, not to the draw by weight | `deskcat/brain.py`, `tests/test_brain.py` |

"Start at login", end to end: the app makes a `LoginSwitch` and
hands it to the menu's logic; the logic shows "Start at login"
before Quit, ticked by `starts()`, greyed out by `available()`;
the Windows menu draws it as a checkbutton; a click goes through
the driver to `Menu.choose`, which asks `set(not checked)`; the
switch writes or deletes the value `DeskCat` under the user's Run
key; Windows then runs `pythonw.exe start_cat.pyw` at login.

The laser dot has its plan in the checklist (round 46): four
phases (the chase in the logic with the frames that exist, the
Windows pointer and dot, the art, the owner's look) and 13
decisions.

Decisions and why:

- The app's tests never hold the real switch. On a Mac it could
  do nothing, but on a PC a test that chooses the entry would
  write to the user's registry. The fake goes in where the app is
  loaded, so no test can forget it, and a `winreg` that raises on
  any use is the test for that.
- A chase is asked for, never drawn, and `chase()` draws nothing:
  no seeded test moves. Its end makes one draw (`_idle()`), on a
  path no cat walked before.
- A second `chase()` does not start the minute again, or a chase
  asked for over and over would have no end and the cat could not
  win.
- At the minute's end the cat stands idle, a tired cat too: the
  win is to be seen before the cat does anything else.
- The dot's place is not kept in the brain: it changes on every
  tick and is handed to the cat then.

Lessons:

- An item that joins two halves is small when the halves were
  made to fit: S1m is one line of the app and its tests.
- A try before sending named the two tests that moved, and
  nothing else moved.
- "What does an error do here today?" asked of the agent gave
  four different answers for four moments. Written down in S1m,
  not changed.

Known and left: none of "start at login" has run on a PC; the
lines for the owner's look are still to be collected (S1n).
Nothing calls `chase()` yet.

## 68. The cat can be told to chase; Windows says where the pointer is (items LZ2a and LZP1, 2026-11-30)

Round 47, one item for each agent, the two the owner named. LZ2
was two things and was cut; its first part went out.

| Item | What it holds | Where |
|---|---|---|
| LZ2a | `Cat.chasing` (the brain's state, asked each time), `Cat.chase()` (ignored while busy; not sitting; shown at once), `Cat.stop_chase()` | `deskcat/cat.py`, `tests/test_cat.py` |
| LZP1 | `pointer(window)`: Tk's `winfo_pointerxy()` as `(x, ground - y)`; None for no work area, Tk's error, (-1, -1); never raises | `deskcat/windows/window.py`, `tests/test_windows_window.py` |

Decisions and why:

- The cat keeps no flag for the chase. The brain's state is the
  one truth, so the menu's Sleep, the minute's end and whatever
  comes later end the chase for the cat too, with no second place
  to forget.
- `chase()` sets what is shown at once: `asleep` is read from the
  animation, and a cat told to chase must not say "asleep" until
  the next tick.
- The pointer is a function beside `tk_root` and `hide`: the two
  windows are held to the same public methods and macOS is not
  touched.
- The pointer's place is given as it is. The half cat's width
  that brings the cat's middle under the dot belongs to the app,
  which knows both.
- `pointer()` never raises: it is to be asked inside the tick,
  where an error ends the cat.

Lessons:

- A mutation that no test can see yet is written down with the
  item that will make it visible (the show in `stop_chase()`,
  for LZ3), not hidden.
- 600 ticks of 0.1 s are not 60 s to a float. Tests of a minute's
  end tick in halves.

Known and left: a chasing cat stands still (LZ3). Picking it up
or clicking it is not right yet (LZ2b). `pointer()` has never
been called on a real Tk.

## 69. A hand meets a chasing cat; the dot's window is made (items LZ2b and LZP2a, 2026-11-30)

Round 48, one item for each agent, the two the owner named. LZP2
was two things and was cut; its first part went out.

| Item | What it holds | Where |
|---|---|---|
| LZ2b | `pick_up` also calls the brain's `end_chase()`; `poke` returns at once for a chasing cat | `deskcat/cat.py`, `tests/test_cat.py` |
| LZP2a | `Dot(root)`: a `Toplevel` of the cat's root, withdrawn first, no border, on top, the cat's `KEY_COLOUR` see-through, `DOT_SIDE = 14` square, one canvas, one circle in `DOT_COLOUR = "#ff1a1a"` | new `deskcat/windows/dot.py`, new `tests/test_windows_dot.py` |

Decisions and why:

- Picking the cat up ends the chase for good: a cat is put down
  standing, and a game that came back by itself after a drop
  would surprise. The brain ignores each of `wake()`,
  `arrived()` and `end_chase()` in any state but its own, so the
  three stand side by side and a standing cat draws nothing.
- A click on a chasing cat does nothing. With the dot on the
  pointer, a click on the cat is the user reaching for something
  under it, not ending the game.
- The dot is a window of its own and the pointer is left alone:
  a changed pointer would outlive a crash.
- A `Toplevel` and not a second `Tk`: one Tk, one main loop.
- One key colour for the whole cat, taken from `window.py`.
- The disc will stand up-left of the pointer's tip (LZP2b), so
  the tip's pixel is see-through and clicks go to what is under
  it. No click-through style is set by hand.

Lessons:

- "Make, show, hide" read as one item and was two: what a thing
  is, and what is done with it.
- A test that holds the order of every call of `__init__` is
  strict on purpose; the next item that touches it is told.

Known and left: a chasing cat still stands (LZ3). The dot cannot
be shown or placed yet (LZP2b). Size, red and the circle's
corners are from memory until seen on a PC.

## 70. A chasing cat runs to the pointer; the dot can be shown (items LZ3a and LZP2b, 2026-11-30)

Round 49, one item for each agent, the two the owner named. Each
was two things and was cut; the first part of each went out.

| Item | What it holds | Where |
|---|---|---|
| LZ3a | `Cat.tick(seconds, now, pointer_x=None)`; `_run_toward`: the pointer brought inside the ground, then `walk_toward` at `RUN_PACE (3.0) * pace_at(energy)` unless within `CHASE_REACH (8.0)` | `deskcat/cat.py`, `tests/test_cat.py` |
| LZP2b | `Dot.show()` (`deiconify`) and `Dot.hide()` (`withdraw`), asked of the dot's own window only | `deskcat/windows/dot.py`, `tests/test_windows_dot.py` |

Decisions and why:

- The pointer comes in with the tick and is not kept: it is new
  on every tick, and a cat that is not chasing never looks at it,
  so every other cat ticks exactly as before.
- The brain is asked before the cat runs. On the tick the minute
  ends, the cat is no longer chasing and stays where it is.
- Within 8 points the cat stands and does not turn. Without that
  a pointer held still over the cat flips it left and right.
- The edge counts as the dot: a dot beyond the ground is chased
  to the edge, and there the cat is "at it".
- A tired cat runs slower by the same share as it walks slower.
  One rule for the pace, used twice.
- A bad pointer is refused where it would be used, with the
  world's own rule; the loop is to keep it away (LZ6).
- The dot is shown and hidden through its own window, never the
  root: the root is the cat, and the cat may be away behind a
  full-screen app.

Lessons:

- "The check takes new names by itself" was my guess about a test
  I had not read. The agent stopped at the one line that had to
  change and asked. A brief says what was read and what was
  guessed.
- "Runs to the pointer" and "stands within reach" together mean
  the cat ends near the dot, not on it. The agent held that with
  a test and said so, where the brief's words were looser.

Known and left: a running cat shows idle (LZ3b). The dot has no
place yet (LZP2c). Speed and reach are guesses until seen.

## 71. A running cat shows the walk; the dot has a place (items LZ3b and LZP2c, 2026-11-30)

Round 50, one item for each agent, the two the owner named. Each
was one thing and went out whole.

| Item | What it holds | Where |
|---|---|---|
| LZ3b | `Cat._ran`: down at the start of every `_think` and in `chase()`, up where `_run_toward` calls `walk_toward`; `_show`: chasing and `_ran` shows "walk" | `deskcat/cat.py`, `tests/test_cat.py` |
| LZP2c | `Dot.move_to(x, y)` in Tk's own counting: `geometry("+{round(x) - DOT_SIDE}+{round(y) - DOT_SIDE}")` | `deskcat/windows/dot.py`, `tests/test_windows_dot.py` |

Decisions and why:

- The walk is shown for "chasing and ran", both asked. The flag
  alone would show a walk for a cat whose chase has ended; the
  state alone would show a cat walking on the spot at the dot.
- The flag is put down in `chase()` too, so a second chase
  begins standing whatever the first ended with.
- The dot is placed in Tk's counting and not in the logic's. The
  cat needs the ground; the dot does not, and each thing that is
  not asked is a thing that cannot be missing.
- The window's lower right corner comes to the place, so the
  pointer's tip is outside the dot's window and a click goes to
  what the user aims at. No click-through style is needed.

Lessons:

- A mutation that could not be seen was written down in LZ2a,
  carried through two items and closed here, by the item that
  made it visible. It was run again by the main agent, not only
  believed.
- A rule that makes no difference at the size in use (round
  first or take the side off first, at 14) still gets a test, at
  a size where it does (9).
- An agent that says "my first run of the mutation did not
  apply; I redid it" is worth more than a clean table.

Known and left: the minute's end is only "idle" (LZ4 makes it a
win). Nothing moves the dot yet (LZP3). On a PC: `+-14+-14`, a
place kept while hidden, the click past the dot.

## 72. The cat lands when it has won; the dot goes to the pointer once (items LZ4a and LZP3a, 2026-11-30)

Round 51, one item for each agent, the two the owner named (LZ4
and LZP3). Both were a little too big and were cut first; only
the first part of each went out.

| Item | What it holds | Where |
|---|---|---|
| LZ4a | `Cat._think`: in a chase before the brain's tick and idle after it sets `_landing`, so the cat shows `land` once (0.2 s), busy as after a fall, then stands idle | `deskcat/cat.py`, `tests/test_cat.py` |
| LZP3a | `Dot.follow()`: the dot's own `winfo_pointerxy()`, then `move_to(x, y)`; nothing moved for (-1, -1) or a `TclError` | `deskcat/windows/dot.py`, `tests/test_windows_dot.py` |

Decisions and why:

- The win is the end of the minute and nothing else. A chase
  that was stopped, or ended by a hand or by Sleep, shows no
  land: those are the user ending the game, not the cat.
- The cat lands where it stands and is not put on the dot. It is
  within 8 points of it when it got there; when it did not, a
  jump across the screen would be worse than a win a little off.
- The land is the fall's own (`_landing`), not a second flag. The
  cat is busy for it by the rule that is already there, and
  nothing new has to be kept apart from it.
- The dot asks its own window where the pointer is, in Tk's
  counting, the same counting `move_to` takes. The cat's
  `pointer()` would bring in the work area and the cat's window
  for nothing.
- Inside what a timer will call, only the error Tk raises for a
  window that is gone is caught. Any other one is a fault and is
  to be seen.

Lessons:

- A source is not bent round a test. The agent wrote `place =
  self.move_to; place(x, y)` so that the test of Tk's names would
  not take `move_to` for one of Tk's, and said so in its report.
  The right end to turn was the test: a call on `self` is the
  dot's own. An agent told "only this one test may change, and
  only by this name" will keep to it; the limit was mine and was
  too narrow.
- The try on a copy right before sending named all five tests
  that moved, and no other did.
- Two agents running the whole suite at the same time see each
  other's new tests in the count; the brief said so beforehand,
  and neither stopped over it.

Known and left: after the land the cat stands and does not sit
yet (LZ4b). No timer calls `follow()` (LZP3b); a `TclError` out
of `move_to` would still be raised. On a PC: the (-1, -1) answer,
the disc up-left of the tip, a place kept while hidden.

## 73. The cat sits after its win; the dot follows on a timer (items LZ4b and LZP3b, 2026-11-30)

Round 52, one item for each agent, the two the owner named. LZ4b
went out whole; LZP3b was cut first (starting the timer went out,
stopping it is LZP3d).

| Item | What it holds | Where |
|---|---|---|
| LZ4b | `Cat._won`: up with `_landing` on the win's tick, down in `tick` where the land is cleared (the cat is sat down there) and in `pick_up` | `deskcat/cat.py`, `tests/test_cat.py` |
| LZP3b | `FOLLOW_MS = 33`; `Dot.start()` (one timer only); `Dot._step()`: `follow()`, then `after(FOLLOW_MS, self._step)` on the dot's own window; a `TclError` ends the timer and is not raised | `deskcat/windows/dot.py`, `tests/test_windows_dot.py` |

Decisions and why:

- The cat is sat down when the land is over, not on the win's
  tick. `cat.sitting` never says "sitting" of a cat that shows
  the land, and a hand that takes the cat in the land has
  nothing to undo but the flag.
- The flag is put down in `pick_up`. Nothing else ends a land,
  so it is never up for the land of a fall.
- The dot's step moves first and sets the next after it, the
  other way round from the cat's tick. The cat must go on after
  one bad tick; a dot with a fault is better still than telling
  the same fault 30 times a second.
- A `TclError` in a step means the window is gone: the timer
  ends and nothing is raised. `start()` after it begins anew.
- 33 ms: about three steps of the dot for each tick of the cat.
  A guess until it is seen on a PC.

Lessons:

- A mutation that no test can catch is worth one sentence saying
  why, not a test that pretends. "The flag not forgotten after
  the sit" hides behind `pick_up`; the agent said so and kept the
  line.
- A mutation of mine did not apply (the text I looked for had a
  comment in between) and the tests "passed". The check that it
  applied is the one failed test: no failure, look again.
- Told plainly that a test may be changed in the smallest way
  for honest code, the agent wrote calls on `self` without going
  round anything.

Known and left: nothing stops the dot's timer (LZP3d), and it is
not joined to showing and hiding (LZP3c or LZP5). The loop takes
no pointer yet (LZ5), so nothing starts a chase. On a PC: whether
33 ms is smooth, the timer of a hidden dot, `after` on a window
that is gone.

## 74. The loop takes a pointer; the dot's timer can be stopped (items LZ5a and LZP3d, 2026-11-30)

Round 53, one item for each agent, the two the owner named. LZ5
was cut first (LZ5a went out, `chase(on)` is LZ5b); LZP3d went
out whole.

| Item | What it holds | Where |
|---|---|---|
| LZ5a | `Loop(window, path, rng, pointer=None)`: kept, refused unless None or something to call; `can_chase` (a pointer was handed in); `chasing` (running and the cat's own `chasing`) | `deskcat/loop.py`, `tests/test_loop.py` |
| LZP3d | `Dot.stop()`: `_waiting` put to None, then `after_cancel` of what waited, on the dot's own window; a `TclError` is not raised | `deskcat/windows/dot.py`, `tests/test_windows_dot.py` |

Decisions and why:

- The pointer is a thing to call and not a number: where the dot
  is, is asked anew on every tick of a chase, and only then.
- A wrong pointer is refused when the loop is made. Left to the
  first tick of a chase it would end the cat a minute into the
  first game.
- `can_chase` is true before the start: the menu is made round a
  loop that has not started, and the entry is in it or is not.
- `chasing` is false for a loop that is not running, as every
  other thing such a loop is asked.
- `stop()` puts `_waiting` down before it asks Tk. Whatever comes
  of the asking, nothing waits, and `start()` begins anew.
- Showing and hiding are not tied to the timer inside the dot.
  The app does both pairs (start then show, hide then stop), so
  the order stands in one place and can be read there.

Lessons:

- "Reading only" is a good first cut of an item that joins two
  layers: what is taken in and what can be asked goes out first,
  with every test that exists unchanged, and what changes a
  cat's doing comes after it.
- An agent that changes one sentence outside its brief because
  it had become untrue, and says so, has done the right thing.
- A mutation that passed was answered with a test, in the same
  item, and told.

Known and left: nothing starts a chase through the loop (LZ5b),
the loop never calls its pointer (LZ6), the menu has no entry
(LZ7), the app hands no pointer over and makes no dot (LZP4,
LZP5). On a PC: no step after `stop()`, `after_cancel` on a
window that is gone.

## 75. The loop starts and stops a chase; the dot as an x for the cat (items LZ5b and LZP4a, 2026-11-30)

Round 54, one item for each agent, the two the owner named. LZ5b
went out whole; LZP4 was cut first (LZP4a went out, the app
handing the pointer over is LZP4b).

| Item | What it holds | Where |
|---|---|---|
| LZ5b | `Loop.chase(on)`: nothing for a loop that is not running or has no pointer; else `cat.chase()` or `cat.stop_chase()`, then `refresh()` | `deskcat/loop.py`, `tests/test_loop.py` |
| LZP4a | `pointer_x(window)`: `pointer(window)`'s x less `window._side / 2`, None when that says None | `deskcat/windows/window.py`, `tests/test_windows_window.py` |

Decisions and why:

- The loop is the one door to a chase for the menu. It refuses
  without a pointer, so a cat is never sent after a dot nobody
  can find.
- The loop draws the cat anew itself. After Sleep the menu does
  that; here the one who starts the chase does, so whoever calls
  cannot forget it, and a cat that slept is up at once and not a
  second later.
- Half the side comes off the pointer's x because the cat's x is
  its left corner. With it the cat's middle is under the dot.
- Nothing is rounded or held inside the ground in the window
  layer. The cat does both, and one place for a rule is enough.

Lessons:

- Twice now an agent has made one sentence outside its brief
  true and said so. That is wanted, and is now what the briefs
  expect.
- "By reading only, which tests will move" is a useful thing to
  ask of the agent that knows the file; the try on a copy before
  the next item still has the last word.

Known and left: the loop never calls its pointer (LZ6), the menu
has no entry (LZ7), the app hands no pointer over and makes no
dot (LZP4b, LZP5). On a PC: whether the cat's middle stands under
the dot.

## 76. The loop asks where the dot is; the app hands the pointer over (items LZ6a and LZP4b, 2026-11-30)

Round 55, one item for each agent, the two the owner named. LZ6
was cut first (LZ6a went out; a bad answer is LZ6b); LZP4b went
out whole.

| Item | What it holds | Where |
|---|---|---|
| LZ6a | `Loop.tick`: with a pointer and a cat that is chasing as the tick begins, the pointer is called once and its answer goes to `Cat.tick(seconds, now, pointer_x)` | `deskcat/loop.py`, `tests/test_loop.py` |
| LZP4b | `Loop(window, path, random.Random(), functools.partial(pointer_x, window))` in `_stay` | `deskcat/windows/app.py`, `tests/test_windows_app.py` |

Decisions and why:

- The pointer is asked only in a tick of a chase. In every other
  tick Windows is not asked for anything new, so a cat that does
  not chase costs what it cost before.
- It is asked right before the cat's tick, after a long gap is
  dealt with: the cat gets where the dot is now, not where it
  was before the computer slept.
- An error out of the pointer is let through. The window layer's
  one raises for nothing it can foresee, so an error is a fault.
- A `partial` and not a `lambda`: a test can look into it and
  see whose window it asks.

Lessons:

- A try on a copy tells apart the tests that fail for the thing
  itself from those that fail for a fake that is one argument
  short: 13 failures were one test and one line of a fixture.
- What an agent finds "not held by a test" is written down as
  known, not hurried into a test in an item that did not ask for
  it.

Known and left: a bad answer of the pointer still raises out of
the cat (LZ6b). Nothing starts a chase: the menu has no entry
(LZ7) and the app makes no dot (LZP5). On a PC nothing of the
laser dot is seen yet.

## 77. A bad answer counts as none; the app makes a dot (items LZ6b and LZP5a, 2026-11-30)

Round 56, one item for each agent, the two the owner named. LZ6b
went out whole; LZP5 was cut in three first and only its first
part went out.

| Item | What it holds | Where |
|---|---|---|
| LZ6b | `_place(answer)`: a real number as it is (an `int` or `float`, no `bool`, within the largest float), None for anything else; `Loop.tick` hands `_place(answer)` to the cat | `deskcat/loop.py`, `tests/test_loop.py` |
| LZP5a | `dot = Dot(root)` in `_stay`, after the root is taken and before the loop is made | `deskcat/windows/app.py`, `tests/test_windows_app.py` |

Decisions and why:

- The loop's rule for a real number is the cat's own, word for
  word. With a looser one the cat would still raise inside a
  tick; with a tighter one a good place would be dropped.
- The cat keeps its refusal. The loop is not the only one that
  may ever tick a cat.
- A wrong answer is the screen's doing and costs one tick of
  standing. An error is a fault in the code and is let through.
- The dot is made before the loop. Whatever goes wrong making a
  window then goes wrong before anything was started, and there
  is one way out for both windows.
- Nothing is done for the dot at the end: it hangs on the root
  and goes with it.

Lessons:

- A try with 76 failures was one missing fake. The second try,
  with the fake in, is what told the size of the item: none.
- Where the agent's reading and the main agent's decision differ
  (after the start, before the loop), the brief says which and
  why, in one sentence; the agent built it without a question.
- A fake that answers any name with something to call says
  "true" to every question. The next item must give it a plain
  `chasing = False`.

Known and left: the menu has no entry (LZ7), so nothing starts a
chase. The dot is never shown (LZP5b) and does not go away with
a hidden cat (LZP5c). On a PC: that the unseen dot takes no click
and has no entry in the taskbar.

## 78. The dot comes out with the chase; the menu holds "Laser dot" (items LZP5b and LZ7a, 2026-11-30)

Round 57, one item for each agent, the two the owner named. Both
went out whole, one after the other and not side by side.

| Item | What it holds | Where |
|---|---|---|
| LZP5b | In the app's `tick()`, after the driver's: `loop.chasing` asked once; on a change the dot is started and then shown, or hidden and then stopped; the flag `dot_out` | `deskcat/windows/app.py`, `tests/test_windows_app.py` |
| LZ7a | `Menu._without_switch()`: the fixed entries and, for a loop that can chase, `Entry("laser", "Laser dot", checked=...)` after Sleep; `entries` and `choose` both use it | `deskcat/menu.py`, `tests/test_menu.py`, named places in `tests/test_windows_app.py` and `tests/test_windows_startup.py` |

Decisions and why:

- The app asks the loop on each tick and keeps only "is the dot
  out". A chase begins from the menu and ends by a hand or by
  itself after its minute, so there is no one place that could
  tell the app; asking is the one path for all of them.
- After the driver's tick: a chase whose minute ends in a tick
  takes its dot along in that tick.
- Started, then shown: the first step puts the dot at the
  pointer, so it is never seen where the last chase left it.
  Hidden, then stopped: from the hiding on nothing is seen,
  whatever comes of the stopping.
- The menu asks `loop.can_chase` as it is. A stand-in in a test
  that does not know the word learns it; the code gets no guard
  for the sake of a test.
- One private thing gives the entries that need no login switch.
  What is shown and what can be chosen come from the same place,
  and Quit still never waits on the registry.
- Choosing "Laser dot" does nothing yet, on purpose: the entry
  and the choosing are two items.

Lessons:

- An item whose change is in one file can still move tests in
  another agent's file. The try on a copy shows it, and then the
  two items go out one after the other: no file is in two hands
  at one time.
- The try is run again right before the second item goes out.
  Here the first item's new test was an eleventh that moved; one
  line in a fake (`can_chase = False`) kept it as it was.
- A fake that answers every name with something to call says
  "yes" to every question asked as a word. Each new word the
  code asks must be given to it as a plain value.

Known and left: choosing "Laser dot" does nothing (LZ7b). A cat
sent away while it chases leaves its dot out (LZP5c). The first
lines of `windows/dot.py` still say nothing makes a dot. No run
or pounce frames (LZA1 to LZA4). On a PC: the entry is seen with
no tick, and nothing happens when it is chosen.

## 79. The laser dot is joined: the choice, and the dot of a cat sent away (items LZ7b and LZP5c, 2026-11-30)

Round 58, one item for each agent, the two the owner named. Both
went out whole and side by side: the tries showed that neither
moves a test in the other's files.

| Item | What it holds | Where |
|---|---|---|
| LZ7b | `Menu.choose`: `elif key == "laser": self._loop.chase(not entry.checked)`, after the look whether the cat has started | `deskcat/menu.py`, `tests/test_menu.py` |
| LZP5c | `watch()`: a cat that is sent away has a dot that is out hidden, then stopped, and `dot_out` put down | `deskcat/windows/app.py`, `tests/test_windows_app.py` |

How the laser dot goes now, from end to end (Windows): a right
click, "Laser dot"; the menu tells the loop to chase; the cat
chases and is shown at once; the app's next tick finds the chase,
starts the dot at the pointer and shows it; on each tick of the
chase the loop asks the window where the pointer is and the cat
runs there; after a minute the cat lands and sits, and the tick
that finds no chase takes the dot back. A second choice stops it
the same way.

Decisions and why:

- The menu tells the loop the other way than the entry it just
  looked up shows. One question to the loop, at the choice, not
  when the menu opened: a chase may have ended in between.
- The menu draws and saves nothing for it: the loop shows the
  cat itself, and a chase is not in the save file.
- A cat sent away has no ticks, so nothing would take its dot
  back, and the dot has a timer of its own. So `watch()` takes
  it back where it hides the cat. The way back needs nothing: its
  tick finds the chase and brings the dot out.
- The chase is not ended by being sent away. The loop counts the
  time away as rest, and the chase's minute goes on where it
  stood. Whether that is wanted is a pick to make later.

Lessons:

- Two tries before a round say whether the items can go side by
  side. Round 57 they could not; here they could.
- An agent that runs the suite while the other one is in the
  middle of an edit sees failures that are not its own. Told
  beforehand, both ran it again and went on.
- Each half of a joining can be held by tests while nothing
  holds the two together: no test yet chooses "Laser dot" in the
  real app and sees the dot. It is on the list (LZP6).

Known and left: no run or pounce frames (LZA1 to LZA4); no test
of the joined thing in the app (LZP6); the first lines of
`windows/dot.py` are stale (LZP7); the lines for the owner's look
and the spec's section 5 in full (phase D). On a PC: all of it.

## 80. Six run frames; the joined laser dot held by a test (items LZA1a and LZP6, 2026-11-30)

Round 59, one item for each agent, the two the owner named, side
by side. LZA1 was cut first (LZA1a went out: the frames; putting
them into the table is LZA1b); LZP6 went out whole.

| Item | What it holds | Where |
|---|---|---|
| LZA1a | `RUN`: six frames, each the standing cat with rows 27 to 31 redrawn; in no table, used by nothing | `deskcat/sprites.py`, `tests/test_sprites.py` |
| LZP6 | Two tests: "Laser dot" chosen in the real app's opened menu starts the chase, the next tick brings the dot out, the tick shows; a second choice or the minute's end takes it all back | `tests/test_windows_app.py` |

Decisions and why:

- Only the legs move in the run, as in the walk. The head and the
  back stay, so the cat does not jump about in its 32 pixels and
  a frame is five rows of drawing.
- A run and not a fast walk by three things a test can hold: the
  legs go in pairs, they reach further than any walk frame, and
  in one frame no foot is on the ground.
- Drawing and showing are two items. A new name in `sprites.py`
  moves no test; a new entry in the table will.
- LZP6 is a test only. Had the joined thing not worked, the item
  was to report it and mend nothing.

Lessons:

- Art cannot be tested for looking right. What can be held is
  what would be a plain fault: a row of the wrong length, a new
  letter, a leg cut off from the body, a foot with no outline.
  The rest is looked at as text by the agent and by the main
  agent, and waits for the owner's eye.
- A count from memory in an item can be one off (the belly's line
  is row 26). The agent said so and went by the file.
- A question asked with an item ("how long until the dot comes
  for a sleeping cat?") got its answer from the code: a tenth of
  a second. Nothing had to be built for it.

Known and left: `RUN` is in no table and is shown by nothing
(LZA1b, LZA2); no pounce (LZA3, LZA4); the first lines of
`windows/dot.py` (LZP7); phase D's lines. On a PC: whether the
run reads as a run.

## 81. "run" in the table; the dot's own words (items LZA1b and LZP7, 2026-11-30)

Round 60, one item for each agent, the two the owner named, side
by side, both whole.

| Item | What it holds | Where |
|---|---|---|
| LZA1b | `"run": Animation(RUN, fps=10, loops=True)` right after "walk" | `deskcat/sprites.py`, `tests/test_sprites.py` |
| LZP7 | Words only: the file's first lines and `_step`'s say what is true since the app uses the dot | `deskcat/windows/dot.py` |

Decisions and why:

- Ten frames a second. A speed has to divide the app's ten ticks
  a second; five would hold a frame for two ticks while the cat
  covers 36 points. A guess until it is seen.
- The tests keep v1's numbers under v1's names and put what came
  later next to them. The spec's v1 lines stay checkable as they
  were written.
- A words-only item is checked by a checksum of the file's code
  without its docstrings, taken before the item goes out.

Lessons:

- Stale words are an item of their own, small and named, not a
  thing slipped into the next change of that file.
- Reading for stale words finds more than the line that was
  named: `_step` said "the cat lives on", which is not so for the
  first step.

Known and left: nothing plays "run" (LZA2); no pounce (LZA3,
LZA4); an error in a later step of the dot's timer goes into Tk;
phase D's lines.

## 82. The chasing cat shows the run; five pounce frames (items LZA2 and LZA3a, 2026-11-30)

Round 61, one item for each agent, the two the owner named, side
by side. LZA2 went out whole; LZA3 was cut and its first part
went out.

| Item | What it holds | Where |
|---|---|---|
| LZA2 | In `Cat._show` a chasing cat that ran in the tick shows "run" (it was "walk") | `deskcat/cat.py`, `tests/test_cat.py`, `tests/test_loop.py` |
| LZA3a | `POUNCE`: five frames of one leap on the spot, and `_lifted(frame, lift)`; in no table, used by nothing | `deskcat/sprites.py`, `tests/test_sprites.py` |

Decisions and why:

- One name in the source is one item, even with 12 test
  functions behind it: they cannot move apart from it, and eight
  of them hang on one helper (`in_mid_run`).
- The run has the walk's count and speed (six frames, ten a
  second), so every test that counts frames by ticks kept its
  sums and only the name changed.
- The pounce moves the whole cat, the head too. The window stays
  where it is while an animation plays, so the leap is up and
  down inside the cat's own 32 rows: three rows low, one up,
  three up, one up, two low. The standing cat leaves four rows
  free above its ears; that is the room there is.
- The eyes stay open. The land's first frame is the same crouch
  with the eyes shut, and the two must not be one frame.
- What the tests hold of a drawing is what can be counted: how
  high its top is, which half of the bottom row is clear, the
  eyes. That it looks like a pounce is for the eye.
- The art went to `platform`: nothing of its own is left in the
  laser dot, and the open work is spread over both.

Lessons:

- A try right before sending gave the exact list (37 cases, 12
  functions); the agent ran it again and got the same. An item
  with a true list goes through without a question.
- Words about a thing live in other files too: "nothing plays it
  yet" stands above "run" in `sprites.py`, the other agent's file
  in this round. It is a named item (LZA2w), not a thing slipped
  in.

Known and left: the words above "run" in the table (LZA2w); the
pounce is in no table (LZA3b) and the win plays the land (LZA4);
no test holds that the pounce's legs are closed; an error in a
later step of the dot's timer goes into Tk; phase D's lines. On a
PC: whether the run and the pounce read as what they are.

## 83. "pounce" in the table; the win's tests made ready (items LZA3b and LZA4a, 2026-11-30)

Round 62, one item for each agent, the two the owner named, side
by side. LZA3b went out whole; LZA4 was cut and its first part, a
change of tests only, went out.

| Item | What it holds | Where |
|---|---|---|
| LZA3b | `"pounce": Animation(POUNCE, fps=10, loops=False)` at the end, after "land" | `deskcat/sprites.py`, `tests/test_sprites.py` |
| LZA4a | `WIN`, `WIN_FRAMES`, `WIN_TICKS` above `winner`; the tests of the win hold name, frames and ticks by them | `tests/test_cat.py` |

Decisions and why:

- Ten frames a second for the pounce: all that moves in the
  table goes at ten, and the cat is busy while its win shows, so
  half a second is long enough. A guess until it is seen.
- The win was to change in one name of the source, and the try
  said 21 test functions in three files, many counting the
  land's two ticks by hand. So the tests went first: one place
  says what the win shows, with nothing changed in the cat. After
  it the same try says 5.
- A change of tests only is checked by mutations of the source
  run before and after: the same ones must fail the same tests.
  And by a made-up win of another length put in for one run: the
  counts hold for one, three and five frames.
- A fall's land keeps its own name in the tests. The win and the
  fall share a flag in the cat, not a meaning.

Lessons:

- When one small change of the source moves many tests, the cut
  is not in the source: make the tests say the thing in one
  place first, as its own item, and the change after is small.
- The try is run twice: before the cut, to see the size, and
  after the first part, to see that the cut did what it was for.
- Two agents side by side with mutation checks see each other's
  broken moments. Each was told which files are the other's and
  to run again; neither stopped for it.

Known and left: nothing plays "pounce" and the win plays the land
(LZA4b: five tests of the loop and the menu move); the words
above "run" in the table (LZA2w); no test holds that the pounce's
legs are closed; an error in a later step of the dot's timer goes
into Tk; phase D's lines.

## 84. The win plays the pounce (item LZA4b, 2026-11-30)

Round 63, one item and one agent, on the owner's word: `logic`
alone. It went out whole.

| Item | What it holds | Where |
|---|---|---|
| LZA4b | In `Cat._show` a landing cat shows `"pounce" if self._won else "land"`; `WIN = "pounce"` in the tests | `deskcat/cat.py`, `tests/test_cat.py`, `tests/test_loop.py`, `tests/test_menu.py` |

Decisions and why:

- The win and the land of a fall keep sharing the flag
  `_landing`: it is the cat's "busy with what plays once", and
  `_won` says which of the two it is. A second flag would have
  had to be asked in every place the first one is.
- So the win lasts as long as its animation: half a second now.
  Nothing counts it; the player says when it is finished.
- The tests of the loop and the menu take `WIN` from the cat's
  tests. What the win shows is written by hand once.
- A test that held "no win" by the land's first frame never
  being drawn would have gone on passing and held nothing. It
  holds both frames now. A try shows what fails, not what stops
  meaning anything: that takes reading for the old name.

Lessons:

- After the tests went first (section 83) the change was one
  name and one line, and the agent's try matched the main
  agent's to the test.
- An agent that does a little more than asked says so in its
  report (the menu's test chooses on every tick of the win). It
  was read and kept.

Known and left: words in `sprites.py` ("nothing plays it yet",
three places) and in `menu.py` ("held, falls or lands", two
places) are behind (LZAw); no test holds that the pounce's legs
are closed; an error in a later step of the dot's timer goes into
Tk; phase D's lines. On a PC: whether the pounce can be seen in
half a second.

## 85. The words after the art (items LZAw1 and LZAw2, 2026-11-30)

Round 64, words only, one file for each agent, side by side.

| Item | What it holds | Where |
|---|---|---|
| LZAw1 | Three places said "nothing plays it yet"; they say who plays the run and the pounce | `deskcat/sprites.py` |
| LZAw2 | Two places said "held, falling or landing"; they name the pounce of a win too | `deskcat/menu.py` |

Decisions and why:

- Two files are two items, also for words. Each went to the
  agent whose file it is.
- Checked by a checksum of each file's code without its comments
  and docstrings, taken before the items went out. A words-only
  change that moved one token would show.

Lessons:

- Words go stale in the files next to the one that changed. The
  agent that changes a thing names them in its report; they are
  collected and done after the last change, in one reading.
- The reading found two more loose places, one of them the main
  agent's own words from the round before. They are listed, not
  slipped in.

Known and left: two loose places in words (LZAw3); no test holds
that the pounce's legs are closed; an error in a later step of
the dot's timer goes into Tk; phase D's lines.

## 86. Two loose places in words (item LZAw3, 2026-11-30)

Round 65, words only, one item and one agent on the owner's word.

| Item | What it holds | Where |
|---|---|---|
| LZAw3 | "as the walk, the run, the fall and the land go" for "as all that moves"; "no random number is drawn" for "nothing is drawn", in two places | `deskcat/sprites.py`, `deskcat/cat.py` |

Decisions and why:

- Whole, to one agent: three sentences in comments. Round 64's
  two files went to two agents because two were at work, not
  for their size.
- "Drawn" has two meanings in this project since the cat has
  art for its win: a frame is drawn, a random number is drawn.
  Where a number is meant the words say "random number".
- Names of tests keep "nothing_is_drawn": a name is code, and
  the generator stands next to it in the test.

Lessons:

- A word that was plain when written can turn double when a
  later item brings its other meaning into the same place.

Known and left: no test holds that the pounce's legs are closed;
an error in a later step of the dot's timer goes into Tk; phase
D's lines.

## 87. The owner's list gets "Start at login" (item LZD1, 2026-11-30)

Round 66, the main agent's own item, docs only. LZD was cut in
three; the first part is the lines that had waited as "S1n" since
round 45.

| Item | What it holds | Where |
|---|---|---|
| LZD1 | Lines 34 to 41 of W3k: what to do on a PC for "Start at login", and what to look for | `TODO_CHECKLIST.md`, item W3k |

Decisions and why:

- A note under "For the owner's look" is a question; a line of
  W3k is a thing to do with a thing to see. Each note was turned
  into that, and several notes about Task Manager became one
  line that walks through it.
- A number in a line is tried with the code first: a folder path
  of 107 characters still gives a command, 108 gives none.
- One note was left out with its reason: a grey switch with a
  tick cannot come about with the real switch.
- One line is new and from no item: the switch does not look at
  what the value says, so a cat that was moved shows a tick for
  the old place.

Lessons:

- Lines for the owner's look that are put off round after round
  pile up: S1n stood in twenty lists before it was done. Notes
  are best written into W3k with the item that brings them, as
  F2b and F4b did.

Known and left: the laser dot's lines for W3k (LZD2); the spec's
section 5 (LZD3); a moved cat's tick; no test holds that the
pounce's legs are closed; an error in a later step of the dot's
timer goes into Tk.


## 88. The dot's lines for the owner, and the furniture's facts (items LZD2a and FU0, 2026-12-01)

No code changed.

| Item | What it holds | Where |
|---|---|---|
| LZD2a | Lines 42 to 45 of W3k: what to do on a PC for the laser dot by itself, and what to look for | `TODO_CHECKLIST.md`, item W3k |
| FU0 | The report of `logic` on furniture: what there is, what is missing, 16 proposed picks, the items FU1 to FU15 and FUP1 to FUP10 | `TODO_CHECKLIST.md`, round 67 |

Decisions and why:

- LZD2 was 18 notes and is cut by what is looked at: the dot by
  itself, the dot that follows with the cat that runs, and the
  menu with the art. One part a round.
- What a line of W3k says the cat should do is read from the
  code first: a pointer beyond an edge is chased to that edge,
  and a pointer that Tk calls "not on this screen" leaves the cat
  standing for that tick.
- A note that cannot be seen by itself goes to the line where it
  can: "a place given while hidden is kept" shows only as a flash
  when the dot comes out, which is LZP5b's.
- Furniture begins as the laser dot did: facts first, by reading
  only; the picks are made after, by the main agent, and nothing
  is built before them.

Lessons:

- Reading a file for one thing shows another: the words of
  `pointer()` and `pointer_x()` were behind the code. Such a find
  is listed as its own small item and not mended on the way.

Known and left: the furniture's plan (FU-plan); the rest of the
laser dot's lines (LZD2b, LZD2c); the spec's section 5 (LZD3);
the words in `window.py` (LZPw); no test holds that the pounce's
legs are closed (LZAt); a moved cat's tick; an error in a later
step of the dot's timer goes into Tk.

## 89. The furniture's plan (items FU-plan and LZPw, 2026-12-01)

No code changed; one sentence of a docstring did.

| Item | What it holds | Where |
|---|---|---|
| FU-plan | The picks for furniture (15 decided, one put off) and the order of its phases | `TODO_CHECKLIST.md`, round 68 |
| LZPw | The docstring of `pointer_x()` says who calls it | `deskcat/windows/window.py` |

The plan in short (nothing of it is built):

- A piece of furniture is plain data in the logic: a name, an x
  on the ground, standing or put away. The Windows layer draws
  it in a small window of its own, as the laser dot is one.
- The bed comes first, since the cat can use it with the sleep
  frames it has. Then the post, then the box.
- One ticked entry in the cat's menu for each piece. Choosing it
  puts the piece beside the cat; choosing it again puts it away.
- Where a piece stands goes into the save file under
  `furniture`, with the next save.
- No random number is drawn for furniture, so a cat without any
  behaves, draw for draw, as it does today.
- Four phases for the bed: seen, saved, dragged, slept in.

Decisions and why:

- `State.furniture` is an empty dict by default and not None:
  every reader asks the same thing, and two States with nothing
  standing are equal, so the tests that compare a whole State
  stand.
- Pieces stay on top of other windows as the cat does; a bed
  behind the browser would be lost. Which of two such windows is
  in front is known from memory only, so it is a line for the
  owner's look when it is built.
- The post's and the box's numbers are put off: nothing of the
  bed hangs on them, and a number picked before its piece is
  drawn is a guess.

Lessons:

- A note made in passing can be wrong: round 67 called two
  docstrings stale, and one of them was true. The item that
  mends words is written after the words are read again, and
  says what it found.

Known and left: nothing of furniture is built (FU1 and FUP1 are
first); the rest of the laser dot's lines (LZD2b, LZD2c); the
spec's section 5 (LZD3); no test holds that the pounce's legs
are closed (LZAt); a moved cat's tick; an error in a later step
of the dot's timer goes into Tk.

## 90. The bed is drawn and a piece's window is made (items FU1a and FUP1, 2026-12-01)

Nothing uses either yet.

| What | Where | How it works |
|---|---|---|
| The furniture's palette | `deskcat/sprites.py`, `FURNITURE` | Clear, and four solid colours under capital letters: `K` outline, `B` rim, `S` the rim's shaded band, `C` cushion. The cat's palette has small letters only, so a grid of one cannot hold a letter of the other. |
| The bed | `deskcat/sprites.py`, `BED` | One 32x32 grid, rows 12 to 31, as wide as the grid: a back rim, a cushion, a front rim. Its own mirror. |
| A piece's window | `deskcat/windows/piece.py`, `PieceWindow(root)` | A `Toplevel` on the cat's root: hidden first, no border, on top, see-through in the key colour, 64 by 64 (`SIZE * SCALE` of the cat's window), with a `Label` for the picture. `__init__` only. |
| Their tests | `tests/test_sprites.py`, `tests/test_windows_piece.py` | The bed is laid under each sleep frame and must still show 40 pixels, above row 18 and in both end columns. The piece's test file loads the module on the window's fake tkinter with the dot's fake `Toplevel`; `loaded_piece(SCALE=3)` is a piece next to a larger cat. |

Decisions and why:

- The bed stays on the cat's 32x32 grid although a sleeping cat
  nearly fills its width: one size for every window is worth
  more than a wider bed. So the bed is seen above the cat (the
  back rim) and at both ends, and whole when the cat is away.
- The bed is the same from both sides: a piece has no way it
  faces, so nothing ever mirrors it.
- No furniture colour is one of the cat's, so the cat stands out
  against what it lies in.
- A piece's window holds a `Label`, as the cat's does, and not a
  `Canvas`, as the dot's: a piece is a picture.
- The piece's size is taken from the cat's window and not handed
  in, so the two cannot differ.

Lessons:

- Before art is asked for, lay it against what will cover it:
  the sleep frames showed that "wider than the cat" could not be
  had on this grid, and the item then said what could.
- Two agents can work side by side when one has only new files.

Known and left: nothing shows a piece (FU1b, FUP2 and the rest
of phase A); only a PC can show whether an empty key-colour
label is seen through and whether the bed reads as a bed.

## 91. The table of pieces (item FU1b, 2026-12-01)

| What | Where | How it works |
|---|---|---|
| The pieces there are | `deskcat/sprites.py`, `PIECES` | `{"bed": BED}`: a name to its one grid. A piece's picture is `to_rgba(PIECES[name], FURNITURE)`. Apart from `ANIMATIONS`, which is the cat's. Nothing reads it yet. |
| Its tests | `tests/test_sprites.py` | The table holds the bed alone; every piece in it (asked of the table, not listed) has a name in small letters and a 32x32 grid in the furniture's letters that stands on the bottom row; no piece has the name of an animation. |

Decisions and why:

- The table holds the grid alone, with no palette beside it:
  every piece is drawn in `FURNITURE`, and saying so once is
  enough.
- A piece stands in the table only once it is drawn, so what
  reads the table (the menu, the loop) grows piece by piece
  without a list of its own.

Lessons:

- A test that asks the table for its pieces holds the next piece
  too; a test that names the bed holds only the bed. Both kinds
  are wanted: one for the rule, one for the thing.

Known and left: nothing reads the table (FU3 to FU5); a piece in
the logic (FU2); the piece's picture and place (FUP2 to FUP4).

## 92. A piece in the logic (item FU2a, 2026-12-01)

| What | Where | How it works |
|---|---|---|
| A piece of furniture | `deskcat/furniture.py`, `Piece(name, x_range)` | Plain data. Made put away: `standing` is False and `x` is None. `place(x)` stands it on the ground at x, brought inside `(left, right)`; a standing piece is moved. `name`, `standing` and `x` can only be read. Nothing uses it yet. |
| Its tests | `tests/test_furniture.py` | A new piece, a placed one, both edges, a range one point wide, placing again, bad places (the piece is as it was, put away or standing), bad ranges, and that nothing can be set from outside. |

Decisions and why:

- The range is `(left, right)` and not the cat's whole bounds: a
  piece never leaves the ground, so a top would be a number that
  nothing reads.
- A piece that is put away has no place, rather than a place and
  a flag: `standing` is worked out from `x`, so the two cannot
  disagree.
- The rule for a finite number is the world's, written again in
  a few lines: the world's own is a private name, and a nan
  would pass through every clamp unnoticed.
- The name is kept as given for now; holding it to the table of
  pieces is its own item (FU2c).

Lessons:

- "Names four things" was three items: what can be read goes
  with what makes it (made and placed), and each further verb
  is its own.

Known and left: `put_away()` (FU2b); a name that is no piece
(FU2c); nothing makes a piece (FU3 and after).

## 93. A piece can be put away (item FU2b, 2026-12-01)

| What | Where | How it works |
|---|---|---|
| Putting a piece away | `deskcat/furniture.py`, `Piece.put_away()` | The piece has no place again (`x` is None), so it does not stand. One that is put away already is left as it is. Nothing is remembered: placed again, it stands where it is placed. |
| Its tests | `tests/test_furniture.py` | A standing piece put away; put away three times, looked at after each; nothing given back; placed after it; the range kept through it. |

Decisions and why:

- Putting away twice is no error, as hiding a hidden window is
  none: the menu's entry and the loop need not ask first.
- The old place is not kept. Where a piece comes out again is
  the loop's to say (beside the cat), not the piece's.

Lessons:

- A test that does a thing twice and looks once can pass a
  break that the second doing undoes. Look after each doing.
  The break that showed it was made by the agent on its own
  test, which is what the breaks are for.

Known and left: a name that is no piece (FU2c); nothing makes a
piece (FU3 and after); the piece's picture and place on Windows
(FUP2 to FUP4).

## 94. A piece's name and a piece's picture (items FU2c and FUP2a, 2026-12-01)

| What | Where | How it works |
|---|---|---|
| A name that is no piece is refused | `deskcat/furniture.py`, `Piece.__init__` | The name is looked at first: it must be a text and a key of `sprites.PIECES` exactly as written, or a `ValueError` names it. The table is asked when the piece is made. |
| The picture into the label | `deskcat/windows/piece.py`, `PieceWindow.show_frame(rgba)` | As the cat's window: `_colour_rows` of `window.py`, a `PhotoImage` of `SIZE` by `SIZE`, `put`, `zoom(SCALE)`, into the label, and kept in `_image`. The window stays hidden. |
| Their tests | `tests/test_furniture.py`, `tests/test_windows_piece.py` | Eight names refused, the error's words, the name before the range, a name added to the table for the test; the calls for the bed's frame, the kept picture, a larger scale, a second frame, nothing shown. |

Decisions and why:

- A list as a name is a `ValueError`, not the `TypeError` that
  asking the table would raise: one kind of error for one
  mistake.
- The piece borrows `_colour_rows` and does not write it again:
  what `put()` takes is known in one place.
- A wrong length and the same frame again are their own items
  (FUP2b, FUP2c): each is a rule with its own tests.

Lessons:

- The fake tkinter writes down no `put` and no `zoom`. An order
  of calls it does not log has to be read from what the calls
  leave behind (the enlarged picture's rows).
- Two breaks of a file within one second can run the old
  bytecode; the breaks are run with bytecode off.

Known and left: a frame of the wrong length (FUP2b); the same
frame again (FUP2c); nothing makes a piece (FU3 and after); the
piece's place on Windows (FUP3, FUP4).

## 95. The loop can be handed pieces; a frame of the wrong length (items FU3a and FUP2b, 2026-12-01)

| What | Where | How it works |
|---|---|---|
| Pieces for the loop | `deskcat/loop.py`, `Loop(window, path, rng, pointer=None, pieces=None)` | `pieces` is the screen's side of the furniture: anything with `show(name, rgba, x)` and `hide(name)`. One without both, to be called, is a `ValueError` where it is handed in. Kept as `_pieces`; nothing is asked of it yet. |
| Whether there is furniture | `Loop.can_furnish` | True for a loop that was handed pieces, also before the start and after the quit, as `can_chase` is. Read-only. |
| A frame of the wrong length | `deskcat/windows/piece.py`, `PieceWindow.show_frame` | First of all: not `SIZE * SIZE * 4` bytes is a `ValueError` with both numbers; Tk is asked nothing and the kept picture stays. |

Decisions and why:

- Pieces are refused in `__init__`, as a bad pointer is: the
  mistake shows where it is made, not at the first bed.
- `can_furnish` does not wait for the start: the menu is made
  round a loop that has not started.

Known and left: `standing(name)` (FU3b); the loop places nothing
(FU4); the same frame again (FUP2c); a test for a bad colour
(FUP2d).

## 96. Whether a piece stands; the same frame again (items FU3b and FUP2c, 2026-12-01)

| What | Where | How it works |
|---|---|---|
| The loop's furniture | `deskcat/loop.py`, `Loop.start` | A loop that was handed pieces makes one put-away `Piece` for each name in `PIECES`, over the world's `x_range`, in `_furniture`. A loop without pieces makes none. |
| Whether a piece stands | `Loop.standing(name)` | The name first: a text that is a key of `PIECES`, or a `ValueError`. Then False before the start, after the quit and without pieces; otherwise the piece's own `standing`. |
| The same frame again | `deskcat/windows/piece.py`, `PieceWindow.show_frame` | The frame shown is kept as bytes of its own in `_rgba`, set last. An equal frame returns after the length check and asks Tk nothing. |

Decisions and why:

- `standing` came with the pieces it reads: alone it would have
  answered False always, and no test could have told it from
  the real thing.
- The tests put a stand-in for `Piece` into `deskcat.loop`:
  nothing can place a piece through the loop until FU4.

Known and left: nothing places a piece (FU4); the menu's entry
(FU5); a test for a bad colour (FUP2d); a piece's place and
showing on Windows (FUP3, FUP4).

## 97. Beside the cat; a bad colour (items FU4a and FUP2d, 2026-12-01)

| What | Where | How it works |
|---|---|---|
| How far beside | `deskcat/furniture.py`, `BESIDE = 64.0` | One cat's width as the cat is drawn today. A distance of the logic, as `CHASE_REACH` is. |
| Placing beside the cat | `Piece.place_beside(x)` | `x + BESIDE`, or `x - BESIDE` when the right would be past the range's right edge (the edge is inside). Then `place`: clamped, a standing piece moved, a bad number refused with the piece as it was. |
| A bad colour | `tests/test_windows_piece.py` | Tests only: a half-clear pixel or one in the key colour is a `ValueError`, Tk is asked nothing, the kept picture stays, the bad frame is not remembered and the good one still is. |

Decisions and why:

- The cat's width is the window's (`SIZE * SCALE`), and the
  logic knows no window. A number of the logic's own keeps it
  so; at another scale the bed is a little nearer or further.
- The rule is the piece's and not the loop's: the piece has the
  range and the clamp, and it can be tested without a loop.

Lessons:

- A break made by moving a line can fail for the wrong reason
  (a name used before it is made fails every test). Read why a
  break fails, not only that it does.

Known and left: the loop places nothing yet (FU4b to FU4d); no
test holds `BESIDE` to the window's size; a piece's place and
showing on Windows (FUP3, FUP4).

## 98. The loop stands a piece; a piece's window at its place (items FU4b and FUP3, 2026-12-01)

| What | Where | How it works |
|---|---|---|
| Standing a piece | `deskcat/loop.py`, `Loop.furnish(name, on)` | The name first (`_piece(name)`, shared with `standing`). Not running, or no piece of that name: nothing. `on` true and the piece put away: `place_beside(cat.x)`. One that stands stays. `on` false does nothing yet. |
| What it leaves alone | the same | The cat, the window, the screen's pieces, the save file, the random numbers. |
| A piece's window at its place | `deskcat/windows/piece.py`, `PieceWindow.move_to(x)` | `_work_area()` of `window.py`, read on each call; the window's top-left corner at x and the work area's bottom less the side (`_side`). No work area is an `OSError` and nothing moves. |

Decisions and why:

- No height for a piece's window: a piece stands on the ground
  only, so the logic's x is all there is to say.
- The cat's doing does not matter to `furnish`: a bed put out
  beside a sleeping or held cat is a bed on the ground.

Known and left: `furnish(name, False)` (FU4c); the screen's
pieces told (FU4d); the menu (FU5); showing and hiding a piece's
window (FUP4).

## 99. The loop takes a piece away; a piece's window is shown (items FU4c and FUP4a, 2026-12-01)

| What | Where | How it works |
|---|---|---|
| Taking a piece away | `deskcat/loop.py`, `Loop.furnish(name, False)` | A standing piece is asked `put_away()`; one that is put away is not asked again. All else as for `on` true: the name first, nothing unless running with a piece of that name, nothing else touched. |
| Showing a piece's window | `deskcat/windows/piece.py`, `PieceWindow.show()` | `deiconify()` on the piece's own window, never the root. Nothing is remembered; the picture and the place stay as set. |

Decisions and why:

- A piece's window never asks the root: the root is the cat's
  window, which may be hidden behind a full-screen app and is
  to stay so.
- Put out again, a piece comes beside the cat where the cat is
  then: nothing of the old place is kept (FU2b).

Known and left: the screen's pieces told (FU4d); the menu (FU5);
hiding a piece's window (FUP4b); `Pieces(root)` (FUP5).
