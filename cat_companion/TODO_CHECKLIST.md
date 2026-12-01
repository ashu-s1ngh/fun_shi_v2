# TODO checklist: desktop cat companion

Spec: `CAT_COMPANION.md`. The owner's rules: `../PREFERENCES.md` (one level up; it holds for every project in the repo).
This project lives in `cat_companion/`; run every command from inside it. A round is two items per agent (set 2026-11-29; one before), done one after the other, in order. Each item is
self-contained: why, files, steps, tests, done-when.

Rules for every item:
- Logic lives in plain Python under `deskcat/` and never imports a window or
  system library. Only `deskcat/macos/` may import AppKit, and only
  `deskcat/windows/` may import tkinter or ctypes. A test enforces this.
- The cat runs on macOS and Windows: one logic, two thin window layers with
  the same methods. Nothing in the logic may assume one system.
- Tests are offline pytest tests. Anything that touches the screen, the mouse
  or the system is replaced by a fake; no test opens a real window.
- Run `TMPDIR="$PWD/.venv/tmp" .venv/bin/python -m pytest` after every change.
- Time and randomness are passed in (a clock value, a seeded `random.Random`),
  so tests never sleep and never depend on luck.

Windows only (set by the owner 2026-11-30): no work is done for macOS. The
macOS items still open (11d and 14d, and 11 and 14 that are ticked with them)
are parked, not deleted; the macOS code and its tests stay untouched. What is
open for v1 is the Windows part: W3k, and W3, W3i and W3j that hang on it.
No other directory is read, listed or searched: only this repo's own folder.

## Phase 1: v1

- [x] **1. Project setup** (done 2026-11-28)
  - Why: a place to build and a test run that works before any feature exists.
  - Files: `.gitignore`, `pytest.ini`, `requirements.txt`, `requirements-dev.txt`,
    `deskcat/__init__.py`, `tests/conftest.py`, `tests/test_package.py`.
  - Done: `.venv` with pytest 9.2.0 and pyobjc-framework-Cocoa 13.1 on Python
    3.15.2; 2 tests pass.

- [x] **1b. Independent review of the setup and plan, and its fixes** (done 2026-11-28)
  - Why: a reviewer with no background read everything; 13 findings, each
    re-run before it was accepted.
  - Files: `tests/conftest.py`, `tests/test_package.py`, `.gitignore`,
    `requirements.txt`, the spec, this file, the walkthrough.
  - Fixed in code: the temp folder is now really inside the repo during tests
    (the old line ran too late); the "no macOS frameworks" test now imports
    every logic module instead of only the package, and has a test proving it
    can fail; it no longer depends on the working directory being on the
    import path; `/data/` in `.gitignore` is anchored to the repo root; PyObjC
    is marked macOS-only in `requirements.txt`.
  - Fixed in the plan: items 5, 6, 8, 9, 10, 11, 13, 14 and the phase 2 list
    below; spec sections 1, 2, 5, 6, 8, 9, 10, 11, 13.
  - Done: 4 tests pass, with and without the `TMPDIR` prefix.
  - Still unverified (cannot be checked without a real window): that a
    non-activating panel keeps focus in the app in front. Checked by hand in item 11.

- [x] **1c. One-click launcher** (done 2026-11-28)
  - Why: start the cat by double-clicking a file instead of typing commands.
  - Files: `run_cat.command`, `deskcat/__main__.py`, `tests/test_launcher.py`.
  - Done: `run_cat.command` (the Mac kind of `.bat`) moves to its own folder,
    sets up `.venv` on the first run, then runs `python -m deskcat`. Until
    item 11 that prints "the cat has no window yet". On an error it says so
    and waits for a key, so the window does not vanish. 7 tests pass.
  - Not checked: the double-click itself in Finder (it opens a Terminal
    window), and the first-run setup, which needs internet.

- [x] **1d. Windows launcher and Windows in the plan** (done 2026-11-28)
  - Why: asked for a one-click start on Windows too, which also means the cat
    must get a Windows window, not only a Mac one.
  - Files: `run_cat.bat`, `.gitattributes`, `tests/test_launcher.py`,
    `tests/test_package.py`, this file, the spec, the walkthrough.
  - Done: `run_cat.bat` does what `run_cat.command` does (own folder, temp
    files in `.venv\tmp`, first-run setup with `py -3` or `python`, run, wait
    for a key). `.gitattributes` keeps the `.bat` on Windows line endings and
    the `.command` on Unix ones. The boundary test now also bans tkinter and
    ctypes in the logic and skips `deskcat/windows/`. Items W1 to W3 added
    below; items 2, 7, 11 and 14 amended. 11 tests pass.
  - Not checked: the `.bat` has never been run. There is no Windows machine
    here, so it is only checked as text (line endings, every jump has a
    label, it waits before closing). First real run is by the owner.

- [x] **2. Sprite format and the idle animation** (done 2026-11-28)
  - Why: every later item needs something to show.
  - Files: `deskcat/sprites.py`, `tests/test_sprites.py`.
  - Steps: define a frame as 32 rows of 32 characters, one character per pixel,
    with a palette that maps characters to RGBA (`.` is transparent). Every
    colour is fully opaque or fully clear (alpha 255 or 0), because the
    Windows layer can only make one key colour see-through. Add
    `ORANGE_TABBY` palette, the 4 idle frames (blink, tail flick), a
    `mirror(frame)` helper and `to_rgba(frame, palette)` returning flat bytes.
  - Tests: every frame is 32x32; every character is in the palette; mirroring
    twice gives the original; `to_rgba` length is 32*32*4 and `.` is alpha 0;
    no palette colour has an alpha other than 0 or 255.
  - Done when: tests pass and the frames read as a cat when printed.
  - Done: `deskcat/sprites.py` has `SIZE`, `CLEAR`, `ORANGE_TABBY` (7
    colours), `mirror`, `to_rgba` and `IDLE` (tail right, eyes shut, tail
    left around the standing pose). A frame is a tuple of 32 strings. The
    frames were drawn to a picture and looked at: they read as a cat. 31
    tests pass.
  - Also fixed: `run_cat.command` is stored in the last commit without its
    "can be run" mark, which failed a launcher test; it is set again in the
    working folder (see 5b: it lasts only once committed).

- **3. Remaining v1 sprites** (split on 2026-11-28 into 3a, 3b and 3c: 18
  frames in five poses were too much for one turn)
  - Rules for all three: all art faces right. Where a frame differs from the
    standing pose `_STAND` in a few rows only, build it with `_with_rows`.
    Every animation goes into the `ANIMATIONS` table in `deskcat/sprites.py`
    (name, frames, frames per second, loops or not); the format checks in
    `tests/test_sprites.py` then cover its frames with no further change,
    and `V1_FRAME_COUNTS` there holds the frame counts from spec section 3.
    Look at each new pose as a picture before calling it done.

- [x] **3a. Walk frames and the animation table** (done 2026-11-28)
  - Why: walking is the first movement, and the table is what item 4 reads.
  - Files: `deskcat/sprites.py`, `tests/test_sprites.py`.
  - Done: `WALK` (6 frames; only the lower legs, rows 28 to 31, differ from
    standing; the outer and inner leg pairs take turns on the ground),
    `Animation(frames, fps, loops)` and `ANIMATIONS` with `idle` (2 fps,
    loops) and `walk` (8 fps, loops). Looked at as a picture: it reads as
    walking. 57 tests pass.

- [x] **3b. Sit and sleep frames** (done 2026-11-28)
  - Why: sitting is the click reaction and part of idle; sleep is the nap.
  - Files: `deskcat/sprites.py`, `tests/test_sprites.py`.
  - Steps: draw sit (2 frames: sitting upright, then the same with a small
    change such as a tail flick or blink) and sleep (4 frames: curled or
    lying, breathing by moving the back one pixel, with a "zzz" that grows).
    Both are new poses, so each needs its own base frame; feet or belly on
    the bottom row. Add `sit` and `sleep` to `ANIMATIONS`, both looping.
  - Tests: both stand on the bottom row and loop; the checks that run over
    the whole table pass.
  - Done when: tests pass and both poses read as a cat when looked at.
  - Done: `SIT` (2 frames: sitting upright, tail on the ground; the tail tip
    lifts in the second) and `SLEEP` (4 frames: lying with eyes shut, the
    back rises on frames 2 and 4, a "zzz" grows from nothing to three
    letters), both in `ANIMATIONS` at 1 frame a second, looping. Looked at
    as pictures on a light and a dark background. 83 tests pass.
  - Carried forward: the "zzz" reads backwards when mirrored, so item 8
    shows sleep facing right only (written into item 8).

- [x] **3c. Dragged, fall and land frames** (done 2026-11-28)
  - Why: needed for picking the cat up and dropping it.
  - Files: `deskcat/sprites.py`, `tests/test_sprites.py`.
  - Steps: draw dragged (2 frames: dangling by the scruff, legs swinging)
    and fall and land (4 frames). Add `dragged` (loops) and `fall` to
    `ANIMATIONS`. A fall lasts as long as the drop is high, so decide here
    how the 4 frames split between "in the air" and "landing" and write the
    answer into items 4 and 8, which have to play it.
  - Tests: the table holds exactly the six v1 names (change the count test
    from "each name is a v1 name" to "the names are exactly the six"); the
    checks that run over the whole table pass.
  - Done when: tests pass and both poses read as a cat when looked at.
  - Done: `DRAGGED` (2 frames: hanging by the scruff seen from the front,
    legs and tail swing left then right), `FALL` (2 frames: standing body,
    wide eyes, legs thrown out, feet off the bottom row) and `LAND` (2
    frames: squashed flat with eyes shut, then almost standing). Looked at
    as pictures on a light and a dark background. 110 tests pass.
  - Decided: the spec's "fall and land, 4 frames" is two table entries, so
    the table has seven names, not six: `fall` loops for as long as the cat
    is in the air, `land` plays once on touching the ground. Written into
    items 4 and 8 and the spec table.
  - All v1 art is now drawn: 22 frames.

- [x] **4. Animation player** (done 2026-11-28)
  - Why: turns elapsed time into "which frame is showing".
  - Files: `deskcat/animation.py`, `tests/test_animation.py`.
  - Steps: `Player.play(name)`, `Player.advance(seconds)`, `Player.frame`,
    `Player.finished` (one-shots stop on the last frame), `facing` left or right.
    Read frames, speed and looping from `ANIMATIONS` in `deskcat/sprites.py`.
    `land` is the only one-shot in v1; every other animation loops.
    `Player.frame` gives the frame already mirrored when facing left.
  - Tests: looping wraps; a one-shot stops and reports finished; a large time
    step skips frames correctly; playing the current animation does not restart it.
  - Done when: tests pass.
  - Done: `deskcat/animation.py` with `Player(name="idle")`, `play`,
    `advance`, `frame`, `finished`, `name`, `facing` (`LEFT` or `RIGHT`).
    Time going backwards is ignored; an unknown name or side is refused and
    changes nothing. 124 tests pass.
  - For item 8: `play` with the name already playing does nothing, also for
    a finished `land`. The cat always goes fall, land, idle, so this never
    blocks a second landing.

- [x] **5. Energy need** (done 2026-11-28)
  - Why: drives the sleep and wake cycle (spec section 6, v1 part).
  - Files: `deskcat/needs.py`, `tests/test_needs.py`.
  - Steps: `Energy` value 0 to 100; falls while awake, rises while asleep, both
    at fixed rates per minute; clamped; `catch_up(seconds_away)` treats time
    with the app closed as rest, so energy rises at the asleep rate. (The "stop
    at a mild low" rule in spec section 6 is for fullness and happiness, phase 2.)
  - Tests: falls awake, rises asleep, never leaves 0 to 100; a short absence
    raises energy by the exact expected amount; a long absence gives 100;
    a negative absence (clock moved back) changes nothing.
  - Done when: tests pass.
  - Done: `deskcat/needs.py` with `Energy(value=100)`, `tick(seconds,
    asleep)`, `catch_up(seconds_away)` and a checked `value`. Falls 2 a
    minute awake, rises 10 a minute asleep (guesses until the cat is on
    screen). Anything that is not a real number is refused as a value.

- [x] **5b. Blind review of everything built so far, and its fixes** (done 2026-11-28)
  - Why: asked for an agent that knows nothing about the project to look
    for errors and bugs. It was given the folder, the test command and the
    hard rules only. 12 findings; each was re-run before it was accepted.
  - Files: `deskcat/animation.py`, `deskcat/needs.py`, `deskcat/sprites.py`,
    `pytest.ini`, `tests/test_animation.py`, `tests/test_needs.py`,
    `tests/test_sprites.py`, `tests/test_package.py`, the walkthrough.
  - Fixed in code: the player no longer breaks on a huge or endless time
    step, no longer drifts a tick late after about 22 minutes of one
    animation, and refuses a missing name or an animation with no frames or
    no speed; energy checks a value set later the same way as a first one
    and takes a huge time step; a row number that is not in the frame is
    refused when drawing; walk, fall and land now run at 10 frames a second
    and dragged at 5, so no frame is held twice as long as the next.
  - Fixed in tests: idle and dragged art now have content checks; the
    "no window libraries" check also reads the source, so an import hidden
    inside a function is caught; pytest keeps captured output in memory
    (`--capture=sys` in `pytest.ini`), because its default opened two temp
    files outside the repo before our own setup could run.
  - Fixed in the walkthrough: macOS and Windows, not macOS only; the cause
    of the lost "can be run" mark; the speeds. Table in its section 10.
  - Not fixed here: the three launcher findings, which are item 5c.
  - Open for the owner: `run_cat.command` is stored in the last commit
    without its "can be run" mark. It is set in the working folder, but
    that only lasts once it is committed, which is the owner's call.
  - Done: 156 tests pass.

- [x] **5c. Launcher fixes from the review** (done 2026-11-28, by agent `platform`)
  - Why: three findings from 5b that are about the launchers, kept apart
    because the `.bat` cannot be run here and each change needs care.
  - Files: `run_cat.command`, `run_cat.bat`, `tests/test_launcher.py`.
  - Done: (1) both launchers run the setup whenever `.venv/setup_done` is
    missing and write that file only after the install worked, so a failed
    install is tried again on the next start. (2) Both check for Python 3.11
    or newer before making `.venv` and say which version they found.
    (3) Every check in `run_cat.bat` now compares `%errorlevel%` with 0, so
    a hard crash with a negative exit code is reported as a failure; the
    file still has no `( )` blocks, where that value would be read too
    early. (4) The bash syntax check is its own test and skips where there
    is no Unix bash; the checks that need no bash run everywhere.
  - Tests: a text check for each fix in both launchers, plus two that run a
    copy of `run_cat.command` in a temp folder with a fake `python3`: a
    failed install is tried again and the marker appears only after it
    works; a Python that is too old is refused before `.venv` is made.
  - Not checked: `run_cat.bat` on a real Windows PC and either launcher with
    the real installer. Both stay with the owner.
  - Done: 224 tests pass (with item 6).

- [x] **5d. One stale message in the launchers** (done 2026-11-28, by agent `platform`)
  - Why: "Could not create .venv. Install Python 3.11 or newer from
    python.org first." in `run_cat.bat` misled, because the version was
    already checked on the lines before. Found by `platform` during 5c. The
    same failure in `run_cat.command` said only "Could not create .venv.".
  - Files: `run_cat.bat`, `run_cat.command`, `tests/test_launcher.py`.
  - Done: both now say "Could not create .venv in this folder. Check that
    the folder is not read-only, then start this again."
  - Tests: a text check per launcher (the new sentence, no version, no
    python.org; the `.bat` line has no character that means something to
    `cmd`), and one that runs the bash launcher with a fake `python3` whose
    `-m venv` fails: it stops, shows the sentence and installs nothing.
  - Not checked: the `.bat` on real Windows; a real read-only folder.
  - Done: 277 tests pass (with item 7).

- [x] **6. Brain: idle, wander, sleep** (done 2026-11-28, by agent `logic`)
  - Why: decides what the cat does next.
  - Files: `deskcat/brain.py`, `tests/test_brain.py`.
  - Done: `Brain(rng)` with `state`, `target_x`, `remaining`;
    `tick(seconds, energy, hour, bounds)`; `weights(energy, hour)`;
    `arrived()`, `wake()`, `nap()`. Idle lasts 3 to 10 s, sleep 60 to 300 s,
    wander at most 30 s or until `arrived()`. Energy below 20 leaves sleep
    as the only choice; energy above 80 between 07:00 and 21:00 gives sleep
    a weight of exactly zero, and a zero weight is left out of the draw;
    otherwise sleep weighs `(100 - energy) / 20`, doubled at night, against
    2 each for idle and wander. `hour` is a plain number from 0 to below 24,
    so the brain needs no clock. At most one change per tick.
  - For item 8: call `arrived()` when the walk reaches `target_x`; a state
    that ends can be picked again; `nap()` on a sleeping cat starts the
    sleep over; energy above 100 counts as 100.
  - Done: 224 tests pass (with item 5c). Decisions in walkthrough section 12.

- [x] **7. World: ground, walking, falling** (done 2026-11-28, by agent `logic`)
  - Why: keeps the cat on screen and standing above the Dock or taskbar.
  - Files: `deskcat/world.py`, `tests/test_world.py`.
  - Done: one coordinate rule for the logic: x grows to the right, y is the
    height above the ground (the ground is y = 0), in screen points; the
    position is the bottom-left corner of the cat's box. Each window layer
    converts to its own screen coordinates. `World(bounds, x=None, y=0.0)`
    with `bounds = (left, right, top)`, the values the position itself may
    take (the caller takes the cat's own size off the usable screen area
    first); `x`, `y`, `facing`, `on_ground`, `bounds`, `x_range`;
    `walk_toward(target_x, seconds)` at 60 points a second, never past the
    target, true once the cat is there; `fall(seconds)` under gravity, true
    on the one call that reaches the ground; `move_to(x, y)`;
    `set_bounds(bounds)` re-clamps when the screen changes.
  - For item 8: pass `world.x_range` to `Brain.tick`; a cat in the air does
    not walk; only `fall` reports a landing (`move_to(x, 0)` and a
    `set_bounds` that flattens the top do not); `walk_toward` with no time
    passed returns false even at the target. For items 10, 11 and W1: the
    loop works out the bounds from the usable screen area minus the cat's
    drawn size, and each window layer adds the Dock or taskbar height.
  - Done: 277 tests pass (with item 5d). Decisions in walkthrough section 14.

- [x] **8. Cat: tie brain, world, energy and animation together** (done 2026-11-28, by agent `logic`)
  - Why: one `Cat.tick(seconds, now)` that the app can call.
  - Files: `deskcat/cat.py`, `tests/test_cat.py`.
  - Done: `Cat(world, rng, energy=100.0)` makes its own brain, energy and
    player. `tick(seconds, now)` takes `now` as a local `datetime`. In order
    of priority the cat is held (`dragged`), in the air (`fall`), landing
    (`land`, once, every frame in full) or free (brain decides: `walk`,
    `sleep`, or `idle`/`sit`). The brain waits while the cat is held, in
    the air or landing. `sleep` is always shown facing right. `pick_up()`,
    `drag_to(x, y)` (new: the cat follows the pointer while held),
    `drop(x, y)`, `nap()`, `poke()`, `catch_up(seconds_away)`,
    `set_bounds(bounds)`; read-only `frame`, `animation`, `x`, `y`,
    `energy`, `asleep`, `held`, `sitting`. After a walk the cat sits down
    one time in three, since the spec says idle is "stand or sit".
  - Tests: a simulated hour stays on screen and on the ground; pick up,
    drag, drop, fall, land, idle; poke and nap, also ignored while busy;
    facing; energy; the same seed gives the same hour twice.
  - Done: 320 tests pass (with item 10). Decisions in walkthrough section 15.

- [x] **9. Save and restore** (done 2026-11-28, by agent `logic`)
  - Why: the same cat comes back after a restart (spec section 10).
  - Files: `deskcat/store.py`, `tests/test_store.py`.
  - Done: one JSON file (version, name, energy, x, y, first-run date,
    saved-at time). `State` holds the fields; `load(path, now)` never
    fails on what is in the file: a missing or broken file gives the
    defaults, and each field is read on its own, so one bad value falls
    back to its default while the good ones are kept (`NaN`, `Infinity`,
    a blank or over-long name, true/false where a number belongs).
    `save(path, state, now)` writes to `state.json.tmp` beside the file,
    then moves it over the real one in one step; a failure leaves the old
    file as it was, removes the temp file and is raised to the caller.
    `seconds_away(state, now)` is the time since the save, never negative.
    `DEFAULT_PATH` is `data/state.json` in the project folder
    (git-ignored); every function takes the path, and no test touches it.
  - For item 11: keep the loaded `State` for the name and first-run date,
    and copy `cat.energy`, `cat.x` and `cat.y` into it before each save;
    `save` raises `OSError` or `ValueError`, and the loop decides what a
    failed save means for a running cat.
  - Done: 411 tests pass (with item W1). Decisions in walkthrough section 18.

- [x] **10. macOS window** (done 2026-11-28, by agent `platform`)
  - Why: the first thing visible on screen.
  - Files: `deskcat/macos/__init__.py`, `deskcat/macos/window.py`, `tests/test_macos_window.py`.
  - Done: `CatWindow(size=SIZE, scale=SCALE)`: a borderless, clear,
    non-opaque, floating-level `NSPanel` with the non-activating style, on
    all Spaces, no shadow, not hidden when the app is not the active one;
    a view that wipes, then draws one RGBA frame scaled 2x without
    smoothing. `show()`, `show_frame(rgba)` (a repeat of the frame already
    shown costs nothing), `move_to(x, y)` in the logic's coordinates (the
    ground is the bottom of the visible screen, above the Dock), and
    `bounds()`, which gives `(left, right, top)` for `World`.
  - Tests: with a fake `AppKit` in `sys.modules`: style, level and flags;
    not on screen until `show()`; `move_to` and `bounds()` with a Dock at
    the bottom and at the left; `show_frame`; the view's drawing. One more
    test reads `window.py` and asks the real `AppKit`, in a child process
    that opens nothing, whether every name and method it uses exists.
  - Not checked: anything on a real screen. No window has been opened;
    `window.py` has only been imported under the real PyObjC. First look
    is in item 11.
  - Done: 320 tests pass (with item 8). Decisions in walkthrough section 16.

- [x] **10b. A Mac with no screen must not crash the cat** (done 2026-11-28, by agent `platform`; found while checking item 12)
  - Why: `_visible_frame()` in `deskcat/macos/window.py` takes
    `NSScreen.screens()[0]`. With no screen attached that list is empty,
    and asking for its first entry ends the whole Python process at once
    ("Fatal error: Array index out of range"), not with a Python error
    that could be caught. Seen for real in a session without a screen.
    A laptop with its lid shut or a display being unplugged may give the
    same empty list for a moment (unchecked).
  - Files: `deskcat/macos/window.py`, `tests/test_macos_window.py`.
  - Steps: look at the length of `screens()` before taking the first one;
    with none, raise `OSError` from `bounds()` and `move_to()` (the loop
    already keeps the cat running when `screen_changed()` gets an
    `OSError`, and W1's window raises the same), and make `_pointer()`
    safe for a mouse event that arrives then. Decide what `Loop.tick`
    should do when `move_to` raises, and write it under 11b and W2.
  - Tests: with the fake `AppKit` giving no screens: `bounds()` and
    `move_to()` raise `OSError`; a mouse event does nothing; with a
    screen back, everything works again.
  - Done: `_visible_frame()` counts the screens with `len()` before taking
    the first one and raises `OSError` when there is none. `bounds()` and
    `move_to()` let it out, and `move_to` sends nothing to the panel then.
    A mouse event with no screen makes no call on the hand and raises
    nothing. What `Loop.tick` does when `move_to` raises: nothing new in
    the loop; the timer of each system catches `OSError` around
    `loop.tick` and `loop.refresh` (written under 11b and W2).
  - Tests: 4 new. The fake's empty screen list allows only `len()`; any
    other use fails the test outright, because the real one would end the
    process. One test asks the real AppKit in a child process (no window,
    no app): with no screen it must get `OSError`, with one a frame.
  - Not checked: the branch with a real screen has run only on the fake;
    whether a shut lid or an unplugged display really gives an empty list.
  - Side effect, said plainly: the crash was produced on purpose twice (once
    by me when finding it, once by the agent to prove the test). macOS may
    have written a crash report for each under the user's
    `Library/Logs/DiagnosticReports`, outside the repo. Not looked at.
  - Done: 462 tests pass. Decisions in walkthrough section 22.

- [x] **10c. "Hide Others" must not hide the cat** (done 2026-11-29, by agent `platform`; found by item 11e on 2026-11-29, not seen on a screen)
  - Why: the real panel says it can be hidden (`canHide()` is True, run
    2026-11-29). As far as is known, "Hide Others" (Cmd-Option-H) in any
    app then hides the cat too, and with no Dock icon there is no plain
    way to get it back.
  - Files: `deskcat/macos/window.py`, `tests/test_macos_window.py`.
  - Steps: `setCanHide_(False)` on the panel, next to its other settings.
  - Tests: the fake panel records the setting; the test that holds every
    AppKit name against the real AppKit covers the new name; with the
    line switched off a test fails.
  - Done when: tests pass, and the real panel made with no screen answers
    False to `canHide()`. Whether the cat really stays is a line for 11d.
  - Done: `panel.setCanHide_(False)` in `CatWindow.__init__`, after
    `setHidesOnDeactivate_(False)`. No test added; three hold it: the
    panel's settings table, the list of every call made on the panel,
    and the real-AppKit name test (the name is now also in its "must be
    among them" set). With the line taken out all three fail (run by the
    agent and again by the main agent); set to True or misspelt, the
    agent saw them fail too. The real panel made with no screen now
    answers False to `canHide()` (run by both).
  - Not checked: whether "Hide Others" really leaves the cat alone; it
    is step 9 of 11d's first-look list.
  - Done: 628 tests pass (with item W2d).

- [ ] **11. App loop** (split 2026-11-28 into 11a to 11d: too much for one turn)
  - Why: makes the cat move. The parts below are done one at a time; the
    notes here hold for all of them.
  - Notes from items 8, 9 and 10: the world bounds come from
    `CatWindow.bounds()`, not from the loop; ask again when the screen
    changes and pass them to `Cat.set_bounds`. Make the app before the
    `CatWindow`. `Cat.tick` wants `now` as a local `datetime`. `Cat.asleep`
    can turn false between ticks (a poke or a pick-up), so look at the
    timer rate again after a mouse event. The loop turns `Cat.frame` into
    bytes with `to_rgba`. Keep the loaded `State` for the name and
    first-run date and copy `cat.energy`, `cat.x`, `cat.y` into it before
    each save; `save` can raise.

- [x] **11a. The loop, in plain Python** (done 2026-11-28, by agent `logic`)
  - Why: everything that is not tied to one system is written once, so the
    Windows item W2 reuses it.
  - Files: `deskcat/loop.py`, `tests/test_loop.py`.
  - Steps: a `Loop` given "a window" (anything with `show`, `show_frame`,
    `move_to`, `bounds`), a save path, a seeded generator and a clock value.
    Start: load the saved state, make the world from the window's bounds
    and the cat from the state, call `catch_up` with the time away, show
    the window. One tick: `Cat.tick`, turn the frame into bytes, push frame
    and position to the window. It says which rate the timer should run at
    (10 a second; 1 a second while asleep; the animation speeds in
    `deskcat/sprites.py` are chosen to divide 10 and a test holds them to
    it, change both together). Save on quit and every minute; a failed save
    must not stop a running cat. A screen change re-reads the bounds.
  - Tests: with a fake window and `tmp_path`: start restores the saved cat
    and applies the time away; one tick moves the window and updates the
    frame; the sleep rate is used while asleep; quit saves; a failed save
    does not stop the loop.
  - Done: `Loop(window, path, rng)` with `start(now)`, `tick(now)`,
    `refresh()` (push frame and position, no time passes),
    `screen_changed()`, `quit(now)` (never raises), and the facts `rate`
    (10, or 1 asleep, worked out on every read), `cat` (None before
    `start`), `save_error` and `screen_error` (the last failure, or None).
    Constants `AWAKE_RATE`, `ASLEEP_RATE`, `SAVE_SECONDS`, `LONGEST_TICK`.
    Time comes only from the `now` values. A gap of more than 2 seconds
    between ticks counts as rest and is followed by one ordinary tick. A
    clock that goes back moves nothing. A failed save is kept in
    `save_error` and tried again a minute later. Calls in the wrong order
    do nothing, and a quit before a start never writes the file.
  - Tests: 30 in `tests/test_loop.py`, with a fake window and `tmp_path`.
  - Not checked: nothing has run with a real timer or a real window.
  - Done: 458 tests pass (with item 12). Decisions in walkthrough section 20.

- [x] **11b. macOS app and the real start** (done 2026-11-28, by agent `platform`; never run with a screen)
  - Why: the timer and the app object that drive the loop on macOS.
  - Files: `deskcat/macos/app.py`, `deskcat/__main__.py`,
    `tests/test_macos_app.py`, `tests/test_launcher.py`.
  - Steps: accessory app (no Dock icon), made before the `CatWindow`; a
    timer that calls the loop's tick and follows the rate the loop asks
    for; save on quit. `deskcat/__main__.py` picks the layer from
    `sys.platform` and says so plainly on a system with no layer yet; until
    W2 that is the message Windows gets. This replaces the placeholder in
    `deskcat/__main__.py` (it only prints a message, and
    `tests/test_launcher.py` checks that message).
  - Notes from items 11a and 12: the order is app, `CatWindow`,
    `Loop(window, store.DEFAULT_PATH, rng)`, `loop.start(now)`, then
    `window.set_hand(...)`. Do not hand over the `Hand(loop.cat)` itself
    but a thin wrapper with the same `press`, `move`, `release` that calls
    the `Hand`, then `loop.refresh()` (so a dragged cat follows the
    pointer between ticks), then looks at `loop.rate` again (a click can
    wake the cat). The timer reads `loop.rate` after every tick. A screen
    change calls `loop.screen_changed()`; quitting calls `loop.quit(now)`,
    which never raises. `loop.start` raises if the screen cannot be read.
    If the timer ever fires more than 2 seconds apart the cat moves in
    slow motion: the loop counts such a gap as rest.
  - Tests: with a fake `AppKit`: the app is an accessory app; one timer
    tick reaches the loop; the timer changes rate when the loop asks; quit
    saves; `__main__` picks the macOS layer on macOS and prints the plain
    message elsewhere.
  - Done: `deskcat/macos/app.py` with one way in, `run(path=None,
    clock=datetime.now)`, which returns the exit code. It makes the
    accessory app, the window, the loop, starts it, hands the window a
    driver in place of the bare hand, and runs the app. The driver is
    plain Python: `tick` (timer), `press`/`move`/`release` (hand, then
    `loop.refresh()`, then the rate again), `screen_changed`, `quit`.
    The timer is a block timer in the common run loop modes, re-made only
    when the rate the loop asks for changes. `OSError` (no screen) around
    tick, refresh and screen change is swallowed and the next tick goes
    on. Any other error in a callback prints its traceback, saves, and
    ends the process with code 1; nothing goes back into AppKit. The save
    on quit hangs on the will-terminate notification. Ctrl-C, a plain
    `kill` and a closed Terminal window ask the app to terminate, so they
    save too. No screen at the start: one plain sentence on stderr, code 1.
    `deskcat/__main__.py` starts this layer on macOS and prints
    `NO_WINDOW_HERE` (code 0) on any other system.
  - Tests: 21 in `tests/test_macos_app.py` (fake AppKit, save file in
    `tmp_path`, the real save file checked untouched), one changed in
    `tests/test_launcher.py`. A name check asks the real AppKit for every
    name `app.py` uses.
  - Checked for real, with no screen attached: `python -m deskcat` makes
    the real app and the real panel, prints "The cat could not start: no
    screen is attached, so there is nowhere to put the cat." and ends
    with code 1. No save file was written and nothing stayed running.
  - Not checked (all in 11d): everything with a screen. The timer and the
    notifications really calling back; no Dock icon and no focus taken;
    ticks during a drag; whether macOS slows the timer of an app nobody
    looks at; Ctrl-C, `kill` and closing the Terminal really saving; the
    screen-change notice arriving.
  - Done: 483 tests pass (with item 10b). Decisions in walkthrough section 23.

- [x] **11c. Launcher without a Terminal window** (done 2026-11-28, by agent `platform`; never run with a screen)
  - Why: a double-click should show the cat and nothing else.
  - Files: `run_cat.command`, `tests/test_launcher.py`.
  - Steps: make `run_cat.command` start the cat without a Terminal window
    staying open and without the closing "press any key" (detach, or a
    small `.app` wrapper); errors during setup must still be readable.
  - Notes from item 11b: `python -m deskcat` ends with code 0 after a
    normal end or Ctrl-C, and with 1 for no screen or a crash, the reason
    on stderr; a detached cat has no Terminal to show that in, so decide
    where it goes (a log file inside the project folder). Closing the
    Terminal window sends the cat a signal that makes it save and end; a
    cat that should outlive the window must be detached from it. A
    detached cat is stopped with a plain `kill`, which saves. Starting it
    twice gives two cats on one save file: decide whether to stop that.
  - Tests: text checks, and the fake-`python3` run still passes.
  - Done: after setup (unchanged), `run_cat.command` starts the cat on
    its own: the venv's Python starts `python -m deskcat` in a session of
    its own, so closing the window sends it nothing; what the cat prints
    goes to `data/cat.log` and its process number to `data/cat.pid`. The
    launcher waits up to 2 seconds. Cat still running: two plain lines
    (the cat is on the desktop and the window can be closed; double-click
    again and press S to put it away), no key press, exit code 0. Cat
    ended at once: the last 15 lines of the log, a plain sentence, and
    the key press. One cat only: if `data/cat.pid` names a live process
    that really is a cat (its command line is read), no second one is
    started; the launcher offers "Press S to put the cat away", which is
    a plain `kill` (the cat saves) and waits up to 5 seconds for it.
  - Decided: the launcher does not close its Terminal window itself.
    That cannot be made certain to hit only this window, and closing it
    while the script runs brings up Terminal's "end running processes?"
    question. With exit code 0, Terminal's own setting "close the window
    if the shell exited cleanly" closes it. No `.app` bundle: a sync
    commit has dropped this launcher's "can be run" mark before, and a
    bundle's inner script would break the same way without a word.
  - Tests: 9 new in `tests/test_launcher.py`, with a fake `python3` in
    `tmp_path`; every run has a time limit and every fake cat is ended
    by the test.
  - Checked for real, with no screen attached: the whole launcher was
    run once (stdin from nothing, a time limit). It did the setup (all
    already installed), wrote `.venv/setup_done`, started the cat, saw
    it end at once, showed "The cat could not start: no screen is
    attached..." from the log and ended with code 1. `data/` was deleted
    afterwards and no process stayed.
  - Not checked (all in 11d): a detached cat appearing on the desktop;
    the cat outliving the closed window; S putting it away with a save;
    what is left of the Terminal window.
  - Known and left: two double-clicks at the same instant can still give
    two cats; a crash after the first 2 seconds shows only in
    `data/cat.log`, which grows without limit; the messages say "the
    cat", not its name, because the name can change.
  - Done: 555 tests pass (with item 13a). Decisions in walkthrough section 24.
  - Correction 2026-11-29 (from item 11e): the sentence above about
    Terminal's own setting holds only if the owner has changed it. As far
    as is known, Terminal leaves the window open with "[Process
    completed]" unless Settings > Profiles > Shell > "When the shell
    exits" says otherwise. Not seen on a screen.

- [ ] **11d. First look on a real screen** (the owner, by hand; parked 2026-11-30: a macOS item, and the owner set Windows only)
  - Why: nothing so far has opened a real window; every claim about how
    macOS behaves is unchecked until this.
  - Steps: run `python -m deskcat` (or double-click `run_cat.command`) and
    look for: the cat wandering and napping; clicks passing through the
    transparent parts; clicking the cat not taking typing away from the app
    in front; the cat staying on every Space; a restart bringing the cat
    back where it was.
  - From item 12, also by hand: a click on the cat sits it down or stands
    it up, and wakes it when asleep; the very first click already works;
    a press and a small movement picks the cat up, it follows the pointer
    smoothly and by the spot it was taken by; letting go in the air makes
    it fall and land; the clear corners of its square cannot be grabbed;
    all of this also on a Retina screen and with the Dock at the side.
  - From item 11a: the cat moves at normal speed, not in slow motion.
  - From item 11b: no Dock icon appears; the cat keeps moving while the
    mouse button is held on it; it still moves at normal speed after a
    few minutes of being left alone; Ctrl-C in the Terminal ends it
    within a second and the next start brings it back where it was; the
    same after closing the Terminal window; moving the Dock to the side
    or changing the screen size brings the cat back on screen.
  - From item 11c, with a double-click on `run_cat.command`: the cat
    appears and the window says it can be closed; the cat stays when the
    window is closed; a second double-click says the cat is already
    there, and S puts it away; the next start brings it back where it
    was. Note what is left of the Terminal window ("[Process completed]"
    or nothing).
  - From item 13b: a right click on the cat opens the menu, a right click
    on a clear corner does not; a cat face in the menu bar opens the same
    menu; Feed and Play are grey; Sleep puts the cat to sleep; "Name..."
    opens a small window whose field takes typing at once, a new name is
    kept after a restart, an empty name beeps, and afterwards typing goes
    back to the app that was in front; the cat keeps moving while the
    menu or the name window is open; Quit ends the cat and the next start
    brings it back where it was.
  - Done when: the owner has seen it, and anything that looked wrong is
    written here as a new item.
  - From item 11e (2026-11-29), three lines above put right:
    - "napping": by day a fresh cat does not nap by itself for about the
      first 10 minutes (run: 10.3 to 10.5 minutes at noon, 1 to 5 minutes
      at 23:00). Choose Sleep in the menu to see the nap.
    - "every Space": on every desktop Space, but not over an app in full
      screen. That is what the spec asks for.
    - What is left of the Terminal window: expect it to stay, with
      "[Process completed]".
  - From item 11e, what to look at first, in this order:
    1. Put the cat over a web page or a folder and click just beside its
       ears, inside its little square. The click should reach what is
       behind. (The least certain line: nothing in the code asks for it;
       it rests on macOS doing it by itself for a see-through window.)
    2. Type in a text app, then click the cat and drag it. The typing
       should carry on in the text app.
    3. Right-click the cat, and click the cat face in the menu bar: the
       same menu, Feed and Play grey. Choose Sleep, then click the cat to
       wake it.
    4. Choose Name...: can you type at once, without clicking the field?
       After OK, does typing go back to the app you were in? Pasting is
       expected not to work until item 13f is done (the menu is built
       since 13d, the app does not hold it yet).
    5. Leave it alone for five minutes: is it still walking at the same
       speed?
    6. Quit from the menu and start again: is it where it was? The same
       with Ctrl-C, and with closing the Terminal window (Terminal asks
       first).
    7. Double-click `run_cat.command`. Close the Terminal window (the cat
       should stay), double-click again and press S.
    8. Move the Dock to the left: the cat should not walk behind it.
    9. In another app press Cmd-Option-H (Hide Others): does the cat
       disappear? (Since item 10c the panel is told it cannot be hidden,
       so it should stay.)
    10. Make an app full screen: the cat is expected not to be there.
        Watch the Dock at the start for an icon that flashes.
  - From item 11e, the smallest fix if one of the lines that need a
    screen fails: clicks do not pass through: switch the panel's
    `setIgnoresMouseEvents_` by whether the pointer is over a cat pixel.
    Slow after minutes: hold an activity from `NSProcessInfo` in `run()`.
    Dock moved and the cat is behind it: call `driver.screen_changed`
    once a second from the timer, as the Windows app does. Icon flashes
    in the Dock: set `LSUIElement` before the app object is made. Name
    field does not take typing: bring the alert's window to the front
    after the app comes forward.
  - 2026-11-29: the owner gave this item to an agent. The agents have no
    screen (`NSScreen.screens()` is empty; the session is a background one
    and another user is logged in at the Mac's own screen), so the look
    itself stays here for the owner. What can be done without a screen is
    item 11e, which is done first.
  - From item 13d (2026-11-29; holds once 13f has given the app its
    main menu): in the name window Cmd-V pastes, and Cmd-C, Cmd-X and
    Cmd-A copy, cut and select all. Note whether a menu bar of the
    cat's own shows while the name window is open (expected: none),
    and if one shows, whether "Edit" stands in it as a menu of its own
    and not in the place of the app's menu.
  - From item 13f (2026-11-29): the app holds the main menu now, so the
    lines above can be looked at.
  - From item 14a (2026-11-29), three things no line here asked for:
    the cat has no box, border or shadow round it and stays above
    other windows; the cat is not in the Cmd-Tab switcher; after the
    menu is opened and closed, typing carries on in the app in front.

- [x] **11e. Item 11d's list checked without a screen** (done 2026-11-29, by agent `logic`, read only; split off 11d on 2026-11-29)
  - Why: every line of 11d's list is a claim nobody has seen. Many of them
    can be judged from the code, and some tried against the real AppKit
    with no screen, before the owner spends time looking. It is also the
    review of `platform`'s items 12, 11b, 11c and 13b by the other agent.
  - Files: none. Read only; findings come back in the agent's report and
    are written into this file by the main agent.
  - Steps: for each line of 11d's list, find the code that should make it
    true and judge whether it will hold on a real screen. Try what can be
    tried with the real AppKit and no screen, in a child process with a
    time limit (never `NSScreen.screens()[0]`, no status item, no alert,
    no deliberate crash). Mark each line: backed by the code, doubtful
    (with file, line and reason), or cannot be told without a screen.
  - Tests: none added by the agent; a finding that is a real fault becomes
    its own item with its own test.
  - Done when: every line of 11d's list has a mark, every finding has been
    re-run by the main agent, and each real fault is a new item here.
  - Done: 11d's list is 43 separate claims. 34 are backed by the code and
    by what was run, 3 will not look the way the list said (written into
    11d and 11c), 6 need a screen (clicks passing through, speed after
    minutes, the Dock moved, the cat face in the menu bar, the name field
    taking typing, typing going back). "Run" means the real AppKit with
    no screen (the panel never shown or moved, no status item, no alert)
    or the real logic: the real timer in three run-loop modes, Sleep and
    Quit through the real menu, real mouse events for click, drag and
    right click, the three end signals, save and restart. The table with
    all 43 is in walkthrough section 29.
  - Faults found, each re-run by the main agent where it could be run,
    each a new item: 10c (Hide Others), 11f (two gaps in the launcher),
    13c (a guard no test holds), 13d (no paste in the name window).
  - Small things, left: the cat takes no mouse while the name window is
    open; the name is shown nowhere but in the Name... field; walking and
    falling are 10 steps a second by design, so they look stepped.
  - Done: 621 tests pass (with item W2). Walkthrough section 29.

- [x] **11f. A cat that will not go away: the launcher's path for it has no test** (done 2026-11-29, by agent `logic`, a test only; found by item 11e on 2026-11-29; its second gap split off as 11g on 2026-11-29, before the work)
  - Why: when S is pressed and the cat is still there afterwards,
    `run_cat.command` says "The cat did not go away. Start this again
    and press S once more." No test reaches that line.
  - Files: `tests/test_launcher.py`.
  - Steps: one test, in the way of the launcher tests that run a copy of
    `run_cat.command` in `tmp_path` with a fake `python3`: a fake cat
    that ignores the plain `kill`; the launcher says the sentence and
    ends with code 1. The test ends the fake cat itself afterwards, so
    nothing is left running.
  - Tests: that one; it fails when the launcher's check is taken out.
  - Done when: tests pass and the break-and-undo shows the failure.
  - Done: `test_a_cat_that_a_plain_kill_does_not_end_is_said_so_and_is_not_forgotten`
    in `tests/test_launcher.py`. A fake cat that ignores the plain
    `kill`: the launcher ends with code 1 and the sentence, after asking
    50 times for a tenth of a second (its 5 seconds); the cat still runs,
    `data/cat.pid` still holds its number, and a further start says the
    cat is already there and starts no second one. The test ends the
    fake cat itself. The fake `python3` gained a switch
    (`FAKE_CAT_STAYS`), and this one test puts a fake `sleep` on its
    path, so it takes half a second and not five. `run_cat.command` is
    unchanged.
  - With the launcher's check taken out it is the one test that fails
    (1 failed, 27 passed; run by the agent and again by the main agent).
    It also fails with the number file removed too early and with the
    wait cut to half a second.
  - Known and left: a cat that is only slow (it ends after the 5 seconds)
    is told "did not go away"; the next start then finds no cat and
    starts a new one, which is not what the sentence says will happen.
  - Done: 627 tests pass (with item W2f).

- [x] **11g. The launcher must find the cat with `PYTHONSAFEPATH=1`** (done 2026-11-29, by agent `platform`; found by item 11e on 2026-11-29; split off 11f)
  - Why: with `PYTHONSAFEPATH=1` set in the owner's shell,
    `python -m deskcat` does not find the cat ("No module named deskcat",
    exit 1; run 2026-11-29), and the launcher would show only that line.
  - Files: `run_cat.command`, `tests/test_launcher.py`.
  - Steps: the launcher sets `PYTHONPATH` to its own folder before it
    starts the cat (the tests' own child processes already do).
  - Decided before the work (2026-11-29): the launcher's folder goes
    first and whatever `PYTHONPATH` held already stays behind it, so an
    owner who set one loses nothing.
  - Tests: a copy of the launcher run with `PYTHONSAFEPATH=1` and a fake
    `python3` that shows what it was given.
  - Done when: tests pass, the new check fails with the line taken out,
    and `PYTHONSAFEPATH=1 ./run_cat.command` here reaches "no screen is
    attached" and not "No module named deskcat".
  - For W2b: `run_cat.bat` needs the same line.
  - Done: `export PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}"` in
    `run_cat.command`, just before the cat is started. The setup (venv
    and pip) does not see it: only `-m deskcat` needs it. Unset or empty
    gives the folder alone, with no stray empty entry.
  - Tests: `test_the_cat_is_given_the_launchers_folder_first_on_its_path_and_keeps_what_was_there`
    (unset, empty, and an existing value kept behind the folder). The
    fake `python3` writes down the path it was given as the cat. With
    the line taken out all three cases fail (run by the agent and again
    by the main agent); the agent also saw them fail with the folder
    last, the old value dropped, no guard for an empty one, and no
    `export`.
  - Real run here (no screen): `PYTHONSAFEPATH=1 ./run_cat.command` now
    reaches "no screen is attached" (run by both); the `data/` folder it
    made was deleted.
  - Known and left: no test holds that the setup does not see the path;
    it is a choice, not a defence.
  - Done: 631 tests pass.

- [x] **12. Drag, drop and click** (done 2026-11-28, by agent `platform`; not tried on a real window)
  - Why: spec section 5, v1 part.
  - Files: `deskcat/hand.py`, `tests/test_hand.py`, `deskcat/macos/window.py`,
    `tests/test_macos_window.py`, one test in `tests/test_windows_window.py`.
  - Steps: mouse down on the cat starts a drag after a small movement, the
    window follows the pointer, mouse up drops; a click without movement pokes.
  - Notes from items 8 and 10: call `Cat.drag_to(x, y)` on every mouse
    move while held, so the loop keeps pushing the cat's position to the
    window as on any tick; `drag_to` and `drop` take the logic's
    coordinates (bottom-left corner, y above the ground). Anything added to
    `DeskcatView` must be a real Objective-C method that AppKit calls:
    PyObjC reads every method name there as an Objective-C one.
  - Tests: fake mouse events call `pick_up`, `drop` and `poke` as expected.
  - Done: the drag-or-click rules are plain Python in `deskcat/hand.py`,
    written once for both systems: `Hand(cat)` with `press(x, y)`,
    `move(x, y)`, `release(x, y)`, given the pointer's position in the
    logic's coordinates. A press that travels `DRAG_AFTER` (4) points
    becomes a drag: `pick_up`, then `drag_to` on every move, `drop` on
    release; otherwise the release is a `poke`. The macOS window gained
    `set_hand(hand)` (None stops it) and the view the four methods AppKit
    calls: `mouseDown_`, `mouseDragged_`, `mouseUp_`, `acceptsFirstMouse_`.
    A press on a fully clear pixel of the shown frame is ignored. The
    pointer is read from the screen (`NSEvent.mouseLocation()`), since
    the window itself moves during a drag. `Hand` never moves the window;
    the app does that through `Loop.refresh()` (see 11b).
  - Tests: 11 in `tests/test_hand.py`, 6 new in
    `tests/test_macos_window.py`. The test that compares the two
    `CatWindow` classes now allows the names in `WAITING_FOR_W3`
    (`set_hand`) on macOS only, and fails once Windows has one of them.
  - Checked without a window: under the real PyObjC the view class loads,
    can be made, and answers to all four mouse methods.
  - Not checked ("works by hand" is moved into 11d, there is no app to
    try it in yet): that mouse events reach a panel that never takes the
    keyboard; that macOS passes clicks on clear pixels to what is
    underneath; the guard's up and down on a real view and on a Retina
    screen; the pointer's position with a second screen; how the 4-point
    threshold and the drag feel.
  - Done: 458 tests pass (with item 11a). Decisions in walkthrough section 21.

- [x] **13. Right-click menu and menu bar item** (done 2026-11-29 with 13b; not tried on a real screen; split 2026-11-28 into 13a and 13b: what the menu holds and does is the same on both systems, so it is written once in plain Python, as the loop and the hand were)
  - Why: Sleep, Settings (name only in v1) and Quit; Feed and Play show as
    disabled until they exist. The notes below hold for both parts.
  - Files: see 13a and 13b.
  - Steps: one menu builder used for both the right click and a menu bar
    item; Sleep calls `Cat.nap()`; Settings asks for the name and saves it;
    Quit saves then stops the app.
  - Tests: menu holds the expected items in order with Feed and Play disabled;
    Sleep calls `nap()`; Quit saves then stops the app.
  - Note from item 12: the right button is untouched so far. A method
    added to `DeskcatView` for it (such as `rightMouseDown_`) must be a
    real AppKit name; the name test asks the real AppKit. After Sleep,
    call `loop.refresh()` and look at `loop.rate` again. Quit only needs
    the app's `terminate_`: the save already hangs on the will-terminate
    notification in `deskcat/macos/app.py`. A menu action is called by
    AppKit, so it needs the same guard as the driver's methods there.
  - Done when: 13a and 13b are done.

- [x] **13a. The menu's content and the cat's name, in plain Python** (done 2026-11-28, by agent `logic`)
  - Why: W3's Windows menu must hold "the same items as item 13". One
    list and one set of actions, used by both menus, keeps them the same.
  - Files: `deskcat/menu.py`, `tests/test_menu.py`, `deskcat/loop.py`,
    `tests/test_loop.py`, `deskcat/store.py`, `tests/test_store.py`.
  - Steps: `deskcat/menu.py` holds the entries in the spec's order (Feed,
    Play, Sleep, Settings, Quit), each with a key, a title and whether it
    can be chosen (Feed and Play cannot, yet), and a `Menu` that is given
    the loop and two things only a window layer can do: ask the user for
    a name, and end the app. Choosing Sleep naps the cat and refreshes;
    Settings asks for a name and, if one comes back, has the loop keep
    and save it; Quit ends the app; an entry that cannot be chosen does
    nothing. The loop gets the cat's name as a fact and a way to change
    it that saves at once and follows the store's rule for a name (one
    rule, in `deskcat/store.py`, used by `load` too).
  - Tests: the entries in order with Feed and Play not choosable; Sleep
    naps and refreshes; Settings with a name, with a cancel and with a
    name the rule refuses; Quit calls the ending and nothing else; the
    new name is in the file and survives a restart; a failed save of the
    name does not raise.
  - Done: `deskcat/menu.py` has `Entry(key, title, enabled)`, `ENTRIES`
    (feed, play, sleep, settings, quit; Feed and Play not enabled; the
    Settings entry reads "Name..." because that is all it does so far)
    and `Menu(loop, ask_name, end)` with `entries` and `choose(key, now)`.
    `Loop` gained `name` (None before `start`) and `rename(name, now)`,
    which keeps a good name, saves at once and returns True; a refused
    name changes nothing. The one rule is `store.clean_name(text)`, used
    by `load` too: line breaks, tabs and runs of spaces become one space,
    characters that cannot be seen are dropped, and what is left must be
    1 to 40 characters. Before this, a line break or a control character
    inside a name got through.
  - Tests: 21 in `tests/test_menu.py` (three of them added by me: an
    entry that is greyed out is stopped by being greyed out, not by Feed
    and Play having nothing to do yet), 12 new in `tests/test_loop.py`,
    34 new in `tests/test_store.py`.
  - For 13b and W3: read `menu.entries` each time the menu opens and
    hand back `entry.key`. `choose` can raise `OSError` (Sleep with no
    screen): catch it as after a mouse event, then look at `loop.rate`
    again. `Menu` gives no sign that a name was refused: limit the text
    field to `store.NAME_LIMIT` or compare `loop.name` afterwards. Take
    `now` after the name window closes, not before it opens. `end()`
    must not save; the will-terminate path already does. After 13b the
    launcher's "press S" line should also name the menu's Quit.
  - Done: 555 tests pass (with item 11c). Decisions in walkthrough section 25.

- [x] **13b. macOS right-click menu and menu bar item** (done 2026-11-29, by agent `platform`; not tried on a real screen)
  - Why: the way to Sleep, Settings and Quit on macOS.
  - Files: `deskcat/macos/menu.py`, `tests/test_macos_menu.py`,
    `deskcat/macos/window.py`, `deskcat/macos/app.py` and their tests.
  - Steps: build one `NSMenu` from the entries of `deskcat/menu.py`, used
    for both the right click on the cat and a menu bar item; a chosen
    entry goes to `Menu`; the name is asked for in a small window with a
    text field; Quit is the app's `terminate_`.
  - Tests: with a fake `AppKit`: the menu holds the entries in order with
    Feed and Play disabled; each entry reaches `Menu`; the right click
    opens it; the menu bar item holds the same menu.
  - Done when: tests pass and it works by hand (added to 11d's list if
    the owner's first look has not happened yet).
  - Done: `deskcat/macos/menu.py` has `CatMenu(driver)`, which builds
    one `NSMenu` from `driver.entries` (read again each time the menu
    opens), greys out what is not enabled, and sends a chosen entry's key
    to `driver.choose`; `add_to_menu_bar()` puts a cat face in the menu
    bar that opens the same menu. `ask_name(current)` is a small window
    with one text field, OK and Cancel; the app comes to the front for it
    and the app that was in front gets the keyboard back afterwards; a
    name the rule refuses gets a beep and the window again. The window
    gained `set_menu(menu)` (on macOS only for now, listed in
    `WAITING_FOR_W3`); a right click on a clear pixel opens nothing.
    `deskcat/macos/app.py` now uses the shared `Driver` (W2a) and only
    makes the timer. The launcher's last line names Quit first.
  - Tests: 17 new (`tests/test_macos_menu.py` and the wiring in the app
    and window tests); 6 app tests went away because
    `tests/test_driver.py` holds them now.
  - Checked for real, without a screen: a real `NSMenu` built by
    `CatMenu` holds Feed and Play greyed out and Sleep, Name... and Quit
    enabled; choosing Sleep through the real menu reaches
    `driver.choose("sleep")`; a greyed-out item does nothing. The real
    start with no screen still ends with the plain sentence and code 1.
  - Not checked ("works by hand" is in 11d): the right click on the cat;
    the cat face in the menu bar; the name window taking typing and
    giving the keyboard back; the cat moving while a menu or the name
    window is open; Quit saving.
  - Done: 597 tests pass (with item W2a). Decisions in walkthrough section 27.

- [x] **13c. No app in front must not end the cat** (done 2026-11-29, by agent `platform`; found by item 11e on 2026-11-29)
  - Why: `ask_name` gives the keyboard back to the app that was in front
    and guards against there being none (`if before is not None:` in
    `deskcat/macos/menu.py`). No test holds that guard: with it removed,
    all 31 tests of the menu and the app still pass (re-run by the main
    agent). Without it a missing front app, which is what this session
    has, would end the cat with code 1.
  - Files: `tests/test_macos_menu.py`.
  - Steps: one test where the fake `frontmostApplication` gives None.
  - Tests: that one; it fails with the guard removed.
  - Done when: tests pass and the break-and-undo shows the failure.
  - Done: `test_with_no_app_in_front_the_name_window_still_answers_and_gives_the_keyboard_to_nobody`
    in `tests/test_macos_menu.py`: with no app in front the name window
    still gives back what was typed at OK and None at Cancel, and nothing
    is given the keyboard afterwards. With the guard removed it is the
    one test that fails (1 failed, 31 passed; run by the agent and again
    by the main agent). `deskcat/macos/menu.py` is unchanged.
  - Done: 622 tests pass.

- [x] **13d. macOS: a main menu with Cut, Copy, Paste and Select All, built** (done 2026-11-29, by agent `platform`; found by item 11e on 2026-11-29, not seen on a screen. Cut in two on 2026-11-29 before it went out, a little too big for one go: setting the menu on the app is item 13f)
  - Why: the app has no main menu (`mainMenu()` is None, run 2026-11-29).
    As far as is known, Cmd-V, Cmd-C, Cmd-X and Cmd-A then only beep in
    the name field; typing works. macOS finds those keys in the app's
    main menu.
  - Files: `deskcat/macos/menu.py`, `tests/test_macos_menu.py`.
  - Steps: a function that builds and gives back the main menu: an
    Edit submenu holding Cut, Copy, Paste and Select All with their
    usual keys. Nothing calls it yet (13f).
  - Decided 2026-11-29, before it went out:
    - `main_menu()` in `deskcat/macos/menu.py`, a plain function next
      to `ask_name`; it gives back a new `NSMenu` each time.
    - What it holds is a constant, `EDIT_ENTRIES`: `("Cut", "cut:",
      "x")`, `("Copy", "copy:", "c")`, `("Paste", "paste:", "v")`,
      `("Select All", "selectAll:", "a")`: title, action, key. The key
      is the small letter alone; AppKit adds Cmd by itself.
    - No target is set on the four: with none, AppKit sends the action
      to whatever has the keyboard, which is the name field. That is
      the whole point, so a test holds "no target".
    - "Which can be chosen" is left to AppKit here (the default): it
      asks the field. Unlike the cat's menu, where it is switched off.
    - Two items at the top: first one with an empty submenu, then
      "Edit" with the four. macOS takes the first item of a main menu
      for the app's own menu (believed; a line for 11d), so Edit is
      not put there.
    - An app without a Dock icon shows no menu bar of its own, so
      nothing new is seen on screen.
  - Tests: with the fake AppKit: two top items, the second titled
    "Edit" with a submenu of the four, in order, each with its action
    and key and no target; a second call gives a new menu. Every
    AppKit name and method used exists in the real AppKit (the
    existing test, widened). A real `NSMenu` built by `main_menu()`
    with no screen holds the same four (macOS only, as the other
    real-AppKit tests).
  - Done when: tests pass, each line of the function fails a test when
    taken out or changed. Whether paste then works is a line for 11d.
  - Done: as decided. `deskcat/macos/menu.py`: the constant
    `EDIT_ENTRIES` and the function `main_menu()` at the end of the
    file; a clause more in the module docstring. Nothing calls it, and
    `deskcat/macos/app.py` is untouched. `tests/test_macos_menu.py`:
    the fake `NSMenu` has a title and `initWithTitle_`, the fake
    `NSMenuItem` has `setSubmenu_`; two new tests with the fake (what
    the menu holds; a new one each time and the cat's menu as it was);
    one new test with the real AppKit in a child process, which also
    holds that AppKit put Cmd on each key; the names test is widened
    for the two new methods and asks the real `NSText` for the four
    actions.
  - Checked by breaking: 39 breaks by the agent in a scratch copy, each
    failed a test; five run again by the main agent (a target set, the
    empty first item left out, the Edit submenu not attached, the
    order changed, a wrong key).
  - For 13f: the real AppKit gives an item that has a submenu the
    action `submenuAction:`, where the fake leaves it at None.
  - Not checked, needs a screen: everything. Lines added to 11d.
  - Done: 711 tests pass (with W2x).

- [x] **13f. macOS: the app is given its main menu** (done 2026-11-29, by agent `platform`, not seen on a screen; second part of 13d, cut off 2026-11-29; needs 13d)
  - Why: the menu of 13d does nothing until the app holds it.
  - Files: `deskcat/macos/app.py`, `tests/test_macos_app.py`.
  - Steps: in `run()`, `app.setMainMenu_(main_menu())`, before the
    window is made.
  - Tests: the fake app holds a main menu with the four entries after
    `run()` has started; `setMainMenu_` exists in the real AppKit.
  - Done when: tests pass, the line fails a test when taken out.
    Whether Cmd-V then pastes in the name window is a line for 11d.
  - Decided before it went out (2026-11-29, round 27; size looked at
    first: one line and its tests, not cut): the line goes right after
    `setActivationPolicy_` and before `CatWindow()`; `main_menu` is
    imported next to `CatMenu` and `ask_name`. The fake app in the test
    gets a `setMainMenu_` that keeps what it is given and writes it in
    the log; the order test and the list of AppKit methods are widened
    on purpose. Nothing else of `deskcat/macos/` changes.
  - Done: as decided. `deskcat/macos/app.py`: `main_menu` imported,
    `app.setMainMenu_(main_menu())` with a two-line comment between
    `setActivationPolicy_` and `CatWindow()`. `tests/test_macos_app.py`:
    the fake `App` has `main_menu` (None at first) and a `setMainMenu_`
    that writes into the log; one new test,
    `test_the_app_holds_a_main_menu_with_the_four_of_the_edit_menu_set_once`;
    the order test and the list of AppKit methods are widened.
  - Checked by breaking: 11 breaks by the agent in a scratch copy, each
    failed a test; three run again by the main agent (the line taken
    out, the line after the window, an empty menu given).
  - Noticed, left as it is: with no screen the menu is set before
    `run()` returns 1. Nothing is shown then and the process ends, so
    it does no harm; no test holds it either way.
  - Not checked, needs a screen: whether the keys then work in the
    name window. The lines are in 11d and can be looked at now.
  - Done: 714 tests pass (with W3g).

- [x] **13e. A name window that fails must still give the keyboard back** (done 2026-11-29, by agent `logic`: a test only, in a file of its own that round; noticed while doing 13c on 2026-11-29)
  - Why: `ask_name` in `deskcat/macos/menu.py` resets its "a question is
    open" mark and gives the keyboard back in a `finally`, so that an
    error in the name window leaves neither stuck. No test makes the name
    window fail: with the reset done only when there was no error, all 32
    tests of the menu and the app still pass (run by the main agent). A
    stuck mark would mean Name... never opens again until the cat is
    restarted.
  - Files: `tests/test_macos_menu.py`.
  - Steps: one test where the fake name window raises: the error comes
    out, a second `ask_name` opens a window again, and the app that was
    in front got the keyboard back.
  - Tests: that one; it fails when the `finally` is made to skip errors.
  - Done when: tests pass and the break-and-undo shows the failure.
  - Done: `test_a_name_window_that_fails_lets_the_error_out_gives_the_keyboard_back_and_can_be_asked_again`
    in `tests/test_macos_menu.py`. The fake alert raises once: the error
    comes out of `ask_name`, the app that was in front has the keyboard
    again, and a second `ask_name` opens a window and answers. With the
    reset and the give-back done only when there was no error, it is the
    one test that fails (1 failed, 32 passed; run by the agent and again
    by the main agent). `deskcat/macos/menu.py` is unchanged; its
    `finally` is right.
  - The break, for a re-run: in `ask_name`, `return text` in the loop
    becomes `break`; `finally:` becomes `except BaseException: raise` and
    `else:`; `return text` is added at the end.
  - Done: 624 tests pass (with item W2e).

### Windows layer

None of these can be tried by hand here: there is no Windows machine. Each is
built and tested against a fake `tkinter`, and its hand check is done by the
owner on a Windows PC. Everything said below about how Windows behaves is
unchecked until then.

- [x] **W1. Windows window** (done 2026-11-28, by agent `platform`; never run on Windows)
  - Why: the same cat on a Windows desktop.
  - Files: `deskcat/windows/__init__.py`, `deskcat/windows/window.py`,
    `tests/test_windows_window.py`.
  - Done: `CatWindow(size=SIZE, scale=SCALE)` with the same four methods
    as the macOS one (`show`, `show_frame`, `move_to`, `bounds`; a test
    compares the two classes). A `tkinter` window with no border
    (`overrideredirect`), always on top (`-topmost`), and the key colour
    `#ff00ff` made see-through (`-transparentcolor`). `show_frame` paints
    clear pixels in the key colour, enlarges by whole pixels, and refuses
    a half-clear pixel or a solid pixel in the key colour. `move_to` turns
    "height above the ground" into Windows screen coordinates from the
    work area (the screen without the taskbar), read through `ctypes`;
    `bounds()` gives `(left, right, top)` for `World` from the same area.
  - Tests: with a fake `tkinter` and a fake Windows call: the three window
    settings; nothing shown until `show()`; every frame of every animation
    is accepted with the real palette; geometry and bounds with the
    taskbar at the bottom, the left and the top; a guard that checks every
    `tkinter` name used against tkinter's own source (this Mac's Python
    has no working `tkinter`, so it cannot be imported here).
  - Not checked, all waiting for a Windows PC: that the key colour is
    see-through and lets clicks through; always on top, no border, no
    taskbar button; showing a borderless window after hiding it; the
    colour text handed to the picture and the option names; whether
    positions agree on a scaled display and whether the art blurs there;
    more than one monitor; whether a click takes the keyboard.
  - For W2 and W3: the Tk window and its label are private, and a test
    refuses extra public methods on `CatWindow`, so how the app reaches
    the window for its timer, main loop and mouse events must be decided
    there (and the macOS side kept the same). A failed work-area call
    raises `OSError`.
  - Done: 411 tests pass (with item 9). Decisions in walkthrough section 19.

- [x] **W2a. The driver, in plain Python** (done 2026-11-28, by agent `logic`; split off W2)
  - Why: `_Driver` in `deskcat/macos/app.py` is what the timer, the mouse
    and the notifications call. Apart from making the timer it uses
    nothing of macOS, and the Windows app needs exactly the same. Written
    once, both apps are the same cat; the menu's choices (13b, W3) go
    through it too.
  - Files: `deskcat/driver.py`, `tests/test_driver.py` (and
    `deskcat/menu.py`, `tests/test_menu.py` for the time of a rename).
    Not `deskcat/macos/app.py`: item 13b switches it over.
  - Steps: `Driver(loop, hand, menu, clock, set_timer)`. `tick`, `press`,
    `move`, `release`, `screen_changed`, `quit` as in `_Driver`, plus
    `choose(key)` for a menu entry and `entries` for building a menu.
    `set_timer(rate)` is the window layer's: "call `tick` this many times
    a second from now on"; the driver calls it for the first timer and
    whenever the loop asks for another rate, and only then. `OSError`
    (no screen) is swallowed; any other error in a call prints its
    traceback, saves, and ends the process with code 1.
  - Tests: with a fake loop or the real one and recorders: everything
    `tests/test_macos_app.py` checks about `_Driver` today, plus the menu
    choice.
  - Done: `deskcat/driver.py` as in the steps. `follow_rate()` sets the
    first timer and a new one only when the rate changes. The exit is
    `os._exit`, looked up when called, so tests can replace it. Whatever
    goes wrong while reporting an error, the process still ends, and the
    save is still tried (started without a console there is nowhere to
    print to). `Menu.choose(key, clock)` now takes the clock, not a time,
    and reads it only when saving a name, after the owner has typed it.
    The driver does not refresh after a menu choice; `Menu` does where an
    entry changes what is seen (Sleep).
  - Tests: 30 in `tests/test_driver.py`, one more in `tests/test_menu.py`.
  - For W2 and W3: `set_timer(rate)` cancels the `after` before and
    starts one of `round(1000 / rate)` ms. Menu commands call
    `driver.choose(entry.key)`. `end` must not save; `driver.quit` does.
    Ticks may arrive while the name window is open; that is safe. An
    `OSError` from `ask_name` or `end` is swallowed together with the "no
    screen" one; they cannot be told apart.
  - Done: 586 tests pass. Decisions in walkthrough section 26.

- [x] **W2. Windows app loop** (done 2026-11-29, by agent `platform`; never run on Windows; needs W2a; the launcher part split off as W2b on 2026-11-29)
  - Why: makes the cat move on Windows.
  - Files: `deskcat/windows/app.py`, `deskcat/__main__.py`, `tests/test_windows_app.py`
    (and `deskcat/windows/window.py` with its test only for the way to the
    Tk root; a test of `__main__`'s wording where the new wording needs it).
  - Steps: drive `deskcat/loop.py` with `root.after`; read the work area (the
    screen minus the taskbar) through `ctypes` for the world bounds;
    `__main__` starts this layer on Windows. The launcher is W2b.
  - Decided before the work (2026-11-29, reasons go into the walkthrough):
    `run(path=None, clock=datetime.now)` as on macOS, built from the shared
    `Loop`, `Hand`, `Menu` and `Driver`. The app reaches the Tk root
    through a function of the module `deskcat/windows/window.py`, not a
    new public method of `CatWindow` (the two windows keep the same public
    methods). No menu and no mouse yet (W3): until then `ask_name` gives
    None. Quit ends the main loop and does not save; the save is
    `driver.quit()` after the main loop comes back. Tk tells nobody when
    the taskbar moves, so the app reads the work area about once a second
    and calls `driver.screen_changed()` when it changed. Ctrl-C and the
    other end signals end the main loop, as on macOS.
  - Tests: with fakes, one timer tick moves the window and updates the frame;
    the sleep rate is used while asleep; the bounds come from the work area;
    quit saves.
  - Note from items 11a and 10b: the Windows `move_to` can raise `OSError`
    inside `Loop.tick` and `Loop.refresh`, and the loop does not catch
    window errors there. Catch `OSError` around both, as the macOS app
    does, and set the next `root.after` before calling `tick`, so one bad
    tick does not stop the cat for good.
  - Note from item 11b: `deskcat/__main__.py` needs a `win32` branch and
    `NO_WINDOW_HERE` a new wording. The driver is shared now (W2a,
    `deskcat/driver.py`); `deskcat/macos/app.py` shows how little is left
    for a system to do: make the app, the window, the loop, the menu and
    the driver, and supply `set_timer`.
  - Done when: tests pass and, on a Windows PC, `.venv\Scripts\python.exe -m deskcat`
    shows the cat wandering and napping above the taskbar, clicks pass through
    the clear parts, there is no taskbar button, and a restart brings the cat
    back where it was.
  - Done: `deskcat/windows/app.py` with `run(path=None, clock=datetime.now)`,
    the twin of the macOS one, and `tk_root(window)` in
    `deskcat/windows/window.py`. `python -m deskcat` starts it on Windows.
    One `after` brings the next tick and is set before the tick runs; a
    change of rate takes it back and sets another, so there is always
    exactly one. A second chain of `after` looks at the work area once a
    second (`WATCH_MS`) and tells the driver only when `window.bounds()`
    changed; a change the loop could not take is handed over again. Quit,
    a request to close the window (`WM_DELETE_WINDOW`: Alt-F4, `taskkill`
    without `/F`), Ctrl-C, SIGTERM and SIGBREAK all only end the main
    loop; the one save comes after it, then the root is destroyed. An
    error in the little that Tk calls here and that is not the driver's
    is shown, the cat is saved and the exit code is 1. A start that fails
    also destroys the root. `NO_WINDOW_HERE` now ends "It runs on macOS
    and on Windows."
  - Tests: 23 in `tests/test_windows_app.py` (a fake Tk main loop with its
    own clock), one for `tk_root`; the wording test now uses `linux`. The
    agent switched off 41 things, each caught by a test; six of them
    were switched off again by the main agent, all caught.
  - Not checked (no Windows PC, and this Mac's Python has no tkinter):
    all of it. By hand on a Windows PC, with
    `.venv\Scripts\python.exe -m deskcat`: the cat appears and walks at
    normal speed; asleep it changes frame about once a second; dragging
    the taskbar to another edge brings the cat back inside within about a
    second; Ctrl-C, Ctrl-Break and closing the console window each end it
    within a second with a fresh `saved_at` in `data\state.json`;
    `taskkill /pid <number>` without `/F` ends it and saves; Alt-F4 after
    a click on the cat ends it with no error text; a changed screen
    resolution leaves the cat visible; afterwards no `python.exe` is left
    in Task Manager; a second start brings the cat back where it was.
  - Not looked at: what happens when Windows logs off or shuts down. The
    save every minute is what is surely kept.
  - Correction 2026-11-29 (from item W2c): in the list above, "closing
    the console window" most likely does NOT save. As far as is known,
    Windows ends the process as soon as the close has been noted, before
    the next tick can act on it; `saved_at` is then up to a minute old.
    Decided: no code for this. The launcher will start the cat with
    `pythonw` (W2b), which has no console to close; only someone running
    `python.exe -m deskcat` by hand meets it, and the save every minute
    covers them.
  - From item W2c, more to try by hand on a Windows PC:
    1. Start with `python.exe -m deskcat`, wait a few seconds, close the
       console window with its X. Is `saved_at` in `data\state.json` from
       that moment, or up to a minute old? (Expected: old.)
    2. Put the cat to sleep, then press Ctrl-C: does it end within about
       a second?
    3. `taskkill /pid <number>` without `/F`: does it say the signal was
       sent, and is `saved_at` fresh? If it says the process "can only be
       terminated forcefully", write that down: W2b needs to know.
    4. End the cat from Task Manager ("End task"): saved or not?
    5. Log off Windows with the cat running and log in again: how old is
       `saved_at`?
    6. Set display scaling to 125% or 150%: is the cat sharp or blurred,
       is there a pink edge, does it stand exactly on the taskbar and
       reach the right edge? (If blurred: the process has to say it is
       scaling-aware before the Tk root is made, and the cat's scale then
       has to follow the screen. A new item when seen.)
    7. With a second monitor: the cat should stay on the main one.
    8. Watch a long walk: even, or a small hitch about once a second?
       (Windows timers move in steps of about 16 ms, so there may be 9
       ticks a second, not 10. The speed stays right: the loop goes by
       the clock.)
    9. Start once with `pythonw.exe -m deskcat`: the cat should appear
       with no console. (A failed start shows nothing at all until W2b.)
  - Done: 621 tests pass (with item 11e). Decisions in walkthrough section 28.

- [x] **W2c. Review of W2 by the other agent** (done 2026-11-29, by agent `logic`, read only; asked for by the owner on 2026-11-29)
  - Why: W2 was written and tested against a fake Tk and has never run on
    a PC. The agent that did not write it reads it before the launcher
    (W2b) and the mouse and menu (W3) are built on top.
  - Files: none. Read only: `deskcat/windows/app.py`, `tk_root` in
    `deskcat/windows/window.py`, the `win32` branch of
    `deskcat/__main__.py`, `tests/test_windows_app.py`.
  - Steps: look for what would go wrong on a real Windows PC (Tk's timers
    and main loop, the end signals, `pythonw`, the work area), for an
    error that could get back into Tk, and for a test that still passes
    with its defence switched off (break and undo at once).
  - Tests: none added by the agent; a real fault becomes its own item.
  - Done when: every finding has been run again by the main agent and
    each real fault is a new item here.
  - Done: 9 findings. Found sound, by running the real `Driver` and
    `Loop` under the app against the tests' fake Tk: over 4000 random
    steps (waits, Sleep, clicks, drags, falling asleep inside a tick, a
    work area that changed or could not be read) there was always exactly
    one tick timer and one watch; no path saves twice; a signal inside a
    tick lets the tick finish, then one save; three seconds without a
    work area stop nothing; each of the 23 tests checks what its name
    says.
  - Faults, each run again by the main agent, each a new item: the read
    of the work area before the start is held by no test (W2d); an error
    while an error is being shown gets out of `own`, and the save is then
    skipped, and the order "quit first, then show" is held by no test
    (W2e).
  - From memory only, written under W2 as a correction and as lines to
    try on a PC: closing the console window most likely does not save;
    `taskkill` without `/F` and Alt-F4 are not sure to reach the save;
    SIGTERM never arrives from outside on Windows (harmless); a blurred
    cat with display scaling; about 9 ticks a second. Under `pythonw`
    every message is lost but nothing breaks (run, with `sys.stderr` set
    to None); W2b's log file is the answer.
  - Done: 622 tests pass (with item 13c). Walkthrough section 30.

- [x] **W2d. A taskbar that moves during the start must not be missed** (done 2026-11-29, by agent `logic`, a test only; found by item W2c on 2026-11-29)
  - Why: `run()` in `deskcat/windows/app.py` reads the work area before
    `loop.start`, so that a change in between is seen a second later. No
    test holds that order: with the two lines swapped all 23 tests pass
    (run by the main agent), and the cat then keeps the old bounds for
    good.
  - Files: `tests/test_windows_app.py`.
  - Steps: one test where the fake work area changes during the start;
    a second later the cat's bounds are the new ones.
  - Tests: that one; it fails with the two lines swapped.
  - Done when: tests pass and the break-and-undo shows the failure.
  - Done: `test_a_taskbar_that_moves_while_the_cat_starts_is_seen_a_second_later_and_not_missed`
    in `tests/test_windows_app.py`, with the real loop and cat. The
    window's `show` is wrapped so that the fake work area becomes
    800x600 just before it: `show()` is the last step of `Loop.start`, so
    the loop has read the old area and the app does not read again
    before the main loop. The test first checks that the cat stands at
    the old centre (the change really fell after the loop's read), then,
    one second later, that the cat can be dragged to (736, 536) and
    (0, 0), the bounds of the new area. With the two lines swapped it is
    the one test that fails (1 failed, 26 passed; run by the agent and
    again by the main agent). `deskcat/windows/app.py` is unchanged.
  - By reading, not run: no other moment was found at which a change is
    missed; one that falls between two reads is handed over again by the
    next look.
  - Done: 628 tests pass (with item 10c).

- [x] **W2e. An error while showing an error must not get out** (done 2026-11-29, by agent `platform`; found by item W2c on 2026-11-29; its second half split off as W2f on 2026-11-29, before the work: two changes are one too many for one go)
  - Why: `own` in `deskcat/windows/app.py` promises that no error goes
    back into Tk. If showing the error itself fails (a log that cannot
    be written), that error does get out. Also, "ask to quit first, then
    show" is held by no test: with the two lines swapped all 23 tests
    pass (run by the main agent).
  - Files: `deskcat/windows/app.py` (only `own`), `tests/test_windows_app.py`.
  - Steps: nothing that fails while the error is shown may come out of
    `own` (as `Driver._fail` already does it).
  - Tests: with `traceback.print_exc` made to raise, quit is still asked,
    nothing goes back into the fake Tk, the cat is saved once and the
    exit code is 1. Each fails with its defence switched off, and one
    fails with "show first, then quit".
  - Done when: tests pass and each break-and-undo shows a failure.
  - Done: in `own`, the traceback is shown inside
    `contextlib.suppress(Exception)`, after the code is set and quit is
    asked. Two lines, one import and the docstring; the end of `run()`
    is untouched (that is W2f).
  - Tests: `test_an_error_while_the_error_is_shown_stays_inside_and_the_end_was_asked_for_first`
    makes `traceback.print_exc` raise what a closed stderr gives. It
    holds the guard (nothing back into the fake Tk, quit asked, one
    save, root destroyed after it, code 1) and the order (when the error
    is shown, quit had already been asked). It fails with the showing
    unguarded, with the guard narrowed to `OSError`, and with "show
    first, then quit" (the first and the last run again by the main
    agent).
  - Known and left: only `Exception` is held; a Ctrl-C at the very
    moment the error is shown would still get out. The signal handlers
    make that unlikely.
  - Done: 624 tests pass (with item 13e). Walkthrough section 31.

- [x] **W2f. A main loop that fails must still save** (done 2026-11-29, by agent `platform`; found by item W2c on 2026-11-29; split off W2e)
  - Why: `driver.quit()`, the one save on the way out, stands after
    `root.mainloop()` in `run()` of `deskcat/windows/app.py`. If the main
    loop itself raises (as far as is known, a real Tk can when an error
    in a callback cannot even be reported), the save is skipped.
  - Files: `deskcat/windows/app.py` (only the end of `run()`),
    `tests/test_windows_app.py`.
  - Steps: `driver.quit()` runs in a `finally` after `root.mainloop()`.
  - Decided before the work (2026-11-29): the error of the main loop
    goes on up out of `run()` after the save; Python then shows it and
    ends with code 1 by itself, so nothing new has to report it. The
    root is still destroyed if it can be, and a failure of that must
    not hide the first error. `root.quit()` failing inside `own` is not
    part of this item.
  - Notes from item W2e: the new test's fake `print_exc` that raises is
    a ready way to make the fake main loop raise (take the guard away in
    the test, not in the code). `root.quit()` raising inside `own` is
    still unguarded; decide here whether that belongs in this item or
    is one more small one.
  - Tests: a fake main loop that raises: the cat is saved once. It fails
    with the `finally` taken out.
  - Done when: tests pass and the break-and-undo shows the failure.
  - Done: at the end of `run()`, `root.mainloop()` stands in a `try`
    whose `finally` is `driver.quit()`. When the main loop raised, the
    root is destroyed inside a guard and the same error goes on up;
    nothing is printed or swallowed. The normal way out is as before.
  - Tests: `test_a_main_loop_that_fails_still_saves_once_then_destroys_and_its_error_comes_out`
    and `test_a_destroy_that_fails_too_does_not_hide_the_error_of_the_main_loop`.
    They fail with the `finally` taken out, with the destroy unguarded
    and with the error swallowed (all three run again by the main agent).
  - Known and left: `root.quit()` failing inside `own` is not guarded.
    It only sets a mark in Tk, so it can fail only when Tk is already
    gone, and then there is no good second move; no item for it. The
    handler takes every kind of error (`BaseException`); the tests raise
    an ordinary one, so no test holds the difference.
  - Done: 627 tests pass (with item 11f). Walkthrough section 32.

- [x] **W2g. What the Windows launcher still needs, listed** (done 2026-11-29, by agent `logic`, read only; added 2026-11-29 so that W2b can be cut into small items)
  - Why: W2b is too big for one go: `run_cat.bat` has to start the cat
    without a console, keep a log, remember the process number, know
    whether a cat is already there and put it away, all with Windows
    tools that cannot be tried here. A list of what is missing, piece by
    piece, comes first.
  - Files: none. Read only: `run_cat.bat`, `run_cat.command`,
    `tests/test_launcher.py`, items 11c, W2, W2b and W2c in this file.
  - Steps: go through what `run_cat.command` does, step by step, and say
    for each step whether `run_cat.bat` does it, and if not, what the
    Windows way would be within the rules the `.bat` tests hold (no
    `( )` blocks, every check is `"%errorlevel%"=="0"`, labels and
    `goto`, CRLF). Say for each Windows way how sure it is, since none
    can be run. Propose the pieces in the order they should be built,
    each small enough for one go, with what a text-only test could hold.
  - Tests: none.
  - Done when: the main agent has read the list, decided, and written
    the small items in place of W2b.
  - Done: of the twelve steps of `run_cat.command`, `run_cat.bat` does
    three today (its folder, the temp and pip settings, the first-run
    setup). Missing: the `PYTHONPATH` line, the log, starting the cat on
    its own, knowing that a cat is there, putting it away, the wait and
    what is said at the end. Everything about Windows in the list is
    from memory; none of it could be run.
  - What the list showed, and what was decided from it (walkthrough
    section 34): the macOS way (a process number and the command line)
    does not carry over. `start` gives no number, a number taken from
    outside is most likely that of the venv's small starter and not of
    the Python that owns the window, `tasklist` shows no command line,
    and a plain `taskkill` is only about 55% sure to reach the window.
    So on Windows the cat itself says "I am here" with a file it keeps
    open, and is asked to go with a file it looks for once a second.
    Both are Python that can be tested here; the `.bat` stays simple.
  - Written in place of W2b: W2h to W2p, below.

- [x] **W2b. Windows launcher without a console window** (done 2026-11-29 in code with its last part, W2z; never run on a PC, see the list of W3k. Split 2026-11-29 into W2h to W2p, after the list of item W2g: too big for one go. Needs W2; split off W2 on 2026-11-29: the launcher is its own piece of work, as 11c was on macOS. Ticked with the last of its open parts, W2n and W2z (cut in two on 2026-11-29: W2p into W2p and W2y, W2n into W2n and W2z); the notes here hold for all the parts)
  - Why: `run_cat.bat` still starts the cat with `python.exe` and waits, so
    a console window stays open for as long as the cat lives.
  - Files: `run_cat.bat`, `tests/test_launcher.py`.
  - Steps: start the cat with `pythonw` so no console window stays open, and
    drop the closing pause after a good start.
  - Note from item 11c: `pythonw` has no console, so the Windows launcher
    needs the same log file, process-number file and "is it really a
    cat" check as `run_cat.command`, with Windows tools.
  - Notes from items W2 and 11e: under `pythonw` there is no console and
    `sys.stderr` is None, so "The cat could not start" and any traceback
    are lost unless the launcher sends the cat's output to the log file.
    With no console there is no Ctrl-C: `taskkill` without `/F` is the
    way to put the cat away that saves (`/F` does not). A Python
    installed without its "tcl/tk" option gives a raw `ImportError` from
    `python -m deskcat`; say it in a plain sentence. Set `PYTHONPATH` to
    the folder, as 11f does on macOS.
  - Tests: the `.bat` is read as text only (no Windows here): it starts
    `pythonw`, writes the log and the process number under `data\`, and
    keeps every rule the launcher tests hold today (no `( )` blocks, every
    check is `"%errorlevel%"=="0"`).
  - Done when: tests pass and, on a Windows PC, double-clicking `run_cat.bat`
    shows the cat and leaves no console window; a second double-click says
    the cat is already there.
  - Decided 2026-11-29 (from item W2g; reasons in walkthrough section
    34), for all the parts below: no process number and no `taskkill` on
    Windows. The cat keeps `data\cat.lock` open while it lives (Windows
    does not let a file be deleted while a program holds it open, so
    "can it be deleted?" answers "is a cat there?"), and it ends, with a
    save, when it finds `data\cat.stop`. A cat with no console writes
    its own log. The rules the `.bat` tests hold stay: CRLF, labels and
    `goto`, no `( )` blocks, every check is `"%errorlevel%"=="0"`.
  - Order: W2h, W2i, W2k need nothing else. W2j shares a file with W2i,
    W2l with W2k, so each pair is done one after the other. The batch
    parts W2m, W2n, W2o, W2p all change `run_cat.bat` and go one at a
    time, in that order.

- [x] **W2h. The Windows launcher puts its folder on the cat's path** (done 2026-11-29, by agent `platform`; part of W2b)
  - Why: as item 11g on macOS: with `PYTHONSAFEPATH=1` set, Python does
    not find `deskcat` in the current folder.
  - Files: `run_cat.bat`, `tests/test_launcher.py`.
  - Steps: `set "PYTHONPATH=%CD%"` next to the other `set` lines, with
    what was there kept behind it if that can be written within the
    `.bat` rules (no `( )` blocks); if not, the folder alone, and say so.
  - Tests: text only: the line is there, before the cat is started.
  - Decided 2026-11-29, before it went out: the lines go under `:run`,
    after the setup, so that `venv` and `pip` do not see them (as on
    macOS, item 11g). What was there is kept behind the folder with two
    one-line checks: `if defined PYTHONPATH set
    "PYTHONPATH=%CD%;%PYTHONPATH:"=%"` (quote marks taken out of the old
    value, or they would end the `set` early) and `if not defined
    PYTHONPATH set "PYTHONPATH=%CD%"`.
  - Done when: tests pass. On a PC: `set PYTHONSAFEPATH=1`, then the
    launcher still starts the cat.
  - Done: the two decided lines under `:run` in `run_cat.bat`, with
    `rem` lines saying why. One test,
    `test_windows_launcher_puts_its_folder_first_on_the_cats_path_and_keeps_what_was_there`.
    The order of the two lines matters: the other way round the folder
    would be on the path twice.
  - Checked by breaking: 7 breaks by the agent, each failed a test; two
    run again by the main agent (old path not kept, lines swapped).
  - Not checked, needs a PC: that cmd reads the two lines as argued
    (the agent is about 90% sure).

- [x] **W2i. A cat with no console writes its own log** (done 2026-11-29, by agent `logic`; part of W2b)
  - Why: started with `pythonw` there is no console and `sys.stderr` is
    None, so "The cat could not start" and every traceback are lost. On
    macOS the launcher sends the output to `data/cat.log`; a `.bat`
    cannot do that surely for `pythonw`.
  - Files: `deskcat/__main__.py`, `tests/test_main.py` (new).
  - Steps: first thing in `main()`, before a window layer is loaded: if
    `sys.stderr` is None, open `cat.log` next to the save file
    (`store.DEFAULT_PATH`'s folder, made if missing) for appending, point
    `sys.stdout` and `sys.stderr` at it, and write the same
    "--- started <date and time> ---" line the macOS launcher writes.
    With a console nothing changes and no file is made. A log that
    cannot be opened must not stop the cat. The clock is passed in.
  - Tests: real, in `tmp_path`: with `sys.stderr` set to None a print
    and a traceback land in the file; with a console no file is made; a
    folder that cannot be written stops nothing.
  - Decided 2026-11-29, before it went out: a function
    `log_to_file(clock=None)` in `deskcat/__main__.py`, called first in
    `main(clock=None)` and only when `sys.stderr is None`. The file is
    opened for appending, written line by line (so a cat that dies
    leaves its last line), as UTF-8 with letters it cannot write turned
    into `\x..` rather than an error. `datetime` and `store` are
    imported inside the function: `tests/test_macos_app.py` holds the
    top of the file to two imports, so that nothing heavy loads early.
  - Done when: tests pass, each defence fails when switched off. On a
    PC: `pythonw.exe -m deskcat` with something broken leaves the reason
    in `data\cat.log`.
  - Done: `log_to_file(clock=None)` and `LOG_NAME = "cat.log"` in
    `deskcat/__main__.py`; `main(clock=None)` calls it first, only when
    `sys.stderr is None`. Five tests in the new `tests/test_main.py`:
    a print and a traceback land after the started line (also a letter
    the file cannot hold); a second start adds and does not wipe; the
    log is there before the window layer starts; with a console no
    file and no folder is made; a log that cannot be opened stops
    nothing (a plain file where the folder should be, and a folder
    where the log should be). The tests take the console away with a
    small `no_console()` helper and not with a fixture: pytest puts its
    own streams back when a test body starts.
  - Checked by breaking: 17 breaks by the agent, each failed a test;
    two run again by the main agent (log always, log never).
  - Not guarded, on purpose: a write that fails after the log is open
    (a full disk). Not run on Windows or under a real `pythonw`.

- [x] **W2j. A plain sentence for a Python without tkinter** (done 2026-11-29, by agent `logic`; part of W2b; after W2i, same file)
  - Why: a Python installed without its "tcl/tk" option gives a raw
    `ImportError` traceback from `python -m deskcat` on Windows.
  - Files: `deskcat/__main__.py`, `tests/test_main.py`.
  - Steps: the `win32` branch catches the `ImportError` for `tkinter`,
    prints one sentence that says what to install, and returns 1. Any
    other import error still comes out as it is.
  - Tests: a fake failing import gives the sentence and code 1; another
    import error is not swallowed.
  - Decided 2026-11-29, before it went out: the sentence is a constant
    `NO_TKINTER`. Only an `ImportError` whose `name` is `tkinter` or
    `_tkinter` is caught; `return app.run()` stays outside the `try`,
    so an import that fails while the cat runs is not taken for this.
    The test in `tests/test_windows_app.py` that held the `win32`
    branch to exactly two lines was loosened by the main agent first, to
    what it is for: the Windows layer is imported inside that branch
    and nowhere else, and the branch returns `app.run()`.
  - Done when: tests pass, each defence fails when switched off.
  - Done: `NO_TKINTER` in `deskcat/__main__.py` ("The cat could not
    start because this Python has no tkinter: install Python again with
    its "tcl/tk" option switched on, then start the cat again.") and
    the `try` around the import in the `win32` branch, as decided.
    Four test functions (eight cases) in `tests/test_main.py`: the two
    names give the sentence on the error stream and code 1; four other
    names come out as they are; an import that fails inside
    `app.run()` is not swallowed; with no console the sentence lands in
    `cat.log`.
  - Checked by breaking: 8 breaks by the agent, each failed a test; two
    run again by the main agent (every import error caught, code 0).
  - Done: 656 tests pass (with W2i, W2k and W2l).

- [x] **W2k. The Windows cat says "I am here" with a file it keeps open** (done 2026-11-29, by agent `platform`; part of W2b)
  - Why: the launcher must know whether a cat is already there, and
    Windows gives it no good way to ask (see W2g).
  - Files: `deskcat/windows/app.py`, `tests/test_windows_app.py`.
  - Steps: `run()` opens `cat.lock` next to the save file before the
    window is shown and keeps it open until after the save, also when
    the main loop fails. It holds the process number as text, for a
    hint only. A lock that cannot be opened must not stop the cat.
  - Tests: with the fakes: the file is open during the main loop and
    closed after the save on every way out; a folder that cannot be
    written stops nothing.
  - Decided 2026-11-29, before it went out: `run()` becomes a thin
    wrapper that opens the lock, calls the body it has today (moved
    into a function of its own) and closes the lock in a `finally`, so
    the lock is let go after the save and after the window is gone on
    every way out. The file name is a constant, `LOCK = "cat.lock"`.
  - Done when: tests pass, each defence fails when switched off. On a
    PC: `del data\cat.lock` fails while the cat lives and works after.
  - Done: in `deskcat/windows/app.py`, `run()` is the wrapper, the old
    body is `_stay(path, clock, stop)`, `_here(folder)` makes the folder
    and opens the lock (the open file, or None), `_leave(lock)` closes
    it and then tries to delete it. Ten tests with a `locks` fixture:
    the lock is held from before the window is made until after the
    save and the destroy on all four ways out (a normal end, "could not
    start", an error of the app's own, a main loop that fails); the
    folder is made; a leftover lock is no trouble; a lock that cannot
    be opened, a disk too full for the number, a close that fails and
    a delete that fails all stop nothing.
  - Checked by breaking: 11 breaks by the agent in a scratch copy, each
    failed a test; three run again by the main agent (lock let go
    before the cat, no `finally`, open error not caught).
  - Not checked, needs a PC: that Windows refuses `del` on the open
    file. The whole design rests on it.

- [x] **W2l. The Windows cat goes, with a save, when asked by a file** (done 2026-11-29, by agent `platform`; part of W2b; after W2k, same file)
  - Why: with no console there is no Ctrl-C, and a plain `taskkill` is
    not sure to reach the window (see W2g). The launcher needs a sure
    way to put the cat away that saves.
  - Files: `deskcat/windows/app.py`, `tests/test_windows_app.py`.
  - Steps: the once-a-second look (`watch`) also looks for `cat.stop`
    next to the save file; found, it is deleted and the main loop ends
    (the save follows, as on every way out). A stale one is deleted at
    the start and does not end the cat.
  - Tests: with the fakes: the file ends the cat within a second, one
    save, code 0, the file is gone; a stale file at the start does not.
  - Decided 2026-11-29, before it went out: the name is a constant,
    `STOP = "cat.stop"`. `watch` looks for it first, before the work
    area. A stale one that cannot be deleted at the start means the cat
    does not start (one plain sentence, code 1): started anyway it
    would leave again within a second, every time, with no reason
    given.
  - Done when: tests pass, each defence fails when switched off.
  - Done: `STOP = "cat.stop"`, `_cleared(stop)` and the look at the top
    of `watch` in `deskcat/windows/app.py`. Four tests: the file ends
    the cat at the next look with one save, code 0 and the file gone,
    before the work area is asked; one that cannot be deleted still
    ends the cat; one left from before is gone before the window is
    made and the cat stays; one left from before that cannot be deleted
    gives "The cat could not start: ... is left from before and could
    not be deleted.", code 1 and no window.
  - Two choices of the agent, kept: the old stop file is cleared before
    the lock is opened (a stop written by someone who has seen the lock
    is then never taken for an old one); "cannot be deleted" means
    "still there after trying" (a delete also fails where there is no
    file at all).
  - Checked by breaking: 13 breaks by the agent, each failed a test;
    three run again by the main agent (the file does not end the cat,
    an old one never refuses, an old one is not deleted).
  - Found, now item W2q: a second cat started by hand deletes a stop
    file meant for the first.
  - Done: 656 tests pass (with W2i, W2j and W2k).

- [x] **W2m. The Windows launcher starts the cat on its own** (done 2026-11-29, by agent `platform`; part of W2b; needs W2i)
  - Why: `run_cat.bat` starts the cat with `python.exe` and waits, so a
    console window stays open for as long as the cat lives.
  - Files: `run_cat.bat`, `tests/test_launcher.py`.
  - Steps: check that `.venv\Scripts\pythonw.exe` exists (a plain
    sentence if not), then `start "" ".venv\Scripts\pythonw.exe" -m deskcat`,
    two lines saying the cat is on the desktop and the window closes by
    itself, a short wait, `exit /b 0`. The rule "it never closes without
    waiting for a key" becomes: every `exit /b 1` comes after `pause`.
  - Tests: text only: the `start` line; no bare `python.exe -m deskcat`
    left; every `exit /b 1` after a `pause`; the rules of today.
  - Decided 2026-11-29, before it went out: the missing-`pythonw` check
    jumps to a label of its own, `:nopythonw`. The short wait is `ping
    -n 6 127.0.0.1 >nul` (about five seconds; `timeout` fails when the
    window has no keyboard). `start` gives no exit code, so the check
    "the cat stopped with an error" goes, and its label with it if
    nothing jumps there any more; saying why a cat did not start is
    item W2n.
  - Done when: tests pass. On a PC: no console window stays, and the cat
    outlives it.
  - Done: under `:run`, after the path lines: the `pythonw.exe` check,
    `start "" ".venv\Scripts\pythonw.exe" -m deskcat`, "The cat is on
    the desktop." and "This window closes by itself in a few seconds.",
    the `ping` wait, `exit /b 0`. Gone: the `python.exe -m deskcat`
    line, its exit-code check, the `pause` on the good path and
    `:failed`. New label `:nopythonw`: "The file
    .venv\Scripts\pythonw.exe is missing, so delete the folder .venv
    and start this again."
  - Tests: one new
    (`test_windows_launcher_starts_the_cat_on_its_own_with_no_console_and_closes_by_itself`),
    three changed to the new truth: "works from its own folder" names
    the `start` line; "never closes without waiting" holds that every
    `exit /b 1` follows a `pause` and the one other exit is `exit /b 0`
    right after the wait; "sees a crash with a negative exit code" lost
    its two lines on the cat's exit code (there is none any more) and
    keeps its checks on the form of every check and on `( )` blocks.
  - Checked by breaking: 18 breaks by the agent, each failed a test;
    four run again by the main agent (`python.exe` and waiting, a
    `pause` on the good path, `pythonw` not looked for, an error exit
    without a `pause`).
  - Not checked, needs a PC: that `start ""` finds `pythonw.exe` by its
    relative path, that the cat outlives the closed window, that the
    wait is about five seconds.
  - Until W2n: a cat that cannot start says nothing in the launcher
    window; the reason is in `data\cat.log`.
  - Done: 658 tests pass (with W2h).

- [x] **W2n. Windows: the launcher waits for the cat it started and says so when none came** (done 2026-11-29, by agent `platform`; part of W2b; needs W2k and W2m. Cut in two on 2026-11-29 before it went out, a little too big for one go: showing the end of the log is item W2z)
  - Why: a cat that cannot start ends at once and without a word, and
    the launcher says "The cat is on the desktop." all the same.
  - Files: `run_cat.bat`, `tests/test_launcher.py`.
  - Steps: after the `start` line, a counted loop that waits a second
    and asks whether a cat holds `data\cat.lock`. Held: the two good
    sentences, the five seconds, code 0, as today. Never held: "The cat
    could not start.", a key, code 1. The log is not shown yet (W2z).
  - Decided 2026-11-29, before it went out:
    - After the `start` line: `echo Starting the cat...`, `set
      "TRIES=0"`, and the script runs on into a new label `:starting`.
    - Under `:starting`, in this order: `ping -n 2 127.0.0.1 >nul`;
      `if exist "data\cat.lock" del "data\cat.lock" >nul 2>nul`; `if
      exist "data\cat.lock" goto :started`; `set /a TRIES+=1`; `if not
      "%TRIES%"=="10" goto :starting`; `echo The cat could not start.`;
      `goto :stop`.
    - `:started`, a label of its own right after: `echo The cat is on
      the desktop.`; `echo This window closes by itself in a few
      seconds.`; `ping -n 6 127.0.0.1 >nul`; `exit /b 0` (today's
      lines, moved under the label). `:already` follows it.
    - A loop and not one fixed wait: a quick PC hears "on the desktop"
      after a second, a slow one is given ten before "could not
      start". Ten tries as in `:waiting`, and the same name `TRIES`,
      set to 0 before each loop.
    - "Still there after the delete" is the cat: a lock left by a cat
      that broke is deleted by the look and never counts. A cat that
      breaks before or right after it took the lock has let it go by
      the first look (its own `finally`), so it is not taken for a cat.
    - The good sentences come only after the lock was seen, so "The
      cat is on the desktop." is no longer said for a cat that never
      came. "Starting the cat..." fills the wait.
    - Known and left: a cat that breaks later than the look that saw
      it is not noticed (as on macOS after its two seconds); a cat
      that runs without a lock (W2x) gets "could not start" although
      it is there.
    - Pins that change on purpose: the good start's exact lines after
      `start`, "the lock is named in four commands" (now six), "two
      `ping -n 6` ways out" (still two, one now under `:started`), and
      the lines that name `TRIES`.
    - No `( )` block, no `errorlevel`, CRLF.
  - Tests: text only: nothing but words and the count's start between
    `start` and `:starting`; the wait before the look, delete then
    look; the count raised by one line and the only jump back is its
    `if`; "could not start" leaves through `:stop`; `:started` is
    reached by its jump alone and holds exactly its four lines; no
    second cat is started anywhere.
  - Done when: tests pass, each new line fails a test when taken out
    or moved. On a PC: a good start says "on the desktop" within a
    second or two; a broken cat gets "could not start" after about ten.
  - Done: as decided. `run_cat.bat` (164 lines, all CRLF): after
    `start` come `echo Starting the cat...` and `set "TRIES=0"`, then
    the new `:starting` (seven lines) and the new `:started` with the
    four good-start lines; the `rem` on `timeout` stays above its
    `ping -n 6`. The lock lines before `start`, `:already`, `:waiting`
    and `:gone` are untouched. In `tests/test_launcher.py`: five
    constants and one new test
    (`test_windows_launcher_waits_for_the_cat_it_started_and_says_so_when_none_came`).
    Four older pins changed on purpose: the exact lines after `start`
    and under `:started`, the lock named in six commands, the two
    `ping -n 6` ways out as the ends of `:started` and `:gone`, and the
    `TRIES` lines of both loops.
  - Checked by breaking: 69 breaks by the agent in a scratch copy, each
    failed a test; six run again by the main agent (the count not set
    to 0, never raised, the look turned round, "on the desktop" said
    before the lock was seen, "could not start" leaving through
    `:started`, the look without its delete).
  - For W2z: the pins hold `echo The cat could not start.` and
    `goto :stop` as the last two commands under `:starting`; its
    sentence and its Python line change them on purpose.
  - Not checked, needs a PC: everything cmd.exe does with these lines.
    Lines 20 and 21 added to the list of W3k.
  - Done: 702 tests pass (with W2q). W2b stays open until W2z is done.

- [x] **W2z. Windows: the launcher shows the end of the cat's log when it could not start** (done 2026-11-29, by agent `platform`; second part of W2n, cut off 2026-11-29; part of W2b; needs W2n; same file)
  - Why: "The cat could not start." says nothing about why; the reason
    is in `data\cat.log`.
  - Files: `run_cat.bat`, `tests/test_launcher.py`.
  - Steps: before the sentence, show the last 15 lines of
    `data\cat.log` with a one-line `".venv\Scripts\python.exe" -c`,
    and let the sentence say that the lines above are the end of
    `data\cat.log` in this folder, as on macOS.
  - Decided 2026-11-29, before it went out:
    - Under `:starting`, in the place of `echo The cat could not
      start.` and before `goto :stop`, three lines: `echo.`; the
      Python line; `echo The cat could not start. The lines above are
      the end of data\cat.log in this folder.` (the macOS sentence
      with a backslash).
    - The Python line is `".venv\Scripts\python.exe" -c "..."` with
      this code between the quotes: `import pathlib, sys;
      sys.stdout.reconfigure(errors='replace'); p =
      pathlib.Path('data/cat.log'); print(*(p.read_text(encoding='utf-8',
      errors='replace').splitlines()[-15:] if p.is_file() else ['The
      cat wrote no log.']), sep='\n')`.
    - Why this shape: only single quotes inside (a double quote would
      end the argument for cmd.exe) and no percent sign (cmd.exe reads
      it everywhere in a batch file). A forward slash in the path:
      Python on Windows takes it, and a backslash in a Python string
      is the start of an escape. No `try`: a line of statements split
      by `;` cannot hold one, so the missing file is asked for with
      `is_file()`.
    - It must never show an error of its own: a log that is missing
      gives one plain line, bytes that are not UTF-8 and letters the
      window cannot show are replaced, not raised. The cat writes its
      log as UTF-8 (`deskcat/__main__.py`), so that is how it is read.
    - `python.exe` and not `pythonw.exe`: this one must print into the
      launcher's window. No `if exist` round it and no `errorlevel`
      after it: whatever it does, the sentence and the key follow.
    - The log is added to at each start, so the lines shown may end
      with an older start's when this cat wrote nothing; the
      "--- started ..." lines say which is which. Left as it is.
  - Tests: text for the order (the three lines are the last before
    `goto :stop` under `:starting`; the code holds no double quote and
    no percent sign; exactly one line runs `python.exe -c`). And the
    code is taken out of the `.bat` by the test and run for real with
    the suite's own Python in a `tmp_path` folder: a log of 40 lines
    gives its last 15 in order, one of 3 lines gives all 3, none at
    all gives the one plain line, one with bytes that are not UTF-8
    gives no error; each time exit code 0 and nothing on stderr.
  - Done when: tests pass, and W2b is ticked. On a PC: a broken cat
    shows its reason.
  - Done: as decided. `run_cat.bat` (173 lines, all CRLF): under
    `:starting`, after the count's `if`: seven `rem` lines, `echo.`,
    the `python.exe -c` line with the code as decided, the long
    sentence, `goto :stop`. Nothing else touched. In
    `tests/test_launcher.py`: `WINDOWS_NOT_STARTED` is the long
    sentence (held equal to the macOS one but for the slash), new
    `LOG_CODE`, `LOG_SHOWN` and a helper `log_code(lines)` that takes
    the code out of the one `python.exe -c` line; one new text test;
    one new test that runs the code for real with the suite's own
    Python in `tmp_path`, five cases: 40 lines, 3 lines, no log, bytes
    that are not UTF-8, and a letter the window cannot show (an ASCII
    window faked with `PYTHONIOENCODING`; this is what catches the
    `stdout` line being dropped). The pin on the last commands under
    `:starting` changed on purpose.
  - Checked by breaking: 46 breaks by the agent in a scratch copy, each
    failed a test; seven run again by the main agent (15 into 14, the
    first 15 lines, the missing log not asked for, bad bytes raising,
    `pythonw.exe`, the sentence before the log, the `stdout` line
    dropped).
  - Known and left: `encoding='utf-8'` dropped from the read is held by
    the text pin only, since a Mac reads UTF-8 anyway.
  - Not checked, needs a PC: that cmd.exe hands the quoted code to
    Python unchanged, the `\n` included. Line 21 of the list of W3k
    rewritten.
  - Done: 708 tests pass (with W2w). W2b is ticked with this.

- [x] **W2o. A second double-click on Windows starts no second cat** (done 2026-11-29, by agent `platform`; part of W2b; needs W2k)
  - Why: two cats would share one save file.
  - Files: `run_cat.bat`, `tests/test_launcher.py`.
  - Steps: before the start: try to delete `data\cat.lock`; if it is
    still there, say the cat is already on the desktop and go to the
    question of W2p (until W2p exists: say so, `pause`, leave).
  - Decided 2026-11-29, before it went out:
    - The question sits in `:run`, after the `pythonw.exe` check and
      right before the `start` line, so nothing lies between asking
      and starting.
    - Two lines, no `( )` block and no `errorlevel` (`del` does not
      set it when it fails): `if exist "data\cat.lock" del
      "data\cat.lock" >nul 2>nul`, then `if exist "data\cat.lock"
      goto :already`. A lock left by a cat that died is deleted by
      the first line and the start goes on.
    - `:already` is a label of its own after the good start's
      `exit /b 0`: "The cat is already on the desktop.", `echo.`,
      `pause`, `exit /b 0`. Code 0: a cat that is there is no error.
      It does not go through `:stop` (that one ends with 1). W2p puts
      its question in the place of the `pause`.
  - Tests: text only: the delete and the `if exist` come before the
    `start` line, and lead to a label that exists.
  - Done when: tests pass. On a PC: a second double-click says the cat
    is already there and starts none.
  - Done: as decided. Two lines in `:run` of `run_cat.bat` right
    before the `start` line, with a `rem` saying why, and the label
    `:already` after the good start's `exit /b 0`. Two new tests in
    `tests/test_launcher.py` (asked right before the start, nothing
    but `rem` lines in between, the lock named in no other command;
    `:already` is exactly its four lines, starts no cat and cannot be
    fallen into). Two older pins changed on purpose: the `pythonw.exe`
    check is now held "between `:run` and `start`" (the new test holds
    the exact order), and "never closes without waiting" now knows two
    ways out with code 0, the `ping` wait and the `pause`. CRLF on all
    102 lines.
  - Checked by breaking: 36 breaks for this item and 7 older ones run
    again by the agent, each failed a test; three run again by the
    main agent (the lock never looked at, looked at before the delete,
    `:already` ending with 1).
  - For W2q: two double-clicks close together can still start two
    cats; the second launcher looks before the first cat has made its
    lock. Only the cat's own check at the start closes that.
  - Not checked, needs a PC: that `del` fails on the lock a running cat
    holds and shows no error, that a lock left by a dead cat is
    deleted and the cat starts, that a first run with no `data` folder
    goes straight on.
  - Done: 697 tests pass (with W2t).

- [x] **W2p. Windows: asking "put the cat away?" and telling the cat** (done 2026-11-29, by agent `platform`; part of W2b; needs W2l and W2o. Cut in two on 2026-11-29 before it went out, a little too big for one go: the wait and the two closing sentences are item W2y)
  - Why: with no console and no tray icon yet, the launcher is the way
    to put the cat away until W3 brings the menu's Quit.
  - Files: `run_cat.bat`, `tests/test_launcher.py`.
  - Steps: under `:already`, in the place of the `pause`: ask with
    `set /p` (S and Enter), the answer emptied first; on S write
    `data\cat.stop` and say the cat was asked to go; any other answer
    leaves the cat there and closes the window. No waiting loop yet.
  - Decided 2026-11-29, before it went out:
    - The lines under `:already`, in this order: the sentence "The cat
      is already on the desktop."; `set "ANSWER="`; `set /p "ANSWER=Type
      S and press Enter to put the cat away, or press Enter alone to
      leave it there: "`; `if not defined ANSWER exit /b 0`; `set
      "ANSWER=%ANSWER:"=%"`; `if /i not "%ANSWER%"=="S" exit /b 0`;
      `type nul > "data\cat.stop"`; `echo The cat was asked to go
      away.`; `echo.`; `pause`; `exit /b 0`.
    - Emptied first: `set /p` leaves the variable as it was when Enter
      alone is pressed, and one left over in the window's environment
      would be taken for an answer.
    - `if not defined` before the line that takes the quote marks out:
      on a name that is not set that line gives back its own text (as
      with `PYTHONPATH` in `:run`). The quote marks go because one in
      the answer would break the `if` line that compares it.
    - An answer that is not S closes the window at once with code 0 and
      no `pause`: the owner has just answered, there is nothing left to
      read. The pin "never closes without waiting" is widened for these
      two lines on purpose. A window with no keyboard gets no answer
      and so leaves the cat alone.
    - After S: one sentence and a `pause`, code 0, until W2y puts its
      wait in their place. The stop file is the same `type nul >` the
      setup mark uses, and it is written nowhere else. A stop file
      written for a cat that died in between is cleared by the next
      cat's own start (W2l).
    - No `( )` block, no `errorlevel`, CRLF, as everywhere in the file.
  - Tests: text only: the answer is emptied right before it is asked;
    the "not set" line comes before the quote marks are taken out, and
    that before the compare; the stop file is written only after the
    compare and nowhere else in the file; no cat is started under
    `:already`; the words on screen hold nothing that means something
    to cmd.exe.
  - Done when: tests pass, each new line fails a test when taken out
    or moved. On a PC (goes into the list of W3k): S and Enter puts the
    cat away within about a second; Enter alone leaves it.
  - Done: as decided. The eleven lines under `:already` of
    `run_cat.bat`, with three short groups of `rem` lines saying why;
    CRLF on all 119 lines; the two lock lines in `:run` untouched. In
    `tests/test_launcher.py`: nine constants, a helper
    `under_already(lines)`, one new test (the answer is emptied right
    before it is asked; "not set", quote marks out and the compare
    stand in that order next to each other; nothing but `rem` between
    the compare and the stop file; the stop file is named in no other
    command; no word on screen and no `rem` there holds a character
    cmd.exe reads). Two older pins changed on purpose: the exact lines
    under `:already`, now also "no cat is started there", and "never
    closes without waiting", which knows the two answer lines as ways
    out with no wait, each exactly once and both above the `pause`.
  - Checked by breaking: 36 breaks by the agent in a scratch copy, each
    failed a test; four run again by the main agent (the answer not
    emptied, the stop file written before the compare, the S path
    leaving with no wait, the quote marks left in).
  - Not checked, needs a PC: everything cmd.exe does with these lines.
    Two lines added to the list of W3k (17 and 18).
  - Done: 698 tests pass (with W2u).

- [x] **W2y. Windows: the launcher waits for the cat to go and says what happened** (done 2026-11-29, by agent `platform`; second part of W2p, cut off 2026-11-29; part of W2b; needs W2p; same file as W2n, one at a time)
  - Why: after S the launcher only says the cat was asked to go. As on
    macOS it should wait and then say "The cat was put away" or "The cat
    did not go away".
  - Files: `run_cat.bat`, `tests/test_launcher.py`.
  - Steps: in the place of W2p's sentence and `pause`: a `goto` loop
    with a count that waits a second (`ping -n 2`), tries to delete
    `data\cat.lock` and asks whether it is still there, a few times;
    then "The cat was put away. Double-click this file again to bring
    it back." (code 0) or "The cat did not go away. Start this again
    and answer S once more." (through `:stop`, code 1).
  - Decided 2026-11-29, before it went out:
    - W2p's sentence "The cat was asked to go away." stays; its
      `echo.`, `pause`, `exit /b 0` go. After the sentence: `set
      "TRIES=0"`, and the script runs on into a new label `:waiting`.
    - Under `:waiting`, in this order: `ping -n 2 127.0.0.1 >nul`
      (about one second; the cat looks for the stop file once a
      second, so the wait comes before the first look); `if exist
      "data\cat.lock" del "data\cat.lock" >nul 2>nul`; `if not exist
      "data\cat.lock" goto :gone`; `set /a TRIES+=1`; `if not
      "%TRIES%"=="10" goto :waiting`; `echo The cat did not go away.
      Start this again and answer S once more.`; `goto :stop`.
    - Ten tries, about ten seconds (macOS waits five): the cat needs
      up to a second to see the file, then saves, and a PC may be slow.
    - `:gone`, a label of its own: `echo The cat was put away.
      Double-click this file again to bring it back.`; `echo This
      window closes by itself in a few seconds.`; `ping -n 6 127.0.0.1
      >nul`; `exit /b 0`. As after a good start: nothing is left for
      the owner to do, so no key is asked for.
    - "Did not go away" leaves through `:stop` (a key, code 1, as on
      macOS). The stop file is left where it is: the owner asked for
      the cat to go, a cat that is only busy (a name window open)
      still goes when it looks, and one left by a cat that died is
      cleared by the next cat's start (W2l).
    - The same two lock lines as in `:run`, delete then look: a lock
      left by a cat that ended without deleting it counts as "gone".
      The pin "the lock is named in two commands only" is widened on
      purpose to these four.
    - No `( )` block, no `errorlevel`, CRLF; the count is an `if` on
      `"%TRIES%"`, read line by line.
  - Tests: text only: the count is set to 0 above `:waiting` and
    raised by one line inside the loop; the one jump back to
    `:waiting` is the count's `if`, so the loop ends; the wait stands
    inside the loop before the look; the lock is deleted and looked
    for in that order; both sentences are there, each with its way out
    and its exit code; no cat is started in either label.
  - Done when: tests pass, and W2b is ticked once W2n is done too. On
    a PC: S puts the cat away within the wait, and the next start
    brings it back where it was.
  - Done: as decided. `run_cat.bat` (143 lines, all CRLF): `:already`
    ends with its sentence and `set "TRIES=0"` and runs on into the
    new `:waiting` (seven lines); new `:gone` (four lines); short
    `rem` lines for the reasons. In `tests/test_launcher.py`: nine
    constants, `under_already` replaced by `lines_under(lines, label)`
    and `commands_under(lines, label)`, one new test
    (`test_windows_launcher_waits_for_the_cat_to_go_and_says_what_happened`).
    Three older pins changed on purpose: the exact lines under
    `:already` plus "the next label is `:waiting`", the lock named in
    four commands, and "never closes without waiting" with two
    `ping -n 6` ways out with code 0.
  - Checked by breaking: 59 breaks by the agent in a scratch copy, each
    failed a test; six run again by the main agent (the count never
    raised, the count not set to 0, the look before the wait, `:gone`
    ending with 1, the look before the delete, "did not go" leaving
    through `:gone`).
  - For W2n: its wait and its look at the lock need three pins
    widened: "four lock commands", "two `ping -n 6` ways out" and the
    good start's exact lines.
  - Not checked, needs a PC: everything cmd.exe does with these lines.
    Line 18 of the list of W3k rewritten, line 19 added.
  - Done: 700 tests pass (with W2v). W2b stays open until W2n is done.

- [x] **W2q. A second cat started by hand leaves the first one alone** (done 2026-11-29, by agent `logic`; found by item W2l on 2026-11-29)
  - Why: `run()` in `deskcat/windows/app.py` deletes an old `cat.stop`
    first of all. A second cat started by hand (not by the launcher,
    which asks first) so deletes a stop file meant for the cat that is
    already there, and then two cats share one save file.
  - Files: `deskcat/windows/app.py`, `tests/test_windows_app.py`.
  - Steps: before anything else `run()` tries to delete `cat.lock`. If
    the file is still there after that, a cat holds it: say so in one
    plain sentence and return 0, with `cat.stop` not touched and no
    window made. Otherwise go on as today.
  - Tests: with a lock that will not be deleted (a fake `os.remove`),
    no window, code 0, the sentence, and a `cat.stop` that is still
    there; with a leftover lock that can be deleted the cat starts.
  - Done when: tests pass, each defence fails when switched off. On a
    PC: `.venv\Scripts\python -m deskcat` twice shows one cat.
  - Given to agent `logic` on 2026-11-29 (the owner's word; `logic` had
    no open item of its own, and `platform` is on the launcher).
  - Decided 2026-11-29, before it went out:
    - The question is `_cleared(folder / LOCK)`, the helper the stop
      file already has ("delete it; is it still there?"). No second
      helper; its parameter may get a wider name.
    - It is the first thing `run()` does after it knows the folder,
      before the old stop file is cleared: a stop file meant for the
      cat that is there must be left for that cat.
    - A cat is there: one plain sentence, a constant `ALREADY_HERE =
      "The cat is already on the desktop."` (the launcher's words),
      printed with a plain `print` as `NO_WINDOW_HERE` is in
      `deskcat/__main__.py`: no error, so not on `sys.stderr`, and
      under `pythonw` both go to `cat.log`. Then `return 0`.
    - Nothing else is touched on that way out: no `_here`, no `_leave`
      (the lock is the other cat's), no window, no save, no stop file.
    - Known and left: two cats started in the same instant can both
      find no lock and both open one. Only a lock that Windows gives
      to one program alone would close that; not asked for now.
    - The comment on the lock in `run()` is item W2w and is left as it
      is.
  - Done: as decided. `deskcat/windows/app.py`: the constant
    `ALREADY_HERE`; `run()` asks `_cleared(folder / LOCK)` first, with
    a comment saying why, prints the sentence and returns 0;
    `_cleared(file)` has a wider parameter name and docstring; the
    stop file's comment says "next" where it said "first of all", and
    the module's docstring has one clause more. `tests/test_windows_app.py`:
    one new test
    (`test_a_second_cat_says_that_one_is_there_and_touches_nothing_of_the_first`:
    code 0, the sentence on stdout and nothing on stderr, no Tk call,
    no save, no lock of its own, one try at the other's, lock and stop
    file left with their content). The leftover lock that can be
    deleted was held already by the "leftover one was no trouble"
    test.
  - Changed on purpose: one case of
    `test_a_lock_that_cannot_be_opened_stops_nothing`. "A folder where
    the lock should be" now reads as a cat's lock, so the case is a
    fake `open` that refuses (`refused`) instead.
  - Checked by breaking, in a scratch copy: nine breaks by the agent,
    each failed a test; four run again by the main agent (the question
    taken out, asked after the stop file is cleared, "exists" without
    the delete, code 1).
  - Known and left: a folder named `cat.lock`, or a lock file that
    cannot be deleted for another reason, reads as "a cat is there" on
    every start and nothing starts. The launcher reads it the same
    way. Nobody makes such a thing by accident; no item.
  - Not checked, needs a PC: `python -m deskcat` twice, and that the
    sentence reaches `cat.log` under `pythonw`. Line 22 added to the
    list of W3k.
  - Done: 702 tests pass (with W2n).

- [x] **W2r. Review of the lock file and the stop file** (done 2026-11-29, by agent `logic`, read only; asked by the owner 2026-11-29)
  - Why: W2k and W2l were written by `platform` and checked only by the
    main agent. A second reader who did not write them looks for what
    both missed.
  - Files: none changed. Read: `deskcat/windows/app.py`,
    `tests/test_windows_app.py`.
  - Steps: read both; try breaks in a scratch copy under `.venv/tmp`
    (deleted after); for each finding say where, how it was shown and
    how big the fix is. Item W2q is known already.
  - Done when: the findings are in the walkthrough, each one re-run by
    the main agent, and each accepted one is a new small item here.
  - Done: no fault in the code. 46 breaks in a scratch copy, 40 failed
    a test; the 6 that passed are four gaps in the tests (items W2s to
    W2v, each run again by the main agent: all tests pass with the
    break in). Two more by reading: a comment that says more than is
    true (W2w) and a lock that cannot be had says nothing (W2x). One
    note for the PC list of W3 (W3k): the stop file is answered late
    while a name window is open. Table in walkthrough section 36.

- [x] **W2s. Test: the lock is closed before it is deleted** (done 2026-11-29, by agent `logic`; found by item W2r)
  - Why: with the two steps of `_leave` in `deskcat/windows/app.py`
    swapped every test passes, and on Windows the delete of an open
    file fails: a `cat.lock` would be left after every run.
  - Files: `tests/test_windows_app.py`.
  - Steps: in the `locks` fixture or a test of its own, note whether
    the file is closed at the moment the delete is asked for.
  - Tests: that one; it fails with the two steps swapped.
  - Done when: tests pass and the break-and-undo shows the failure.
  - Done: test file only. The `locks` fixture wraps `os.remove`: each
    time a kept lock's own file is to be deleted it notes whether the
    lock was closed by then (`lock.closed_at_delete`), and
    `let_go_last` wants `[True]`: deleted once, closed first. The
    eight tests that use `let_go_last` carry the check; no new test.
    `deskcat/windows/app.py` is unchanged.
  - Checked by breaking: with the two steps of `_leave` swapped 8 tests
    fail (run again by the main agent), and without the new check the
    same swap passes all 39 of the file. Five more breaks of `_leave`
    and one of the fixture by the agent, each failed a test.
  - For W2t to W2v: `test_a_lock_that_cannot_be_deleted_afterwards_...`
    puts its own `os.remove` over the fixture's, so the note is not
    taken in that one test.
  - Not checked, needs a PC: that Windows really refuses to delete the
    open `cat.lock`, and that none is left after a normal run.
  - Done: 693 tests pass (with W3f).

- [x] **W2t. Test: the lock is let go on Ctrl-C too** (done 2026-11-29, by agent `logic`; found by item W2r; after W2s, same file)
  - Why: the tests end the main loop with a `RuntimeError` only. A
    `run()` that lets the lock go for `Exception` and not for
    `KeyboardInterrupt` or `SystemExit` passes them all.
  - Files: `tests/test_windows_app.py`.
  - Steps: run the "main loop failed" test for `KeyboardInterrupt` as
    well (a second case of the same test).
  - Tests: that one; it fails with `finally` turned into
    `except Exception`.
  - Done when: tests pass and the break-and-undo shows the failure.
  - Done: test file only. The "main loop failed" lock test runs for
    three errors of the fake main loop: a `RuntimeError`, a
    `KeyboardInterrupt` and a `SystemExit`, and holds that the very
    error raised is the one that comes out. `deskcat/windows/app.py`
    is unchanged.
  - Checked by breaking: with `finally` in `run()` turned into
    `except Exception` the two new cases fail (run again by the main
    agent), and without them all 39 older tests pass. Six more breaks
    by the agent; two of them (the save, and the destroy, done for
    `Exception` only in `_stay`) passed every test before this item
    and fail now.
  - Left open, small: "saved exactly once" is held for a
    `RuntimeError` only, not for Ctrl-C.
  - Not checked, needs a PC: whether a real Ctrl-C ever arrives inside
    Tk's main loop (the app's handlers ask the loop to end first).
  - Done: 697 tests pass (with W2o).

- [x] **W2u. Test: the full disk is really met** (done 2026-11-29, by agent `logic`; found by item W2r; after W2t, same file)
  - Why: `test_a_disk_too_full_for_the_number_...` puts its fake in the
    place of the module's `open`. A lock opened another way never meets
    the fake, and the test passes with both defences off.
  - Files: `tests/test_windows_app.py`.
  - Steps: count how often the fake `full` is called and hold that it
    was (at least twice: the write and the close).
  - Tests: that one; it fails when the lock is opened as
    `(folder / LOCK).open(...)` with the write not guarded.
  - Done when: tests pass and the break-and-undo shows the failure.
  - Done: test file only. The fake `full` notes each call in a list
    `met`, with the last name in the fake Tk's list at that moment, and
    the test's last line wants `met == [[], ["lock.close"]]`: met
    twice and no more, once for the number before anything else, once
    inside the closing. No new test. `deskcat/windows/app.py` is
    unchanged.
  - Checked by breaking, in a scratch copy: with the lock opened as
    `(folder / LOCK).open(...)` the test now fails (`met == []`),
    alone, with the write not guarded (run again by the main agent)
    and with both defences off; the old test passed all three. With
    the module's `open` kept, each defence switched off alone failed
    the test before and fails it now.
  - Not checked, needs a PC: a disk that is really full. The count of
    two rests on this Python's `close()` asking for one `flush()`.
  - Done: 698 tests pass (with W2p).

- [x] **W2v. Test: a stop file in the cat's first second is obeyed** (done 2026-11-29, by agent `logic`; found by item W2r; after W2u, same file)
  - Why: `run()` clears an old stop file before the lock is opened so
    that a fresh one is never taken for an old one. No test writes one
    right after the start: a first look that deletes it and stays
    passes every test.
  - Files: `tests/test_windows_app.py`.
  - Steps: write `cat.stop` as the main loop begins; the cat ends at
    1000 ms with one save and code 0.
  - Tests: that one; it fails when the first look deletes the file
    without ending the cat.
  - Done when: tests pass and the break-and-undo shows the failure.
  - Done: test file only. One new test,
    `test_a_stop_file_in_the_cats_first_second_is_obeyed_and_not_taken_for_an_old_one`,
    right after its neighbour: `cat.stop` is written as the first line
    of the fake main loop's script; code 0, one save, the save's time
    is 12:00:01 to the millisecond, the ticks seen are 100 to 900 ms
    only, the stop file is gone and the lock is let go last.
    `deskcat/windows/app.py` is unchanged.
  - Checked by breaking, in a scratch copy: with a first look that
    deletes the file and stays, the new test fails (run again by the
    main agent) and without it every older test passes as long as the
    delete works. Three more first-look breaks by the agent fail it
    too. Two breaks of where `run()` clears the old stop file pass it
    and are caught by older tests.
  - Not checked, needs a PC: a real stop file on Windows.
  - Done: 700 tests pass (with W2y).

- [x] **W2w. The comment on the lock says one thing too many** (done 2026-11-29, by agent `logic`; `platform`'s by the list, given to `logic` as W2q was; found by item W2r)
  - Why: the comment in `run()` of `deskcat/windows/app.py` says the
    lock is held until the window is gone "whichever way out is taken".
    One way out does not come back: an error in a driver call ends in
    `Driver._fail`, which saves and ends the process at once. Windows
    then frees the file with the process (believed), and the file
    itself is left; the save is done before, so the launcher is right
    to read "lock free" as "saved".
  - Files: `deskcat/windows/app.py`.
  - Steps: say that in the comment. No code.
  - Tests: none; the suite still passes.
  - Done when: the comment says what the code does.
  - Decided 2026-11-29, before it went out: the comment keeps to what
    the code does and marks what is only believed. It also says who
    takes the leftover file away: the next cat's own first question
    (W2q) or the launcher's look, both delete a lock nobody holds. No
    line of code changes, the module docstring stays.
  - Done: the comment above `lock = _here(folder)` in `run()` of
    `deskcat/windows/app.py`, eight lines: held on every way out that
    comes back there; `Driver._fail` does not (saves, then ends the
    process at once); the file is then left and Windows frees it with
    the process (marked as believed); the save came first; the
    leftover file goes with the next cat's first question or the
    launcher's look. No code line changed (the main agent read the
    diff with the comment lines taken out).
  - Checked in the code by the agent: `_fail` prints, calls
    `loop.quit` (the save), then `os._exit(1)`; it is the only
    `os._exit` under `deskcat/`; every other way out of `_stay`
    returns or raises into the `finally` of `run()`.
  - Found, small, no item: "saved" means "tried to": `Loop.quit` does
    not raise when a save fails. A cat that is killed frees the lock
    with no save. Line 12 of the module docstring (from W2q) is 81
    letters wide; rewrapped with W2x, same file.
  - Done: 708 tests pass (with W2z).

- [x] **W2x. A cat that could not take its lock says so** (done 2026-11-29, by agent `logic`; `platform`'s by the list; found by item W2r; after W2w, same file)
  - Why: when `_here` gives None the cat runs, but the launcher sees no
    cat: a second double-click starts a second one and S is never
    offered. Nothing says why.
  - Decided 2026-11-29: one plain sentence on `sys.stderr` (under
    `pythonw` that is `cat.log`) and the cat still starts. Cheap, and
    the only trace such a case would leave.
  - Files: `deskcat/windows/app.py`, `tests/test_windows_app.py`.
  - Steps: in `run()`, when the lock is None, print the sentence.
  - Tests: the "cannot be opened" test also holds the sentence; with a
    lock, nothing is printed.
  - Done when: tests pass, the defence fails when switched off.
  - Note from item W2w (2026-11-29): rewrap line 12 of the module
    docstring with it (81 letters wide since W2q). Since W2n the
    launcher says "could not start" for such a cat; the sentence in
    the log is then what its window shows.
  - Given to agent `logic` on 2026-11-29 (the owner's word).
  - Decided 2026-11-29, before it went out:
    - A constant `NO_LOCK = "The cat could not make its lock file, so
      the launcher will not see this cat:"`, printed in `run()` right
      after `_here(folder)` gave None, followed by the lock's path:
      `print(f"{NO_LOCK} {folder / LOCK}", file=sys.stderr)`. On
      `sys.stderr`: something is wrong, though the cat goes on.
    - Said in `run()` and not inside `_here`: `_here` only answers
      "lock or None", the saying is the app's.
    - The cat starts all the same and ends with its usual code; the
      sentence is said once.
    - The docstring's line 12 is rewrapped; no other words change.
  - Done: as decided. `deskcat/windows/app.py`: the constant `NO_LOCK`
    with its comment; in `run()`, right after `_here(folder)`, `if lock
    is None:` with the print on `sys.stderr`; the docstring rewrapped
    with the same words. `tests/test_windows_app.py`, no new test:
    `test_a_lock_that_cannot_be_opened_stops_nothing` (both cases)
    holds the sentence with the lock's path on stderr by the time the
    main loop begins, said once, nothing on stdout; the "held from
    before the window" test holds that a cat with its lock prints
    nothing on either stream.
  - Checked by breaking, in a scratch copy: eight breaks by the agent,
    each failed a test; three run again by the main agent (the print
    taken out, on stdout, said with a lock too).
  - Not checked, needs a PC: that `pythonw` puts the sentence into
    `cat.log`, where the launcher's "could not start" then shows it.
  - Done: 711 tests pass (with 13d).

- [x] **W3a. A list of what W3 needs** (done 2026-11-29, by agent `logic`, read only; asked by the owner 2026-11-29)
  - Why: W3 is too big for one go and must be cut up before any of it
    goes out. As for W2g: list first what the macOS side does, step by
    step, and what the Windows way of each step is.
  - Files: none changed. Read: `deskcat/macos/window.py`,
    `deskcat/macos/menu.py`, `deskcat/macos/app.py`,
    `deskcat/windows/window.py`, `deskcat/windows/app.py`,
    `deskcat/hand.py`, `deskcat/driver.py`, `deskcat/menu.py` and their
    tests.
  - Steps: the list, then a proposed cut of W3 into small items (why,
    files, steps, tests), which of them share a file, and what only a
    PC can show. Every Windows fact is from memory (no lookups), with
    how sure.
  - Done when: W3 is cut into small items here.
  - Done: 25 steps of the macOS side with the Windows way of each and
    how sure (walkthrough section 36), a cut into W3b to W3k (below,
    after W3) and a 15-line list for the PC (in W3k). Every Windows
    fact is from memory, none was looked up or run.

- [ ] **W3. Windows drag, click and menu** (split 2026-11-29 into W3b to W3o, after the list of item W3a: too big for one go; W3p and W3q were cut off W3h later the same day. Ticked with W3k; the notes here hold for all the parts)
  - Why: spec section 5, v1 part, on Windows.
  - Files: `deskcat/windows/window.py`, `deskcat/windows/menu.py`,
    `tests/test_windows_window.py`, `tests/test_windows_menu.py`.
  - Steps: bind left press, move and release to `pick_up`, follow and `drop`,
    a press without movement to `poke`; right click opens a `tkinter` menu
    with the same items as item 13 (built from `deskcat/menu.py`, see 13a). No tray icon in v1 (tkinter has none);
    the right-click menu is the way in. Check whether clicking the cat takes
    typing away from the app in front; if it does, set the no-activate window
    style through `ctypes`.
  - Note from item 12: the rules are already written in `deskcat/hand.py`;
    reuse `Hand`. Turn Tk's pointer position into x to the right and y
    above the ground, add `set_hand(hand)` to the Windows `CatWindow`,
    and empty `WAITING_FOR_W3` in `tests/test_windows_window.py` (that
    test fails while it lists a name the Windows window has). Hand over the same wrapper as 11b.
  - Note from items W2a and 13b: the wrapper is now the shared `Driver`
    (`deskcat/driver.py`); hand it to `set_hand`. Build the Tk menu from
    `driver.entries` each time it opens and send `entry.key` to
    `driver.choose`. Add `set_hand` and `set_menu` to the Windows window
    and empty `WAITING_FOR_W3` (it lists both). The name window should
    use `store.clean_name` itself to ask again for a refused name, as
    the macOS one does.
  - Notes from item W2: the `ask_name` in `run()` of
    `deskcat/windows/app.py` gives None for now; hand in the real name
    window there. Anything bound on the root that is not a driver method
    needs the `own` wrapper of that file. Check on a PC whether the cat
    keeps moving while the Tk menu is open (Tk's `after` may wait until
    the menu closes; the loop plays a gap of over 2 seconds as one step,
    so nothing breaks).
  - Tests: fake events call `pick_up`, `drop` and `poke`; the menu holds the
    expected items in order with Feed and Play disabled; Quit saves then stops.
  - Done when: tests pass and it works by hand on a Windows PC.
  - Decided 2026-11-29 (from item W3a; reasons in walkthrough section
    36), for all the parts below:
    - The Windows `set_menu(menu)` takes anything that has
      `popup(x, y)`. Every Tk menu call lives in the new
      `deskcat/windows/menu.py`; the window file only calls `popup`. So
      the two files can be written at the same time.
    - The pointer comes from the event (`event.x_root`, `event.y_root`),
      not from asking the screen as on macOS: x is `x_root`, y is the
      work area's bottom minus `y_root` (`move_to` backwards).
    - The menu is filled just before it opens (there is one way in).
    - The name window is `simpledialog.askstring` with the root as its
      parent, so the Windows `ask_name(root, current)` takes the root
      and the app binds it in.
    - No tray icon in v1. The no-activate style (W3j) and handing the
      keyboard back (W3i) wait for the owner's look on a PC: both may
      not be needed, and the style may break the menu.
  - What will bite in the tests: `used_in_source()` in
    `tests/test_windows_window.py` takes every method call in
    `window.py` for a tkinter one (give it a set of plain names, as
    `PLAIN` in `tests/test_macos_app.py`); the fake tkinter has no
    `Menu` and no `simpledialog` (a new test file adds its own); the
    pinned root names in `tests/test_windows_app.py`;
    `test_nothing_asks_for_a_name_yet_...` goes when the name window
    is wired. This Mac's Python has no `_tkinter`: nothing imports the
    real one.
  - Note from item W3f (2026-11-29): `WAITING_FOR_W3` no longer
    exists; where the notes above speak of emptying it, that is done.
  - Shared files, never two at once: the window file and its test
    (W3b, W3l, W3c, W3n, W3f, W3j); the menu file and its test (W3d, W3m,
    W3e, W3o, W3i);
    the app file and its test (W3g, W3h, W2q, W2s to W2x).

- [x] **W3b. Windows: whether the pixel under the pointer is clear** (done 2026-11-29, by agent `platform`; part of W3; cut in two on 2026-11-29 before it went out: it held two sums, the second is W3l)
  - Why: a click on a see-through pixel of the cat's square is not a
    click on the cat. One of the two sums everything else rests on,
    alone, nothing bound.
  - Files: `deskcat/windows/window.py`, `tests/test_windows_window.py`.
  - Steps: a module function `_is_clear(rgba, size, scale, x, y)`. `x`
    and `y` are the event's place in the window in screen pixels, from
    the top-left, y downward (as Tk counts, so no flip as on macOS):
    column `x // scale`, row `y // scale`. Outside the picture, or no
    frame shown yet, counts as clear. Nothing calls it yet.
  - Tests: the first and the last screen pixel of one sprite pixel give
    that pixel's answer; a solid and a clear pixel side by side are
    told apart in x and in y (a swapped row and column fails); outside
    on all four sides and no frame are clear.
  - Done when: tests pass, each defence fails when switched off.
  - Done: `_is_clear(rgba, size, scale, x, y)` in
    `deskcat/windows/window.py`, after `_colour_rows`, as decided. It
    adds no method call, so the real-tkinter name check is untouched;
    nothing calls it, `CatWindow` and `WAITING_FOR_W3` are unchanged.
    Two tests: a 4x4 frame at scale 3 with one solid pixel off the
    diagonal, every place of the 12x12 window asked; outside on all
    four sides, None and an empty frame are clear.
  - Checked by breaking: 11 breaks by the agent in a scratch copy, each
    failed a test; three run again by the main agent (row and column
    swapped, no scale on y, every pixel solid).
  - Done: 666 tests pass (with W3d).

- [x] **W3l. Windows: where the pointer is, in the logic's coordinates** (done 2026-11-29, by agent `platform`; part of W3; split off W3b on 2026-11-29; after W3b, same file)
  - Why: the hand wants x to the right and y above the ground; Tk's
    event carries screen coordinates from the top-left.
  - Files: `deskcat/windows/window.py`, `tests/test_windows_window.py`.
  - Steps: a module function `_pointer(event)` giving
    `(event.x_root, work bottom - event.y_root)`, or None when Windows
    gives no work area (`OSError` from `_work_area`). Nothing calls it
    yet.
  - Tests: it is `move_to` backwards (a cat moved to a place and a
    pointer on its bottom-left corner agree); None with no work area,
    and nothing raised.
  - Done when: tests pass, each defence fails when switched off.
  - Done: `_pointer(event)` in `deskcat/windows/window.py`, after
    `_work_area`, as written. Two tests: a cat moved to two places
    under two work areas and a pointer on its corner agree (the work
    area is asked each time); None and nothing raised with no work
    area.
  - Checked by breaking: 11 breaks by the agent in a scratch copy, each
    failed a test; one run again by the main agent (y not flipped).
  - Not checked, needs a PC: that Tk's `x_root`, `y_root` and the work
    area count in the same pixels at 125% or 150% display scaling
    (line 4 of W3k's list; nothing here asks Windows for DPI
    awareness).
  - Done: 668 tests pass.

- [x] **W3c. Windows: `set_hand`, a left press on the cat reaches the hand** (done 2026-11-29, by agent `platform`; part of W3; needs W3b and W3l, same file; cut in two on 2026-11-29 before it went out: the press is this item, move and release are W3n)
  - Why: drag, drop and poke, as item 12 on macOS. The press is the
    one of the three that looks at the pixel.
  - Files: `deskcat/windows/window.py`, `tests/test_windows_window.py`.
  - Decided 2026-11-29, before it went out:
    - `set_hand(self, hand)` only keeps the hand (`self._hand`, None at
      the start), as the macOS one does; its arguments are spelt as on
      macOS, the twin test compares them.
    - The label is bound once, in `__init__`
      (`self._label.bind("<ButtonPress-1>", self._press)`), not in
      `set_hand`: handing a hand in twice must not bind twice, and None
      stops it without unbinding.
    - `_press(event)`: nothing with no hand or on a clear pixel
      (`_is_clear` with `event.x`, `event.y`: the label fills the
      window, so the event's place in the label is its place in the
      picture); else `_pointer(event)`, and `hand.press(*spot)` when
      that is not None. No `try` around the hand: the app hands in the
      driver, whose methods let no error out (as on macOS).
    - `WAITING_FOR_W3` becomes `{"set_menu"}` and the sorted list of
      that test gains `set_hand`.
    - `used_in_source` gets a set of plain owners (`self._hand`), not
      asked of the real tkinter, and the test says that every listed
      one is really used (as `PLAIN` in `tests/test_macos_app.py`);
      `bind` is asked of the real tkinter like the rest.
  - Steps: as decided; no move and no release yet (W3n).
  - Tests: a fake press through the bound callback reaches a fake hand
    in the logic's coordinates; a clear pixel, a None hand and no work
    area pass nothing on and raise nothing; a hand handed in twice is
    pressed once; one binding per window.
  - Done when: tests pass, each defence fails when switched off.
  - Done: as decided. `set_hand(self, hand)`, `_press(event)`, one
    `bind` in `__init__`. In the test file: `WAITING_FOR_W3` is
    `{"set_menu"}`; `used_in_source(source, plain)` gives back the
    plain owners it met, `PLAIN = {"self._hand"}`, and a call on
    anything not listed is asked of the real tkinter. Five new tests
    (a press on the cat, beside it or with no work area, before any
    hand or frame and after None, bound once, the plain names).
  - Checked by breaking: 28 breaks in the source and 6 in the test
    file by the agent, each failed a test; two run again by the main
    agent (the pixel not looked at, no check for a pointer that is
    None).
  - For W3n: the words of `set_hand` already name move and release, as
    on macOS; only the press is passed on until then.
  - Not checked, needs a PC: that a press reaches a borderless window
    on top at all, and that the label's `event.x`, `event.y` start at
    the picture's top-left corner.
  - Done: 683 tests pass (with W3m and W3e).

- [x] **W3n. Windows: move and release reach the hand** (done 2026-11-29, by agent `platform`; part of W3; split off W3c on 2026-11-29; after W3c, same file)
  - Why: without them a press is never followed by a drag, a drop or a
    poke.
  - Files: `deskcat/windows/window.py`, `tests/test_windows_window.py`.
  - Steps: bind `<B1-Motion>` and `<ButtonRelease-1>` on the label in
    `__init__`, next to the press; `_move(event)` and
    `_release(event)` pass `_pointer(event)` to `hand.move` and
    `hand.release` anywhere, clear pixel or not (the pointer leaves
    the cat during a drag; the hand itself ignores a move or a release
    without a press); nothing with no hand or no work area.
  - Tests: fake events through the bound callbacks reach a fake hand in
    the logic's coordinates, also over a clear pixel and outside the
    window; a None hand and no work area pass nothing on and raise
    nothing; with the real `Hand`, press, move and release drag a fake
    cat and press and release poke it.
  - Done when: tests pass, each defence fails when switched off.
  - Done: two more bindings on the label in `__init__`, `_move(event)`
    and `_release(event)`, as written. Three new tests (wherever the
    pointer is; no hand or no work area; the real `Hand` with the
    `FakeCat` of `tests/test_hand.py` is dragged, dropped and poked).
    The binding test now holds exactly the three bindings in order,
    none on the root.
  - Checked by breaking: 40 breaks in the source and 2 in the test file
    by the agent, each failed a test; two run again by the main agent
    (release not bound, a move sent as a release).
  - Not checked, needs a PC: that Tk keeps sending the move and the
    release to the label once the pointer has left the small window
    in a fast drag (line 3 of W3k's list; the drag rests on it).
  - Done: 689 tests pass (with W3o).

- [x] **W3d. Windows: `CatMenu`, the menu built from the driver's entries** (done 2026-11-29, by agent `logic`; part of W3; cut in two on 2026-11-29 before it went out: building the menu is this item, showing it is W3m)
  - Why: the right-click menu of item 13, in tkinter.
  - Files: `deskcat/windows/menu.py` (new), `tests/test_windows_menu.py`
    (new).
  - Steps: `CatMenu(driver, root)` holds `self.menu`, a
    `tkinter.Menu(root, tearoff=0)` (without `tearoff=0` a dashed line
    is the first item), and fills it once. `fill()` reads all of
    `driver.entries` first (the only part that can fail), then empties
    the menu (`delete(0, "end")`) and adds one command per entry:
    `label` the entry's title, `state` `"normal"` or `"disabled"`, a
    command that sends that entry's own key to `driver.choose`. No
    `popup` yet.
  - Tests: with a fake `Menu` of the test file's own (the fake tkinter
    of `tests/test_windows_window.py` has none), no real tkinter
    loaded: the entries in order, Feed and Play disabled; filled again
    it holds each entry once; the first item sends its own key (not
    the last one's); entries that raise leave the menu as it was; every
    tkinter class and method the file uses exists in the real tkinter
    (asked the way `tests/test_windows_window.py` asks: from the
    source when this Python has no `_tkinter`); the logic boundary
    test still passes.
  - Done when: tests pass, each defence fails when switched off.
  - Done: `deskcat/windows/menu.py` with `CatMenu(driver, root)`,
    `.menu` and `fill()`, as decided. Each command is
    `functools.partial(driver.choose, entry.key)`, so the key is held
    when the item is made. "Read first" also covers taking each entry
    apart: a broken entry in the middle leaves the menu untouched.
    Six tests in the new `tests/test_windows_menu.py`, with a fake
    tkinter of its own and `loaded_menu()`; `missing_from_real_tkinter`
    is imported from `tests/test_windows_window.py`, as
    `tests/test_windows_app.py` does already.
  - For W3m and W3e: the names test of the new file holds every method
    call of `menu.py` by what it is called on; new calls are added
    there and to the fake.
  - Checked by breaking: 13 breaks by the agent in a scratch copy, each
    failed a test; four run again by the main agent (every item sends
    the last key, not emptied first, every item normal, the dashed
    line kept).
  - Not checked, needs a PC: that `delete(0, "end")` on a still-empty
    menu raises nothing (about 85% sure), that disabled items look
    grey, that there is no dashed line.
  - Done: 666 tests pass (with W3b).

- [x] **W3m. Windows: the menu is shown at the pointer** (done 2026-11-29, by agent `logic`; part of W3; split off W3d on 2026-11-29; after W3d, same file)
  - Why: the window calls `menu.popup(x, y)` at a right click and
    knows nothing else of Tk's menu.
  - Files: `deskcat/windows/menu.py`, `tests/test_windows_menu.py`.
  - Steps: `CatMenu.popup(x, y)`: `fill()`, `tk_popup(x, y)`, then
    `grab_release()` in a `finally`. An error while the entries are
    read is shown (a traceback on `sys.stderr`) and the menu opens as
    it was; no error goes back into Tk.
  - Decided 2026-11-29, before it went out: only the error from
    reading the entries is caught here (the menu as it was is still a
    good menu). An error from `tk_popup` itself comes out of `popup`
    after the grab is released: what a menu that cannot open means is
    for the caller (W3f, W3h). Whatever goes wrong while the traceback
    is written stays inside too (a log that cannot be written), as in
    `own` of `deskcat/windows/app.py`.
  - Done: `CatMenu.popup(x, y)`, as decided. Four new tests (opens
    where told with the entries read again and the grab let go; a menu
    that cannot open lets go and the error comes out; unreadable
    entries are shown and the old menu opens; an error that cannot be
    shown still opens it). The names test holds the new calls.
  - Checked by breaking: 19 breaks by the agent in a scratch copy, each
    failed a test; two run again by the main agent (no `finally`, the
    reading error swallowed without a word).
  - For W3f and W3h: an error from `tk_popup` comes out of `popup`,
    and one from `grab_release` would come out in its place; whoever
    binds the right click keeps it out of Tk.
  - Not checked, needs a PC: that `tk_popup` comes back only when the
    menu has closed, and lines 6 to 8 of W3k's list.
  - Done: 677 tests pass (with part of W3c).
  - Tests: the entries are read again at each popup; the grab is
    released when `tk_popup` raises; an error while reading is shown
    and the old menu still opens; the new names exist in the real
    tkinter.
  - Done when: tests pass, each defence fails when switched off.

- [x] **W3e. Windows: the name window** (done 2026-11-29, by agent `logic`; part of W3; after W3d and W3m, same file; cut in two on 2026-11-29 before it went out: asking is this item, "one window at a time" is W3o)
  - Why: "Name..." must ask, as 13b on macOS.
  - Files: `deskcat/windows/menu.py`, `tests/test_windows_menu.py`.
  - Decided 2026-11-29, before it went out:
    - A module function `ask_name(root, current)`, the twin of the
      macOS one: the text typed as it was typed, or None at Cancel.
    - `from tkinter import simpledialog` at the top (the real one loads
      the part that way; a fake only needs to carry the name).
    - One window is `simpledialog.askstring("Name", f"What is the cat
      called? (1 to {NAME_LIMIT} characters)", initialvalue=text,
      parent=root)`, first with `current or ""`.
    - A text `store.clean_name` refuses gets `root.bell()` and the
      window again with that text in it.
  - Steps: as decided; no "asking" flag yet (W3o).
  - Tests: the typed text comes back unchanged; None at Cancel; a
    refused name gives a bell and the window again with the text, a
    good one after it comes back with one bell; a None name starts
    with an empty field; the fake window is strict about its options;
    `askstring` and `bell` are asked of the real tkinter (the menu
    file's names test holds every call).
  - Done when: tests pass, each defence fails when switched off.
  - Done: `ask_name(root, current)` in `deskcat/windows/menu.py`, as
    decided. Six new tests. `askstring` is not a method, so the test
    file has a small child process of its own
    (`missing_from_real_simpledialog`) that reads the function names
    from `simpledialog.py` next to tkinter's own file, loading
    nothing.
  - Checked by breaking: 27 breaks by the agent in a scratch copy, each
    failed a test; two run again by the main agent (the cleaned name
    given back, no bell).
  - For W3h: an error from the window comes straight out of
    `ask_name`; the app hands in `functools.partial(ask_name, root)`
    and keeps the error out of Tk.
  - Not checked, needs a PC: the option names `initialvalue` and
    `parent` (the fake is strict about them, but only the function's
    name is asked of the real file), and lines 10 to 12 and 16 of
    W3k's list.
  - Done: 683 tests pass (with W3c).

- [x] **W3o. Windows: one name window at a time** (done 2026-11-29, by agent `logic`; part of W3; split off W3e on 2026-11-29; after W3e, same file)
  - Why: item 13e's lesson on macOS: a second "Name..." while the
    window is open must not open a second one. Tk's window is believed
    to hold the mouse while it is open, so this is the second fence.
  - Files: `deskcat/windows/menu.py`, `tests/test_windows_menu.py`.
  - Steps: a module flag `_asking`; `ask_name` gives None at once while
    it is set; set before the first window, reset in a `finally`.
  - Tests: a second call made from inside the fake window gives None
    and opens nothing; a window that raises resets the flag (the next
    call asks again); the flag is down after Cancel and after OK.
  - Done when: tests pass, each defence fails when switched off.
  - Done: `_asking` in `deskcat/windows/menu.py`, as written: looked
    at first, set before the first window, reset in a `finally` round
    the whole loop; the window's error still comes out. Three new
    tests; in the fake, an answer that is a function runs while that
    window is "open". `loaded_menu()` gives each test a fresh module,
    so no test sees another's flag (a test now says so).
  - Checked by breaking: 16 breaks in the source and 4 in the test file
    by the agent. One test-file break passed: taking away the removal
    of the module on the way out changes nothing, because the removal
    on the way in already gives a fresh one; no defence is missing.
    Two run again by the main agent (the flag not looked at, not reset
    after an error).
  - Not checked, needs a PC: line 11 of W3k's list.
  - Done: 689 tests pass (with W3n).

- [x] **W3f. Windows: `set_menu`, the right click opens the menu** (done 2026-11-29, by agent `platform`; part of W3; needs W3c, after W3n, same file)
  - Why: the one way into the menu on Windows.
  - Files: `deskcat/windows/window.py`, `tests/test_windows_window.py`.
  - Steps: `CatWindow.set_menu(menu)`; bind `<Button-3>` on the label;
    on a solid pixel call `menu.popup(event.x_root, event.y_root)`;
    None stops it. Empty `WAITING_FOR_W3`.
  - Decided 2026-11-29, before it went out:
    - As with the hand: `set_menu(self, menu)` only keeps the menu
      (`self._menu`, None at the start; arguments spelt as on macOS),
      and the label is bound once in `__init__`, after the three of
      the left button, to `self._right_click`.
    - `_right_click(event)`: nothing with no menu or on a clear pixel;
      else `self._menu.popup(event.x_root, event.y_root)`, the
      screen's own coordinates as Tk counts them. No flip and no work
      area: Tk's menu wants what the event gives.
    - No `try` around `popup`, as with the hand: the window file
      catches nothing. Keeping a menu's error out of Tk is the app's
      (W3h hands in something that lets none out).
    - `PLAIN` in the test file gains `self._menu`.
    - `WAITING_FOR_W3` goes altogether: the twin test compares the two
      windows' public names whole, and its comment says so.
  - Tests: a fake right click reaches a fake menu with the screen's
    coordinates; a clear pixel and a None menu open nothing; the two
    windows' public names are equal.
  - Done when: tests pass, each defence fails when switched off.
  - Done: as decided. `set_menu(self, menu)`, `_right_click(event)`, a
    fourth binding (`<Button-3>`) after the left button's three. In
    the test file: `PLAIN` holds `self._hand` and `self._menu`;
    `WAITING_FOR_W3` is gone and the twin test compares the two
    windows whole. Four new tests (opens where the click was, also
    with no work area; opens nothing beside the cat or with no menu;
    the left button never opens it; what a hand or a menu raises
    comes out of the window).
  - Checked by breaking: 41 breaks in the source and 5 in the test file
    by the agent. One passed at first (a `try` round `popup` that
    swallows the error): the fourth test was added for it, and it also
    closes the same gap for the hand's three calls (W3c, W3n). Three
    run again by the main agent (the pixel not looked at, the place in
    the window passed on, `set_menu` missing).
  - Not checked, needs a PC: that the right button is `<Button-3>`
    there (on a Mac's Tk it is 2), and lines 6 and 7 of W3k's list.
  - Done: 693 tests pass (with W2s).

- [x] **W3g. Windows: the mouse is wired into the app** (done 2026-11-29, by agent `logic` on the owner's word, never run on Windows; part of W3; needs W3c and W3n)
  - Why: the real cat is dragged and clicked.
  - Files: `deskcat/windows/app.py`, `tests/test_windows_app.py`.
  - Steps: `window.set_hand(driver)` in `_stay`.
  - Tests: with the real loop: a drag picks the cat up and drops it, a
    press and release pokes it, the window follows between two ticks.
  - Done when: tests pass, each defence fails when switched off.
  - Decided before it went out (2026-11-29, round 27; size looked at
    first: one line and its tests, not cut): given to agent `logic`
    this round on the owner's word, `platform` has 13f. What is handed
    to the window is the driver and not the `Hand`, as on macOS: the
    window catches nothing, the driver lets no error out into Tk. The
    line goes right after the driver is made; the comment above the
    menu ("no menu and no mouse") is brought up to date. The mouse
    events in the tests go through what the label was bound to, as in
    `tests/test_windows_window.py`. No new name of the Tk root is
    used, so that pinned list stays as it is. The menu stays W3h.
  - Done: as decided. `deskcat/windows/app.py`: `window.set_hand(driver)`
    right after the driver is made, with a comment on why the driver;
    the comment above the menu now says only "no menu"; a clause for
    the mouse in the module docstring. `tests/test_windows_app.py`:
    three helpers (`corner`, `on_the_cat`, `mouse`), `bound` imported
    from the window's tests, and two new tests:
    `test_a_drag_picks_the_real_cat_up_and_drops_it_and_the_window_follows_between_two_ticks`
    and
    `test_a_click_wakes_the_real_cat_and_the_tick_is_back_at_ten_a_second_at_once`.
    No pin was widened.
  - Checked by breaking: three breaks by the agent in a scratch copy
    (the line taken out, the `Hand` in place of the driver, None), both
    new tests failed for each; two run again by the main agent (the
    line taken out, a `Hand` of its own in place of the driver).
  - Not checked, needs a PC: everything. Lines 1 to 5 of the list in
    W3k are the mouse.
  - Done: 714 tests pass (with 13f).

- [x] **W3h. Windows: the menu is wired into the app** (done 2026-11-29, by agent `platform`, never run on Windows; part of W3; needs W3d, W3m, W3f, W3g; same file as W3g. Cut in three on 2026-11-29 before it went out, a little too big for one go: the name window is item W3p, the menu that cannot open is item W3q)
  - Why: the real menu opens at a right click on the cat, and Sleep
    and Quit in it work.
  - Files: `deskcat/windows/app.py`, `tests/test_windows_app.py`.
  - Steps: in `_stay()`, after `window.set_hand(driver)`: make the
    `CatMenu(driver, root)` and hand it to `window.set_menu(...)`.
    The name is still not asked for: `Menu` keeps the `ask_name` that
    gives None (W3p).
  - Note from items W3m, W3e and W3f (2026-11-29): the window calls
    `menu.popup` with no `try`, and `popup` lets an error of Tk's
    out; `ask_name` lets the window's error out. What is handed to
    `set_menu` must in the end let none out into Tk: that is W3q.
  - Tests: with the real loop and the right click sent through what
    the label was bound to: the menu opens where the click was, with
    the five entries; Sleep from it puts the cat to sleep; Quit from
    it ends the main loop and the one save comes after.
    `test_nothing_asks_for_a_name_yet_...` stays as it is.
  - Done when: tests pass, each new test fails when its line is
    switched off.
  - Decided before it went out (2026-11-29, round 28): the `CatMenu`
    itself is handed to `set_menu` for now. The app's fake tkinter in
    the test gets the `Menu` and the `simpledialog` of the fake in
    `tests/test_windows_menu.py` (reused, not written again), and
    `loaded_app()` loads `deskcat.windows.menu` bound to it and takes
    it away afterwards; the name window's part of the fake is put in
    now because the module asks for `simpledialog` when it loads. The
    app still imports neither tkinter nor ctypes, and no new name of
    the Tk root is used.
  - Done: as decided. `deskcat/windows/app.py`: `CatMenu` imported;
    `cat_menu = CatMenu(driver, root)` and `window.set_menu(cat_menu)`
    after `window.set_hand(driver)`; docstring and comments brought
    up to date (one says that an error of Tk's while the menu opens
    is not kept out of Tk yet: W3q). `tests/test_windows_menu.py`: the
    body of its fake is now `add_menu_fakes(fake)`, which its
    `fake_tkinter()` calls; its tests are unchanged.
    `tests/test_windows_app.py`: `loaded_app()` adds those fakes,
    loads `deskcat.windows.menu` and takes it away afterwards; the
    `real` fixture keeps `real.menu` (the `CatMenu`); new helper
    `pick(win, real, title)`, a right click on the cat and then that
    item's command; three new tests
    (`test_a_right_click_on_the_real_cat_opens_the_menu_there_...`,
    `test_sleep_from_the_opened_menu_...`,
    `test_quit_from_the_opened_menu_...`). No pin was widened.
  - Checked by breaking: 10 breaks by the agent in a scratch copy, each
    failed a test; three run again by the main agent (the `set_menu`
    line taken out, the `CatMenu` made on the `Menu` in place of the
    driver, the Tk menu handed in).
  - Noticed, left as it is:
    `test_main_starts_this_layer_on_windows_...` does not name
    `deskcat.windows.menu` among the layers that must not load
    elsewhere. The app loads it, and the app is in the list.
  - Not checked, needs a PC: everything. Lines 6 to 9 and 13 of the
    list in W3k.
  - Done: 717 tests pass.

- [x] **W3p. Windows: the name window is wired into the app** (done 2026-11-29, by agent `logic` on the owner's word, never run on Windows; second part of W3h, cut off 2026-11-29; part of W3; needs W3h, W3e, W3o; same file as W3h, so it goes out only after W3h is checked)
  - Why: Name... in the real menu asks for a name and keeps it.
  - Files: `deskcat/windows/app.py`, `tests/test_windows_app.py`.
  - Steps: in `_stay()`, `Menu` gets the real `ask_name` with the root
    bound in (`functools.partial(ask_name, root)`) in place of the one
    that gives None; the comment above it is brought up to date.
  - Tests: Name... from the opened menu renames the real cat and saves
    at once; Cancel changes nothing and saves nothing;
    `test_nothing_asks_for_a_name_yet_...` is replaced by these.
  - Done when: tests pass, each new test fails when the line is
    switched off (the one that gives None put back).
  - Decided (2026-11-29): no `try` round `ask_name` here. It is called
    inside `Driver.choose`, and the driver lets no error out: a name
    window that fails is shown, the cat is saved and ends, as for any
    other error there.
  - Done: as decided. `deskcat/windows/app.py`: `ask_name` imported
    next to `CatMenu`; `Menu(loop, functools.partial(ask_name, root),
    root.quit)`; the comment above it and a clause of the module
    docstring brought up to date. `tests/test_windows_app.py`: helper
    `asked(win)` (what each name window opened with and over what);
    new tests
    `test_name_from_the_opened_menu_asks_over_the_root_renames_the_real_cat_and_saves_at_once`
    and
    `test_cancel_in_the_name_window_changes_nothing_and_saves_nothing`;
    `test_nothing_asks_for_a_name_yet_...` is gone (its list of
    entries and its Sleep half are held by the tests of W3h, its
    "nothing changed, nothing saved" half by the Cancel test). No pin
    was widened.
  - Checked by breaking: three breaks by the agent in a scratch copy
    (the one that gives None put back, `ask_name` without the root,
    the window bound in place of the root), both new tests failed for
    each; the first two run again by the main agent.
  - Noticed by the agent, now item W3r: no test lets time pass while
    the name window is open.
  - Not checked, needs a PC: everything. Lines 10 to 12, 14, 16 and 19
    of the list in W3k.
  - Done: 718 tests pass.

- [x] **W3q. Windows: a menu that cannot open stays out of Tk** (done 2026-11-29, by agent `platform`, never run on Windows; third part of W3h, cut off 2026-11-29; part of W3; needs W3h; same file as W3h and W3p)
  - Why: the window calls `menu.popup` with no `try` and `popup` lets
    an error of Tk's out, so with the `CatMenu` handed in as it is an
    error would go into Tk, which the rule of this file forbids.
  - Files: `deskcat/windows/app.py`, `tests/test_windows_app.py`.
  - Steps: `own` in `_stay()` passes on what it is called with; what
    is handed to `set_menu` is something whose `popup` is
    `own(cat_menu.popup)`.
  - Tests: a menu that fails to open (the fake's `broken`): nothing
    comes out of the label's call, the error is shown, the cat is
    saved once and the code is 1.
  - Done when: tests pass, the test fails when the `CatMenu` is handed
    in bare again.
  - Decided (2026-11-29): the same as for everything else Tk calls
    here: shown, saved, code 1. One rule for the whole file, and a cat
    that ends with a line in its log is noticed; a menu that silently
    never opens is not.
  - Done: as decided. `deskcat/windows/app.py`: `own` passes on what
    it is called with (`safe(*args)`); a `popup(x, y)` under `@own` in
    `_stay()` calls `cat_menu.popup(x, y)`; the window is handed
    `types.SimpleNamespace(popup=popup)` (a new `import types`); the
    comment above `set_menu`, the docstring of `own` and the module
    docstring brought up to date. `tests/test_windows_app.py`: one new
    test,
    `test_a_menu_that_cannot_open_stays_out_of_tk_is_shown_saves_once_and_ends_with_code_1`.
    `pick` and the five tests of the menu and the name are untouched.
    No pin was widened.
  - Checked by breaking: 11 breaks by the agent in a scratch copy, the
    new test failed for every one; two run again by the main agent
    (the `CatMenu` handed in bare, `own` swallowing the error without
    ending the cat).
  - Not checked, needs a PC: whether Tk ever fails to open a menu at
    all. Nothing to look for by hand.
  - Done: 719 tests pass.

- [x] **W3r. Windows: a tick while the name window is open** (done 2026-11-29, by agent `logic`, a test only; found by item W3p on 2026-11-29; part of W3; needs W3p; same test file as W3q, so the two never go out together)
  - Why: Tk is believed to go on running its timers under an open
    name window, so a tick comes in while `Driver.choose` is still
    inside `ask_name`. No test lets time pass there: whether the cat
    keeps moving, and whether the new name and the save are still
    right afterwards, is held by nothing.
  - Files: `tests/test_windows_app.py`.
  - Steps: one test with the real loop where the answer of the fake
    name window is a function that lets time pass
    (`win.tkinter.wait(...)`) before it gives the name.
  - Tests: that one: ticks came in while the window was open, the cat
    was renamed and saved once afterwards, with the time at which the
    name was given, and the tick timer is still exactly one.
  - Done when: the test passes. If it shows a fault in the code, the
    fault is written down as a new item and not mended in this one.
  - Done:
    `test_the_cat_ticks_on_under_an_open_name_window_and_the_name_is_saved_once_when_it_was_given`
    in `tests/test_windows_app.py`; no helper, no source file changed.
    It showed no fault: with the name window open for three seconds,
    30 ticks and three looks at the work area came in and nothing was
    renamed or saved meanwhile; afterwards the cat is "Momo", saved
    once with the time the name was given (12:00:05) and not the time
    the menu opened (12:00:02); the tick timer is still exactly one
    and the cat ticks on.
  - Checked by breaking: two breaks by the agent in a scratch copy
    (`Menu.choose` reads the clock before it asks; the `ask_name`
    that gives None put back), the test failed for both; the first
    run again by the main agent.
  - Noticed, left as it is, no new item: no test has an end request
    (stop file, close request, signal) arrive while the name window is
    open. Decided 2026-11-29: the fake cannot say what Tk does there.
    The fake ends the script at once; Tk is believed to answer the
    request only when the name window closes. A test would hold the
    fake's answer and not Tk's. It is for the owner's look on a PC:
    lines 14 and 19 of the list in W3k.
  - Done: 720 tests pass (with W3q).

- [ ] **W3i. Windows: the keyboard goes back after the name window** (parked until the owner's look on a PC shows the need; part of W3; needs W3e)
  - Why: on closing, Windows is believed to give the keyboard to the
    cat, not to the app that had it before.
  - Files: `deskcat/windows/menu.py`, `tests/test_windows_menu.py`.
  - Steps: `GetForegroundWindow` before, `SetForegroundWindow` after,
    in the `finally`, through `ctypes`.
  - Tests: a fake `user32`: asked before, set after, also at Cancel and
    on an error; none in front stops nothing.
  - Done when: tests pass, and on a PC typing goes back to the app.

- [ ] **W3j. Windows: a click on the cat does not take typing away** (parked until the owner's look on a PC shows the need; part of W3; needs W3f)
  - Why: a Tk window is believed to come to the front when clicked.
  - Files: `deskcat/windows/window.py`, `tests/test_windows_window.py`.
  - Steps: the `WS_EX_NOACTIVATE` style through `ctypes` on the outer
    window (`int(root.wm_frame(), 16)`), at the end of `show()`. It may
    stop the menu from closing on a click elsewhere: look at that on
    the PC too.
  - Tests: a fake `user32` and a fake `wm_frame`: the style is added to
    what was there, once per show.
  - Done when: tests pass, and on a PC typing stays in the app in front.

- [ ] **W3k. Windows: the list for the owner's look on a PC** (the main agent, docs only; part of W3; needs W3h, W3p, W3q and W3r)
  - Why: none of W3 can be run here.
  - Steps: go through this list on a PC; what fails becomes an item.
    1. A click just beside the cat, inside its square, reaches the
       window underneath.
    2. A click on the cat pokes it; a double-click is two pokes.
    3. A drag: the cat does not jump when picked up, follows a fast
       pointer that leaves its square, stops at the edges of the work
       area (in v1 it is not carried over the taskbar or onto a second
       screen), and falls when let go. (Reworded by item 14a: a drag
       is kept inside the work area.)
    4. At 125% or 150% display scaling the pointer and the cat stay
       together during a drag. Note whether the cat looks soft.
    5. With Notepad in front: does typing still go to Notepad after a
       click on the cat, after a drag, and right after the cat starts?
       This decides W3j.
    6. A right click on the cat opens the menu at the pointer, in front
       of the cat, with no dashed line at the top and Feed and Play
       grey.
    7. Esc closes the menu, and so does a click elsewhere. A right
       click beside the cat opens nothing of the cat's.
    8. While the menu is open: does the cat keep moving? After it
       closes: no jump.
    9. Sleep from the menu puts the cat to sleep.
    10. Name...: the window is fully on screen, in front, with the name
        in the field, and typing works at once. OK renames (see
        `data\state.json`); Cancel does not. An empty or 41-letter
        name beeps and asks again with the text kept.
    11. While the name window is open the cat keeps moving, and a right
        click on the cat does nothing.
    12. After the name window closes: does typing go back to Notepad?
        This decides W3i.
    13. Quit from the menu: the cat goes, `data\cat.lock` is gone, and
        the next start brings it back where it was.
    14. S in the launcher while the menu or the name window is open:
        when does the cat go, and what does the launcher say? (From
        item W2r: the stop file is believed to be answered only when
        the name window closes.)
    15. The cat has no button in the taskbar and no entry in Alt-Tab.
    16. In the name window, Esc and the window's X do the same as
        Cancel. (Added by item W3e.)
    17. With a cat on the desktop, double-click `run_cat.bat`: it asks.
        Enter alone closes the window at once and the cat stays; so
        does any answer that is not S: `x`, a quote mark, `a&b`, an S
        with a space after it. No error text flashes by. (Added by
        item W2p.)
    18. The same, with S and Enter (and with a small s): "The cat was
        asked to go away.", the cat goes within a second or two, then
        "The cat was put away." and the window closes by itself after
        about five seconds. `data\cat.stop` and `data\cat.lock` are
        gone afterwards, and the next start brings the cat back where
        it was. (Added by item W2p, rewritten by item W2y.)
    19. S and Enter while the cat's name window is open and left open:
        after about ten seconds (the count ends, no endless wait) the
        launcher says "The cat did not go away." and waits for a key;
        the cat still goes once the name window closes. (Added by item
        W2y; see line 14.)
    20. A good start: "Starting the cat...", then "The cat is on the
        desktop." Count the seconds in between, on the very first
        start after the setup too. More than ten gives "The cat could
        not start." for a cat that then appears: the count in
        `:starting` is too small for this PC. (Added by item W2n.)
    21. A cat that cannot start (rename the folder `deskcat` for a
        moment): after about ten seconds the last lines of
        `data\cat.log` are shown, or "The cat wrote no log.", with no
        error text from cmd.exe or Python around them; then "The cat
        could not start. The lines above are the end of data\cat.log
        in this folder.", a key is waited for, and no `data\cat.lock`
        is left. A letter the window cannot show comes out replaced.
        (Added by item W2n, rewritten by item W2z.)
    22. With a cat on the desktop, `.venv\Scripts\python.exe -m
        deskcat` in a console: it prints "The cat is already on the
        desktop." and ends, no second cat appears, and S in the
        launcher still puts the first one away. (Added by item W2q.)
    23. There is no pink square or pink edge round the cat, and the
        cat stays above other windows, a maximised one too. (Added by
        item 14a.)
    24. The cat stands on the top edge of the taskbar. Move the
        taskbar to another side, or make it taller: within about a
        second the cat is back inside. (Added by item 14a.)
    25. With Notepad in front: after the menu was opened and closed
        again (with Esc, and by choosing Sleep), does typing still go
        to Notepad? (Added by item 14a; for W3j.)
    26. While the name window is open: is there a button in the
        taskbar or an entry in Alt-Tab? (Added by item 14a.)
    27. Make a video full screen (a player, or F11 in a browser): the
        cat is gone within about a second. End it: the cat is back
        within about a second, where it was (it rests while it is
        away, item F3), on top of other windows, with no pink round
        it. The same with a
        slide show and with a game. (Added by items F1 and F2b.)
    28. When the cat comes back: does typing still go to the app in
        front? (Added by item F2a; for W3j.)
    29. With nothing full screen that one can see: does the cat ever
        go away by itself? Note what was open. (Added by item F1:
        Windows may say "busy" for a full-screen window that cannot
        be seen.)
    30. Hold the cat with the mouse while a video goes full screen
        (with a key): it stays in the hand, and is gone about a second
        after it is put down. (Added by item F2b.)
    31. Full screen begins while the cat's menu or its name window is
        open: what happens to them, and is the cat back afterwards?
        (Added by item F2b.)
    32. Lock the screen (Windows key and L) for a few minutes and
        unlock: the cat is back within about a second, where it was,
        on top and with no pink round it. The same after a screen
        saver. (Added by items F4a and F4b.)
    33. Hold the cat with the mouse and lock the screen with the
        keys. After unlocking: is the cat still in the hand, and does
        it fall when let go? (Added by item F4b: a held cat is not
        sent away, and the letting-go may have been lost behind the
        lock.)
    34. Right click on the cat: "Start at login" stands before
        Quit, with no tick, and the place for the tick is Windows'
        own. Does that place move the other titles to the right?
        (Added by item LZD1, from S1i and S1m. Line 6 was written
        before this entry was there.)
    35. Choose it and open the menu again: it has a tick. Task
        Manager, "Startup apps": `DeskCat` is there and on. Choose
        it again: the tick is gone, and `DeskCat` is gone from
        Task Manager too. If it stays there, the right to set a
        value was not enough to delete it. (Added by item LZD1,
        from S1b, S1d, S1l and S1m.)
    36. With the tick set, sign out and in again: the cat is on
        the desktop by itself, where it was, and no console window
        shows at any time. Run `run_cat.bat` then: it asks, as in
        line 17, and no second cat appears. (Added by item LZD1,
        from S1c and S1g: the login starts the cat past the
        launcher.)
    37. With the tick set, switch `DeskCat` off under Task
        Manager's "Startup apps" (off, not deleted). Does the
        cat's menu still show the tick? Sign out and in: does the
        cat stay away? Then choose the entry twice in the cat's
        menu, off and on again: is `DeskCat` on in Task Manager
        now, or does Task Manager keep its own "off"? (Added by
        item LZD1, from S1a, S1b, S1d and S1l: the cat only looks
        at its own value.)
    38. A cat in a folder with a `%` in its name (as in
        `cat%temp%`): set the tick, sign out and in: does it
        start? (Added by item LZD1, from S1c: Windows may change
        the text at login.)
    39. A cat on a mapped drive: set the tick. Which path does
        Task Manager show for `DeskCat` (the column "Command
        line"), and does the cat start at login? (Added by item
        LZD1, from S1c and S1g: Windows may spell the folder
        otherwise than Python does, and the drive may not be
        there yet.)
    40. A cat in a folder whose whole path is 108 characters or
        longer: "Start at login" is grey, with no tick. With 107:
        it can be chosen; does the cat start at login? (Added by
        item LZD1, from S1b: the command is twice the folder's
        path and 45 more, and 260 as the longest is from memory.)
    41. Set the tick, quit the cat, move its folder, start it
        there: the menu shows the tick, though the value still
        names the old place. Does anything show at the next
        login? Choosing the entry off and on again should set it
        right. (Added by item LZD1: the switch does not look at
        what the value says.)
    42. Choose "Laser dot" in the cat's menu: a red dot rides on
        the pointer, up-left of its tip. Is the disc whole and
        round (14 pixels across), with no pink rim at its edge?
        Do its size and its red look right beside the cat? The
        same on a display scaled to 125% or 150%. (Added by item
        LZD2a, from LZP2a: the circle's corners, the size and the
        red are from memory and guesses.)
    43. While the dot is out, with Notepad in front: does typing
        still go to Notepad? With the pointer over the cat: is
        the dot in front of the cat or behind it? Does the dot
        show in the taskbar or in Alt-Tab? (Added by item LZD2a,
        from LZP2b; the first is for W3j.)
    44. With the dot out, move the pointer into the top-left
        corner of the screen and along the top and the left
        edge: the dot slides off the screen there and comes back
        whole, with no jump and no error. Click a button with the
        pointer's tip while the dot is out: the click reaches the
        button, not the dot. (Added by item LZD2a, from LZP2c: a
        place left of or above the screen is written `+-14+-14`
        for Tk, from memory, and the dot stands beside the tip so
        that a click goes past it.)
    45. With a second screen, while the cat chases: move the
        pointer onto the other screen. Does the dot follow there?
        The cat should run to the edge of its own screen on that
        side and wait there; note if it stands still in the
        middle of a run instead, or runs to the wrong side. On a
        display scaled to 125% or 150%: does the cat stop under
        the dot at the left of the screen and at the right alike?
        (Added by item LZD2a, from LZP1: Tk may say "not on this
        screen" for the other screen, or a place below zero, and
        Tk's pointer and the work area may count in different
        pixels when scaled.)
  - Done when: the owner has gone through it; W3 is ticked with it.

- [ ] **14. v1 check against the spec** (cut 2026-11-29 into 14a to 14d before it went out: a read through the spec and a run by hand are different things, and the read is two agents' worth. Ticked with 14d)
  - Why: confirm every **[v1]** line in `CAT_COMPANION.md` is met, on macOS
    here and on Windows by the owner.
  - Files: docs only (`CAT_COMPANION.md` section 14, journal, walkthrough).
  - Steps: run it for 30 minutes, measure CPU and memory against spec section
    11 (loading AppKit alone already takes about 54 MB of the 100 MB goal),
    tick the spec's section 14, write findings into the journal.
  - Tests: none new; this is a check by hand plus the full suite.
  - Done when: every v1 line is ticked or has an open item here.

- [x] **14a. v1 lines of the window layers, checked without a screen** (done 2026-11-29, by agent `platform`, read only; part of 14)
  - Why: eight of the spec's thirteen **[v1]** lines are about the
    window, the mouse, the menu and the keyboard. What the code and
    the tests say about each can be judged before anyone looks.
  - Files: none changed. Read: `CAT_COMPANION.md` sections 2, 5 and
    11, `deskcat/macos/`, `deskcat/windows/`, the launchers, their
    tests, items 11d and W3k here.
  - Steps: for each **[v1]** line of sections 2 (four lines), 5 (three
    lines) and 11 (one line), and for macOS and Windows apart: is it
    met in the code, which test holds it, and what of it can only be
    seen on a screen (and is that on the list of 11d or W3k).
  - Tests: none new. The full suite is run once.
  - Done when: every line has a verdict; anything not met or not on a
    list is named so that it can become an item.
  - Done: no file changed by the agent; suite 720. "Met" means built
    and held by tests against the fakes; nothing has been seen on a
    screen or a PC.
    - 2, transparent, borderless, on top: met on both (Windows
      believed). `test_panel_is_borderless_see_through_floating_and_takes_no_focus`,
      `test_window_is_borderless_on_top_and_see_through_in_the_key_colour`.
    - 2, clicks pass through: only on a screen, on both. macOS
      ignores a click beside the cat; Windows rests on the see-through
      colour. On the lists (11d, W3k line 1).
    - 2, inside the screen, above Dock or taskbar: met on both
      (Windows believed).
    - 2, no Dock, no switcher, menu bar item; no taskbar button: met
      on macOS; on Windows only on a PC (W3k line 15).
    - 5, drag: met on both (Windows believed).
    - 5, click: met on both; sitting down and standing up is held by
      the logic's tests only.
    - 5, right-click menu: met on both, but the fourth entry reads
      "Name..." where the spec says "Settings" (item 14e).
    - 11, never takes the keyboard: met on macOS for click and drag
      (the name window takes it on purpose and gives it back). Not
      built on Windows: W3i and W3j, parked for the PC look.
  - From it, done by the main agent the same day: three lines added
    to 11d, four to the list in W3k (23 to 26), and W3k's line 3
    reworded (it had the cat carried over the taskbar; a drag stops
    at the work area).

- [x] **14b. v1 lines of the cat's logic, checked** (done 2026-11-29, by agent `logic`, read only; part of 14)
  - Why: the other five **[v1]** lines (three behaviours, energy, the
    save file) and the sprites named in the spec's section 14 are
    plain Python; code and tests can say all of it.
  - Files: none changed. Read: `CAT_COMPANION.md` sections 3, 4, 6, 10
    and 14, the plain-Python files under `deskcat/`, their tests.
  - Steps: for each **[v1]** line of sections 4 (three lines), 6 (one
    line) and 10 (one line), and for the sprites line of section 14:
    is it met in the code as the spec words it (the numbers too: "1 to
    5 minutes", "a few seconds"), and which test holds it.
  - Tests: none new. The full suite is run once.
  - Done when: every line has a verdict; anything not met, or met
    with no test, is named so that it can become an item.
  - Done: no file changed by the agent; suite 720.
    - Idle: partly met. 3 to 10 seconds
      (`Brain.IDLE_SECONDS`, `test_every_idle_lasts_3_to_10_seconds`),
      standing or sitting (`Cat.SIT_CHANCE`). "Look around" is not
      built: the idle frames are a tail sway and a blink (item 14e).
      Idles follow one another: standing spells had a median of 9.5
      s, the longest 131 s (item 14g).
    - Wander: met (`Brain.tick`, `World.walk_toward`,
      `test_wander_targets_stay_inside_the_bounds_and_use_all_of_them`).
      But `WANDER_LIMIT`, 30 s at 60 points a second, stops a walk
      short on ground wider than 1800 points: 7% of walks at 2496
      wide, 18% at 3376 (item 14h).
    - Sleep: met. 60 to 300 s (`Brain.SLEEP_SECONDS`,
      `test_every_sleep_lasts_1_to_5_minutes`), likelier at low
      energy and at night
      (`test_the_sleep_weight_grows_as_energy_drops_and_doubles_at_night`).
      Measured over 20 made-up days: 3,450 naps, all 60 to 299 s;
      asleep 23% of the day, 54% of the night. Naps follow one
      another when energy is low: from energy 0 the longest sleep
      was 703 s (item 14f).
    - Energy: met (`needs.Energy`: down 2 a minute awake, up 10
      asleep; time away counts as rest).
    - Persistence: met (`store.save`, `store.load`; a missing or
      broken file gives the defaults, a wrong field falls back
      alone). What the cat was doing is not saved, and the spec does
      not ask for it: a cat that quit asleep comes back standing.
    - Sprites: met, not seen on a screen (`sprites.ANIMATIONS`).
    - Numbers no test pins: the animation speeds, and `WALK_SPEED`
      (the tests use the constant, not 60) (item 14i).

- [x] **14e. The spec's words agree with what was built** (done 2026-11-29, by the main agent, docs only; found by items 14a and 14b; part of 14)
  - Why: two v1 lines of the spec say something the cat does not do
    as worded.
  - Files: `CAT_COMPANION.md` (sections 4 and 5), journal, walkthrough.
  - Steps: section 5, right click: the entry is called "Name..."
    (decided in item 13a: it sets the name and nothing else), where
    the spec still says "Settings". Section 4, Idle: "look around"
    becomes what section 3 already says the idle animation is, a
    blink and a tail flick; "looks around" goes to the later
    behaviours, so nothing is dropped.
  - Tests: none.
  - Done when: both lines read as the cat behaves, and the later
    list holds the looking around.
  - Decided (2026-11-29): the words follow the cat, not the other way
    round. New art for a glance is later-phase work; the owner can
    ask for it in v1 instead.
  - Done: `CAT_COMPANION.md` section 4, Idle reads "stand or sit for
    a few seconds, blinking and flicking its tail"; "Look around" is
    the first of the later behaviours there and is named in the
    phase 2 list below. Section 5, right click, names the entries
    as the menu has them (Feed, Play, Sleep, Name..., Quit) and says
    that Name... becomes Settings when there is more to set. No
    code changed.

- [x] **14f. A nap may follow a nap: said and pinned** (done 2026-11-29, by agent `logic`, a test and one sentence; found by item 14b; part of 14)
  - Why: the spec says "nap for 1 to 5 minutes". Each nap is, but a
    worn-out cat takes one after another (from energy 0 the longest
    sleep measured was 703 s). Nothing says that this is meant, and
    no test holds it.
  - Files: `tests/test_brain.py`; the sentence goes into the spec by
    the main agent.
  - Steps: one test: a cat at energy 0 sleeps again when a nap ends,
    each nap is 1 to 5 minutes, and it gets up once energy is back
    over the line.
  - Tests: that one.
  - Done when: the test passes and fails when a second nap in a row
    is made impossible.
  - Decided (2026-11-29): it is meant. "Energy under 20 always
    sleeps" is an older decision of this project, and a tired cat
    that sleeps on is what a cat does. No cap.
  - Done: `test_a_worn_out_cat_takes_nap_after_nap_until_it_has_the_energy_to_get_up`
    in `tests/test_brain.py`, two cases over the 200 seeds: at
    energy 0 three naps in a row follow the first, each a fresh 60
    to 300 s and no two alike; when the fourth ends at noon, energy
    20 gives idle, wander and sleep, energy 90 gives idle and
    wander only. No code changed: `brain.py` already did this.
    The sentence is in the spec's section 4 (the main agent).
    Breaks, by the agent and again by the main agent, in a scratch
    copy: no nap after a nap, a sleep that ends in idle, a second
    nap of 30 s, 600 s or a fixed 120 s, always asleep after a nap,
    never asleep after a nap at 20 or more: each fails the test.
    Before this test the first two passed the whole suite.
    724 tests pass (with 14i).
  - Known and left: what follows a nap at night has no test of its
    own. The draw after a nap goes through the same `weights` as
    the draw after an idle, which the night tests hold; no item.

- [x] **14g. An idle may follow an idle: pinned** (done 2026-11-29, by agent `logic`, a test only; found by item 14b; part of 14; same test file as 14f, so not out together)
  - Why: "for a few seconds" holds for one idle (3 to 10 s), but
    idles follow one another: the longest standing spell measured
    was 131 s. Meant (a lazy cat), and held by no test.
  - Files: `tests/test_brain.py`.
  - Steps: one test with a seeded `random.Random`: the brain can
    choose idle after idle, and each one is 3 to 10 seconds.
  - Tests: that one.
  - Done when: the test passes and fails when idle after idle is
    made impossible.
  - Decided (2026-11-29, tried by the main agent before it went out
    in round 32): making one idle after an idle impossible already
    fails ten tests of `tests/test_brain.py` (they look at what is
    picked after the first idle, and that may be an idle). What no
    test holds is a run: a third and a fourth idle one after the
    other, each a fresh 3 to 10 seconds. So the test is about the
    run: over the seeds a rested cat by day stands through four or
    more idles in a row, no two of the same length, and a run ends
    in a walk. Done when it also fails with a cap of two idles in a
    row put into `brain.py` (the likely "repair" of a long standing
    spell) and with an idle that takes the length of the one before.
    No cap: a lazy cat is meant.
  - Done: `test_a_lazy_cat_stands_through_idle_after_idle_until_it_walks_off`
    in `tests/test_brain.py`: each of the 200 seeds, rested and at
    noon, is followed from its first idle until it stops standing.
    Every idle of the run is 3 to 10 s, no two in a run alike, the
    run ends in a walk with a target, and at least 20 seeds stand
    through four or more (32 do; the longest run is 12 idles). No
    code changed. Breaks in a scratch copy, each fails the test: a
    cap of two in a row (run again by the main agent), a cap of
    three, an idle that keeps the length of the one before, an idle
    after an idle of 1 s and of 20 s, only idle after a second
    idle. The caps and the kept length failed no older test.
    726 tests pass (with 14j).

- [x] **14h. A walk reaches its spot on wide ground too** (done 2026-11-29, by agent `logic`; found by item 14b; part of 14. Cut in two on 2026-11-29 before it went out in round 33: the brain's limit here, the walk seen with the world in 14k)
  - Why: the spec says "walk to a random spot along the ground".
    `Brain.WANDER_LIMIT` ends a walk after 30 seconds, which at 60
    points a second is 1800 points: on a wider screen some walks
    stop short (7% at 2496 wide, 18% at 3376).
  - Files: `deskcat/brain.py`, `tests/test_brain.py`.
  - Steps: the limit of a walk follows the width of the ground: time
    enough to cross all of it, and a little more.
  - Tests: on ground 4000 wide every walk arrives; the limit still
    ends a walk that cannot arrive.
  - Done when: tests pass, the first fails with the fixed 30 seconds
    put back.
  - Decided (2026-11-29): the limit stays, as a guard against a walk
    that never ends, but it is worked out from the bounds.
  - Decided (2026-11-29, round 33, tried by the main agent in a
    scratch copy first): the brain knows no speed and gets none
    handed in. It gets one new number of its own, `Brain.WANDER_PACE
    = 30.0`, the slowest pace in points a second at which a walk
    across all of the ground still arrives in time (half of the
    cat's 60, so the limit is twice the longest walk: that is the
    "little more"). The limit of a new walk is
    `max(WANDER_LIMIT, (right - left) / WANDER_PACE)`:
    `WANDER_LIMIT` stays 30 and is now the least a walk is given,
    so ground up to 900 points wide behaves as before. It is worked
    out when the walk begins and not again. Tried: with the fixed
    30 s, 233 of 1600 walks stop short on ground 4000 wide and 47
    at 2496; with this, none at 1000, 1800, 2496, 4000 or 8000.
  - This item (the first part): `deskcat/brain.py` and
    `tests/test_brain.py` only. Tests: the time a new walk is
    given, for ground 0, 600, 900, 1000 and 4000 wide (30, 30, 30,
    33.3 and 133.3 s), on ground that does not begin at 0 too; a
    walk that never arrives still ends by itself at that limit.
    Done when they pass and fail with the fixed 30 put back.
  - Done: `deskcat/brain.py`: `WANDER_PACE = 30.0` beside
    `WANDER_LIMIT` (whose comment now says it is the least a walk
    is given), and in `tick` the limit is worked out as the walk
    begins. `tests/test_brain.py`: new
    `test_a_walk_is_given_30_seconds_and_more_on_ground_wider_than_900`
    (8 cases: ground 0, 600, 900, 1000 and 4000 wide, and 4000
    wide from 500, from -3000 and from -4500);
    `test_a_wander_that_never_arrives_ends_by_itself_at_its_limit`
    now starts from 1000 / 30 seconds.
  - One older test rested on the 30 seconds and the agent stopped
    to ask: `test_a_walk_that_runs_out_of_time_may_end_with_the_cat_sitting_too`
    in `tests/test_cat.py` let a cat walk 4500 points until its
    time was up. Decided: with the real world a walk now runs out
    of time only when one tick is longer than the time left (the
    machine slept), so the test gives one tick of 200 s: the cat
    sits, and stands where it was. Not a slower cat: no test
    changes `WALK_SPEED`, which 14i pinned.
  - Breaks in a scratch copy: the fixed 30 put back (run again by
    the main agent: six brain tests fail), the right edge in place
    of the width, `min` for `max`, a pace of 60, a least of 20:
    each fails the new test. For the cat test: `walked = False`
    in `Cat._think` fails it alone; `SIT_CHANCE = 0` fails it and
    three others. 734 tests pass.
  - Known and left: bounds near the largest float give a walk
    endless time (the width overflows). No screen is that wide;
    no item.

- [x] **14k. On wide ground every walk arrives, seen with the world** (done 2026-11-29, by agent `platform`, a test only; second part of 14h, cut off 2026-11-29; needs 14h; part of 14)
  - Why: 14h gives a walk time by the ground's width, counted with
    a pace of the brain's own. That every walk then really arrives
    depends on the world's speed too, and only the two together
    can show it.
  - Files: `tests/test_world.py` (it already has one test that
    runs `Brain` and `World` together).
  - Steps: one test: on ground 4000 wide, `Brain` and `World`
    ticked together 0.1 s at a time over several seeds, every walk
    ends where the brain wanted it (by `arrived`, never by the
    limit). In the same test, by number: the cat's speed is above
    `Brain.WANDER_PACE`.
  - Tests: that one.
  - Done when: it passes, fails with the fixed 30 seconds put back
    into `brain.py`, and fails with `WANDER_PACE` set above the
    walking speed (e.g. 120).
  - Done: `test_on_wide_ground_every_walk_ends_on_the_brains_target_and_none_by_the_limit`
    in `tests/test_world.py`, with the helper `walks(seed, width,
    count)` that joins brain and world the way `Cat._think` does:
    10 seeds times 20 walks on ground 4000 wide, 65 of them longer
    than 1800 points; every one ends exactly on the brain's target
    and none by the limit; and `Brain.WANDER_PACE <
    World.WALK_SPEED` by name. It takes 0.06 s. Breaks in a
    scratch copy, each fails it: the fixed 30 s (50 of 200 walks
    stop short), a pace of 120 (34), a pace of 61 (1, a walk of
    3950 points: caught for certain only by the line that
    compares the two numbers), a walking speed of 25 (10; run
    again by the main agent). 735 tests pass.
  - Looked at and left: the limit is worked out once, as the walk
    begins. Ground that changes during a walk cannot make the walk
    longer than the old ground was wide: the cat and its target
    are both brought inside the new ground the same way. No item.

- [x] **14i. The walking speed is pinned by number** (done 2026-11-29, by agent `platform`; tests only; found by item 14b; part of 14. Cut in two on 2026-11-29 before it went out: the walking speed here, the animation speeds in 14j. Given to agent `platform` in round 31, because `logic` has 14f and the two share no file)
  - Why: `World.WALK_SPEED` can be changed without any test failing:
    the tests use the constant.
  - Files: `tests/test_world.py`.
  - Steps: one test that names 60 points a second as a plain number:
    a cat on the ground walks 60 points in one second, and in ten
    ticks of 0.1 s.
  - Tests: that one.
  - Done when: it passes, and fails when `WALK_SPEED` is set to 50
    and to 61.
  - Done: `test_the_cat_walks_60_points_a_second_in_one_tick_or_in_ten`
    in `tests/test_world.py`, to the right (500 to 560) and to the
    left (500 to 440): one tick of 1 s and ten of 0.1 s end on
    exactly that spot. Compared with `==`: 60 times 0.1 is exactly
    6. It never reads `World.WALK_SPEED`. Breaks in a scratch copy:
    50, 61 and 60.5 each fail both cases; before this test 61 and
    60.5 passed everything (the older arrival test only catches a
    slower cat). 724 tests pass (with 14f).

- [x] **14j. The animation speeds are pinned by number** (done 2026-11-29, by agent `platform`, in round 32, because `logic` had 14g; a test only; second part of 14i, cut off 2026-11-29; part of 14)
  - Why: the frames a second of each animation can be changed without
    any test failing: `tests/test_sprites.py` only asks that each
    divides 10.
  - Files: `tests/test_sprites.py`.
  - Steps: one test that names the frames a second of each of the
    seven animations as the cat has them: idle 2, walk 10, sit 1,
    sleep 1, dragged 5, fall 10, land 10.
  - Tests: that one.
  - Done when: it passes and fails when any one number is changed.
  - Decided (2026-11-29): the test holds the numbers the cat has. The
    spec's section 11 says "8 to 12 fps, about 1 while sleeping":
    walk, fall and land are 10 and sleep is 1, but idle (2), sit (1)
    and dragged (5) are slower on purpose (a blink and a tail flick
    at 10 a second would flicker). Whether that line of the spec is
    reworded is looked at in 14c, with the rest of the spec's summary.
  - Done: `test_each_animation_plays_at_the_speed_chosen_for_it` in
    `tests/test_sprites.py`, with `V1_SPEEDS` under
    `V1_FRAME_COUNTS`; the whole table is compared, so an animation
    that is added or dropped fails it too. Breaks in a scratch
    copy, each fails the test: idle 5, walk 5, sit 2, sleep 2,
    dragged 10 (run again by the main agent), fall 5, land 5.
    Before it, idle, sit and dragged passed the whole suite, and
    the other four were caught by one test each elsewhere.
    726 tests pass (with 14g).
  - Known and left: `Animation.fps` is marked as a float and holds
    whole numbers; `==` does not tell 2 from 2.0. No item: the
    player divides by it either way.

- [x] **14c. The spec's section 14 is ticked from the two checks** (done 2026-11-29, by the main agent, docs only; part of 14; needs 14a, 14b and 14e. Cut in two on 2026-11-29 before it was begun: the ticking here, the "8 to 12 fps" line of section 11 in 14l)
  - Why: the summary in the spec should say what is true.
  - Files: `CAT_COMPANION.md` section 14, this checklist, journal,
    walkthrough.
  - Steps: tick each of the eight lines that is met in code and held
    by tests, with "not seen on a screen" said where that is so; what
    is not met becomes an item here.
  - Tests: none.
  - Done when: every line of section 14 is ticked or names an open
    item.
  - Done: `CAT_COMPANION.md` section 14: seven of the eight lines
    are ticked, under a paragraph that says what a tick means
    (built, and held by tests that stand in for the screen; seen on
    a real screen by nobody yet). The first line stays open and
    names its items: the window is see-through, borderless and on
    top and a press on a clear pixel does not touch the cat
    (`test_a_press_on_a_clear_pixel_of_the_frame_is_not_a_press_on_the_cat`,
    `test_a_press_beside_the_cat_or_with_no_work_area_reaches_no_hand_and_raises_nothing`),
    but that the click then reaches what lies underneath only a
    screen can show (11d, W3k line 1). The menu line says "Name...".
    A sentence under the list names what the summary leaves out
    and is open: the keyboard on Windows (W3i, W3j). No code
    changed.

- [x] **14l. Section 11's "8 to 12 fps" says what the cat does** (done 2026-11-29, by the main agent, docs only; second part of 14c, cut off 2026-11-29; part of 14)
  - Why: the spec's section 11 says "Animates at 8 to 12 fps and drops
    to about 1 fps while sleeping". The cat ticks 10 times a second;
    walk, fall and land show 10 frames a second and sleep 1, but idle
    shows 2, sit 1 and dragged 5 (held by item 14j's test).
  - Files: `CAT_COMPANION.md` section 11, journal, walkthrough.
  - Steps: reword the line so that it is true of the cat: how often
    the cat is worked out and drawn, and that each animation has a
    speed of its own, with the numbers.
  - Tests: none.
  - Done when: the line agrees with `V1_SPEEDS` in
    `tests/test_sprites.py` and with the app's tick.
  - Decided (2026-11-29): the words follow the cat, as in 14e. The
    slow idle is on purpose: a blink and a tail flick at 10 frames a
    second would flicker.
  - Done: the line now reads "The cat is worked out and drawn 10
    times a second, and once a second while it sleeps. Each
    animation has a speed of its own, in frames a second: walk,
    fall and land 10, dragged 5, idle 2, sit and sleep 1." Checked
    against `AWAKE_RATE = 10` and `ASLEEP_RATE = 1` in
    `deskcat/loop.py` and against `V1_SPEEDS` in
    `tests/test_sprites.py`. No code changed; 735 tests pass.

- [ ] **14d. The run by hand: 30 minutes, CPU and memory** (the owner, by hand, with 11d; part of 14; parked 2026-11-30 with 11d: it is the run on a Mac, and the owner set Windows only)
  - Why: spec section 11 sets "under 1% CPU on average and under 100
    MB of memory", measured at the end of v1. It needs a real screen:
    here `python -m deskcat` says "no screen is attached" and ends.
  - Steps: with the cat running for 30 minutes, read CPU and memory in
    Activity Monitor (on a PC: Task Manager) a few times, the sleeping
    cat included; write the numbers into the journal. Loading AppKit
    alone already takes about 54 MB of the 100 MB goal.
  - Tests: none.
  - Done when: the numbers are in the journal; a goal that is missed
    becomes an item.

## Phase 2: later (not split yet)

Cursor chasing and watching, petting, feeding, play, throwing, fullness and
happiness, emote bubbles, extra animations, zoomies, gifts, knocking props
over, sitting by the keyboard, window perching, multiple monitors, full-screen
hiding, awareness of the user (time of day, idle, return, typing, battery),
break reminder and focus timer, sound, coats and accessories, activity level,
settings window, start at login, hotkey, keeping clear of the text cursor.

Added 2026-11-28 (spec sections 3 to 7, 9, 10):
- Home: furniture (bed, box, scratching post), hide and peek, paw prints.
- A cat of its own: personality traits, kitten-to-adult growth, bond levels.
- Hunting: laser dot, butterfly or bug.
- Reacting to the day: greeting, bedtime, quiet in calls, tap along, sway.
  The last three need a check of what macOS allows before any code.
- Keepsakes: diary, photo, achievements.

Added 2026-11-29 (item 14e; spec section 4):
- Looking around while idle: a glance left and right, with frames of
  its own. It was in the v1 line for Idle and was never drawn.

Suggested order when phase 1 is done, cheapest and most visible first:
personality (no new art), laser dot (reuses run and pounce), furniture, bond,
diary, then the rest. Split into items then.

## Phase 2: opened 2026-11-30 (Windows only)

Opened on the owner's word ("get two agents fired up ... and assign tasks
to them") with nothing left in v1 that can be done without a PC. Two
features to begin with, each cut small: the cat's personality (the first
in the suggested order above; no new art, and it runs on any system), and
the Windows cat hiding while an app is full screen (spec section 2).
Nothing here touches `deskcat/macos/`, `run_cat.command` or the macOS
tests. Round 34: `logic` takes P1 then P2; `platform` takes F1 then P3
(P3 is outside its role: `platform` has no second Windows item that is
ready, and P3 needs P1 to be checked first).

Decided before the items went out (design is the main agent's to decide):
- A personality is three numbers from 0.0 to 1.0: `lazy`, `playful`,
  `shy`. 0.5 is the cat as it is today, so a cat with no personality
  and a cat with 0.5 everywhere behave the same, and no test that
  exists has to change.
- Rolled once with the generator handed in (three `rng.random()` calls,
  in the order lazy, playful, shy), so a seed gives the same cat.
- In the save file: `"traits": {"lazy": 0.31, "playful": 0.8, "shy": 0.5}`.
  A file without it, or with a bad one, gives no personality (None); the
  three are one roll, so one bad number drops all three and the cat is
  rolled again (item P5) rather than half kept.
- What the traits do for now: `lazy` scales the pull of sleep and
  `playful` the pull of a walk, each by (0.5 + trait), so from half to
  one and a half times. `shy` is kept and does nothing until hiding
  exists. The two rules stay rules for every cat: a tired cat has only
  sleep to pick, and a rested cat by day gives sleep no weight.
- Full screen on Windows is asked of Windows itself with
  `SHQueryUserNotificationState` (shell32), which answers with one
  number. Source, read by the main agent on 2026-11-30: Microsoft Learn,
  "QUERY_USER_NOTIFICATION_STATE (shellapi.h)": 1 not present (locked or
  screen saver), 2 busy ("a full-screen application is running or
  Presentation Settings are applied"), 3 a full-screen Direct3D
  application, 4 presentation mode, 5 accepts notifications, 6 quiet
  time, 7 a Windows Store app. Full screen for the cat is 2, 3 and 4
  (the spec's "video, games, presentations"). Chosen over measuring the
  window in front against the screen: one call, no window of another
  app is looked at, and nothing to get wrong with several screens.

- [x] **P1. Personality: three traits and their roll** (done 2026-11-30, by agent `logic`; round 34)
  - Why: spec section 6, "three traits rolled once at first run and
    saved: lazy, playful, shy". This is only the thing itself and its
    roll; nothing uses it yet.
  - Files: new `deskcat/personality.py`, new `tests/test_personality.py`.
    No other file.
  - Steps: a small frozen class `Personality(lazy, playful, shy)`; each
    must be a real number from 0.0 to 1.0 (not a bool, not nan, not
    infinite), else `ValueError` naming the trait, in the way
    `brain._number` refuses. `roll(rng)` returns one from three
    `rng.random()` calls in the order lazy, playful, shy. `to_dict()`
    gives `{"lazy": .., "playful": .., "shy": ..}`. `from_dict(found)`
    gives a `Personality`, or None for anything that is not a dict
    holding three good numbers under those names (other keys are
    ignored); it never raises.
  - Tests: the same seed gives the same cat and two seeds differ; every
    rolled trait is inside 0.0 to 1.0; each bad value is refused for
    each trait (below 0, above 1, nan, infinity, True, a string, None);
    `from_dict(to_dict())` gives an equal cat; `from_dict` gives None
    for a missing key, a bad number, a list, None, and does not raise;
    the class cannot be changed after it is made. The test that keeps
    window libraries out of the logic picks the new file up by itself.
  - Done when: the full suite passes and no file outside the two was
    touched.
  - Done: `Personality` is a frozen dataclass; `roll` and `from_dict`
    are classmethods (`Personality.roll(rng)`, `Personality.from_dict(found)`),
    `to_dict()` a method; the names of the traits are in `TRAITS`. The
    whole numbers 0 and 1 are taken and kept as given. One question,
    `0 <= value <= 1`, refuses nan and the infinities too. 90 new tests
    (735 to 825); 11 mutation checks by the agent, each seen to fail
    and put back. Checked by the main agent: both files read, the
    suite run (846 with F1's tests).

- [x] **P2. Personality: the weights listen to the traits** (done 2026-11-30, by agent `logic`; round 34, after P1 was checked)
  - Why: a lazy cat naps more and a playful one walks more (spec
    section 6). Only the weights here; the brain carrying its
    personality from tick to tick is item P4.
  - Files: `deskcat/brain.py` (`Brain.weights` only), `tests/test_brain.py`.
  - Steps: `Brain.weights(energy, hour, personality=None)`. With None the
    result is exactly as today. With one: the sleep weight is times
    (0.5 + lazy) and the wander weight times (0.5 + playful); idle is
    as it is; `shy` changes nothing. The two rules come first and are
    not scaled: energy below `TIRED` gives sleep alone, and a rested
    cat by day gives sleep 0.0. `tick` is not changed.
  - Tests: None and a 0.5 cat give the same weights as today, at
    several energies and hours; lazy 1.0 gives one and a half times the
    sleep weight and lazy 0.0 half; the same for playful and wander;
    shy 0.0 and 1.0 change nothing; the tired rule and the rested-by-day
    rule hold for the laziest and the least lazy cat; every test that
    exists passes unchanged.
  - Done when: the full suite passes; only the two files changed.
  - Done: `Brain.weights(energy, hour, personality=None)`; 13 new test
    cases, none that existed changed; 8 mutation checks by the agent
    (lazy unused, playful unused, the two swapped, shy used, 1 + trait,
    idle scaled, the tired rule scaled, lazy added), each seen to fail
    and put back. Checked by the main agent: the change read, the suite
    run (881 passed).
  - Left as it is: `weights` does not ask whether what it is handed is
    a `Personality`; a wrong thing raises `AttributeError`. P4 decides
    where that is asked.

- [x] **P3. Personality: kept in the save file** (done 2026-11-30, by agent `platform`, outside its role; round 34, after P1 was checked and after F1)
  - Why: the roll happens once, so it has to be remembered (spec
    sections 6 and 10).
  - Files: `deskcat/store.py`, `tests/test_store.py`.
  - Steps: `State.personality: Personality | None = None`. `load` reads
    `"traits"` with `Personality.from_dict` (missing or bad: None, the
    other fields kept, nothing raised). `save` writes `"traits"` with
    `to_dict()`, or leaves the key out when there is none. `VERSION`
    stays 1: an old file loads as before.
  - Tests: save then load gives the same personality; a file without
    `"traits"` loads with None and all other fields as before; a bad
    `"traits"` (a list, a string, one trait missing, one out of range,
    NaN in the file) gives None and keeps the other fields; a state
    with no personality is saved without the key; the state handed to
    `save` is not changed.
  - Done when: the full suite passes; only the two files changed.
  - Done: `State.personality`; `load` reads `"traits"` through
    `Personality.from_dict`; `save` writes `"traits"` last in the file
    and leaves it out for a cat without one. 22 new tests; mutation
    checks by the agent (load not reading, load trusting the file, save
    writing null, save never writing, save changing the state), each
    seen to fail and put back. Checked by the main agent: the change
    read, the suite run.
  - Left as it is: a whole number in the file (0 or 1) stays a whole
    number; a state holding something that is not a `Personality`
    makes `save` raise before anything is written (no test: nothing
    can put one there).
  - Seen while checking, for P5: `Loop` keeps the loaded state and
    saves that same one, so a personality in it is written again by
    itself on every save; only the roll is missing.

- [x] **F1. Windows: is an app full screen?** (done 2026-11-30, by agent `platform`; round 34; never run on Windows)
  - Why: spec section 2, "hides automatically when an app is full
    screen (video, games, presentations)". This is only the question;
    the cat acting on the answer is item F2.
  - Files: new `deskcat/windows/fullscreen.py`, new
    `tests/test_windows_fullscreen.py`. No other file; nothing is wired.
  - Steps: `app_is_full_screen()` returns True or False. It calls
    `ctypes.windll.shell32.SHQueryUserNotificationState` with a
    `ctypes.c_int` by reference; the call's own result is 0 when it
    worked. True for the states 2, 3 and 4 (named constants, with the
    list above in a comment); False for every other state, and False
    when the call says it failed or cannot be made (`OSError`,
    `AttributeError`). It never raises: it will run inside a Tk
    callback, and a cat that cannot tell stays on screen.
  - Tests: with a made-up `windll` in place of the real one (the way
    `tests/test_windows_window.py` stands in for Windows; no test may
    need a PC): each of the states 1 to 7 gives the answer above; a
    failed call gives False; a `windll` without `shell32`, and a call
    that raises `OSError`, give False; the number is asked for again on
    every call (nothing is remembered).
  - Done when: the full suite passes on this Mac; no file outside the
    two was touched. Never run on Windows: a line for the owner's look
    is added to W3k by the main agent with item F2.
  - Done: `app_is_full_screen()` in `deskcat/windows/fullscreen.py`,
    with the states named (`_BUSY`, `_DIRECT3D_FULL_SCREEN`,
    `_PRESENTATION_MODE`). 21 new tests; mutation checks by the agent
    for the failed call, the `AttributeError`, the `OSError`, state 4
    and remembering the answer, each seen to fail and put back. Checked
    by the main agent: both files read, the suite run (846 passed).
  - Believed until a PC shows it, for the line in W3k (with F2): a
    misspelt name of the call would give False for ever and no error;
    what Windows leaves in the number after a failed call is not
    known; state 2 may also come from a full-screen window that cannot
    be seen (an overlay), which would hide the cat for no reason one
    can see.

Round 34 ended 2026-11-30 with P1, P2, P3 and F1 done (881 tests).
Round 35, on the owner's word the same day ("let the logic handle the
task of brain carrying the personality ... and the platform one handle
the task you mentioned"): `logic` takes P4 then P5a; `platform` takes
F2a then F2b. No file is shared between the two.

Decided before round 35 went out:
- The brain is told once who it is, when it is made, and asks nobody
  again. What it is handed must be a `Personality` or None; anything
  else is refused there with `ValueError`, so `weights` never meets a
  wrong thing in the middle of a tick (the question left open by P2).
- F2 was first named as "the app asks and keeps the answer" and "the
  cat hides". Asking with nothing done about the answer is no piece of
  work, so the cut is now: F2a the window can be hidden (the window's
  file), F2b the app asks once a second and hides or shows (the app's
  file).
- Hidden means the window is taken off the screen (`withdraw`) and
  put back with `show()`. The cat goes on living meanwhile: it is
  ticked and saved as always. Pausing a hidden cat (spec section 11)
  is a later item.
- A cat that is held is not hidden: its window would go from under
  the pointer and the letting-go would never arrive. It is hidden a
  second after it is put down.
- The question rides on the look the app already takes once a second
  (`watch` in `deskcat/windows/app.py`), after the stop file: a cat
  asked to go, goes, hidden or not.

- [x] **P4. Personality: the brain carries it** (done 2026-11-30, by agent `logic`; round 35)
  - Why: `Brain.weights` listens to a personality (P2), but `tick`
    never hands it one. After this a brain made with a personality
    draws its next state with it, every time.
  - Files: `deskcat/brain.py`, `tests/test_brain.py`.
  - Steps: `Brain(rng, personality=None)`; kept, and readable as
    `brain.personality`. Anything that is neither None nor a
    `Personality` is refused with `ValueError` as the brain is made.
    `tick` passes it to `weights`. Nothing else changes: `Brain(rng)`
    draws exactly as before.
  - Tests: a brain without one, and one with 0.5 everywhere, go
    through the same states with the same times as before for the
    same seed; `tick` hands the brain's own personality to `weights`
    (seen directly, not guessed from luck); over the same seeds the
    laziest cat sleeps more often than the least lazy one, and the
    most playful one walks more often than the least; a wrong thing
    (a dict, a number, a string) is refused when the brain is made;
    every test that exists passes unchanged.
  - Done when: the full suite passes; only the two files changed.
  - Done: `Brain(rng, personality=None)`, `brain.personality` (read
    only), the refusal before anything is drawn, and the one call in
    `tick`. 10 new test cases; the tests that existed are untouched
    (their helpers `brain`, `after_idle` and `run` take a personality
    now, with None as before). 7 mutation checks by the agent (refusal
    off, refused only after the first draw, a dict let in, `tick` not
    handing it over, not kept, one more draw as it is made, settable
    later), each seen to fail and put back. Checked by the main agent:
    the change read, the suite run (896 passed).

- [x] **P5a. Personality: the cat hands it to its brain** (done 2026-11-30, by agent `logic`; round 35, after P4 was checked)
  - Why: the app makes a `Cat`, never a `Brain`. This is the one step
    between the two; the roll at the first start is item P5b.
  - Files: `deskcat/cat.py`, `tests/test_cat.py`.
  - Steps: `Cat(world, rng, energy=100.0, personality=None)` hands it
    to its `Brain`; readable as `cat.personality`. Nothing else
    changes: a cat made as before behaves as before.
  - Tests: the cat's brain has the personality the cat was given, and
    None when none was given; `cat.personality` says the same; a wrong
    thing is refused when the cat is made (the brain's refusal comes
    through); every test that exists passes unchanged.
  - Done when: the full suite passes; only the two files changed.
  - Done: `Cat(world, rng, energy=100.0, personality=None)`;
    `cat.personality` reads the brain's, so there is one keeper. 5 new
    test cases, none that existed changed; that the brain has it is
    shown by the weights it offers at its first choice, not by reading
    inside the cat. 5 mutation checks by the agent (not handed on, kept
    by the cat only, the refusal swallowed, always None, settable
    later), each seen to fail and put back. Checked by the main agent:
    the change read, the suite run.

- [x] **F2a. Windows: the cat's window can be hidden** (done 2026-11-30, by agent `platform`; round 35; never run on Windows)
  - Why: to hide while an app is full screen (spec section 2) the
    window must be able to go and come back. Only the window here.
  - Files: `deskcat/windows/window.py`, `tests/test_windows_window.py`.
  - Steps: `CatWindow.hide()` takes the window off the screen
    (`withdraw`); `show()` brings it back as it does today. Nothing
    else is lost by hiding: the frame, the place, the hand and the
    menu are as they were. Hiding twice, and hiding a window that was
    never shown, do no harm.
  - Tests (against the fake tkinter of that test file): `hide()`
    withdraws; `show()` after it brings the window back; the frame
    already shown is not drawn again after hide and show; `move_to`
    and `show_frame` still work while hidden; hide twice and hide
    before show raise nothing.
  - Done when: the full suite passes; only the two files changed.
    Never run on Windows.
  - Done, with one change to the steps, accepted by the main agent:
    hiding is a function of the file, `hide(window)`, and not a method
    `CatWindow.hide()`. A test that exists holds the Windows window to
    the same public methods as the macOS one, and the macOS window is
    not touched any more; `tk_root(window)` is a function for the same
    reason. `show()` is as it was. 5 new tests, none that existed
    changed; mutation checks by the agent (hide doing nothing, making
    an icon of it, forgetting the frame, forgetting hand and menu,
    skipping a second hide, being a method), each seen to fail and put
    back. Checked by the main agent: the change read, the suite run.
  - For the owner's look (W3k, with F2b): the cat coming back may
    take the keyboard; whether it is still on top and see-through
    after it was away.

- [x] **F2b. Windows: the cat hides while an app is full screen** (done 2026-11-30, by agent `platform`; round 35, after F2a was checked; never run on Windows)
  - Why: spec section 2, "hides automatically when an app is full
    screen (video, games, presentations)".
  - Files: `deskcat/windows/app.py`, `tests/test_windows_app.py`.
  - Steps: in `watch` (once a second), after the stop file is dealt
    with: ask `app_is_full_screen()` (F1). When the answer turns to
    yes and the cat is not held (`loop.cat.held`), `hide(window)`
    (the function of F2a);
    when it turns to no, `window.show()`. Only on a change: a cat that
    is hidden is not hidden again every second, and a cat that is
    there is not shown again. A held cat is hidden at the first look
    after it is put down. The cat is ticked and saved as always while
    hidden. The look at the work area goes on as before, hidden or
    not.
  - Tests (with the fakes of that test file, and `app_is_full_screen`
    replaced; no test needs a PC): full screen is seen within a second
    and the window hidden once, however long it lasts; when it ends
    the window is shown once; a held cat stays until it is put down
    and is hidden then; a stop file is obeyed while the cat is hidden,
    with the save; the ticks go on while hidden; with no full screen
    ever, hide is never called and every test that exists passes
    unchanged.
  - Done when: the full suite passes; only the two files changed.
    Never run on Windows: the main agent adds a line to W3k with it.
  - Done: `watch` asks after the stop file and before the work area,
    and hides or shows only on a change; `loop.cat.held` is read only
    when full screen is seen. Chosen by the agent where the item left
    it open, and accepted: the question comes before the return for a
    work area that cannot be read, so a screen that is changing for
    that very app neither keeps the cat on top nor keeps it away. 9
    new tests, none that existed changed; ten mutation checks by the
    agent (never hides, hides every second, a held cat hidden, shown
    every second, never comes back, the question before the stop file,
    the question after the work area, among them), each seen to fail
    and put back. Checked by the main agent: the change read, the
    suite run (910 passed). Lines 27 to 31 of W3k are the owner's look
    at it.

Round 35 ended 2026-11-30 with P4, P5a, F2a and F2b done (910 tests).
The Windows cat now hides for a full-screen app. A personality is
still not rolled by anything: a cat started today has none and
behaves as before.

Round 36, on the owner's word the same day ("first start rolls the
personality ... for logic and the hidden cat rests ... for platform"):
one item each, the two the owner named. `logic` takes P5b, `platform`
takes F3. No file is shared.

Decided before round 36 went out:
- "The first start rolls a personality" is two things, and was cut in
  two before it went out: the saved personality reaches the cat (P5b,
  now), and a cat without one is rolled (P5c, next). Tried by the main
  agent first, on a copy put back afterwards: with the roll in
  `Loop.start`, six tests that exist fail, each because it compares a
  whole saved state and now finds a personality in it (four in
  `tests/test_loop.py`, counting one with two cases as two; one in
  `tests/test_menu.py`). Changing tests that exist is a piece of work
  of its own and goes with P5c, where they are named.
- For P5c, which generator rolls: one of its own, seeded from a twin
  of the loop's generator (a copy of its state), so the loop's own is
  not moved by the roll and every draw after it is as before, the same
  seed still gives the same cat, and the traits are not the very
  numbers the cat's first idle is drawn from.
- A hidden cat rests by not being ticked. Nothing new is needed in the
  loop: a gap between two ticks longer than `LONGEST_TICK` is already
  counted as rest (`Loop.tick`), then one ordinary tick follows. So
  the app only has to stop its tick timer while the window is away and
  tick once as it comes back, before it is shown, so that the cat is
  drawn where it is and not where it was.
- The look once a second (`watch`) goes on while hidden: it is what
  brings the cat back, and what obeys the stop file. Nothing is saved
  by the clock while hidden (nothing changes); the save at the end
  comes as always.

- [x] **P5b. Personality: the saved one reaches the cat** (done 2026-11-30, by agent `logic`; round 36; first part of "the first start rolls", cut in two on 2026-11-30 before it went out)
  - Why: the file can keep a personality (P3) and the cat can take
    one (P5a), but `Loop.start` hands none over. After this a cat
    whose file has traits is that cat again on every start.
  - Files: `deskcat/loop.py`, `tests/test_loop.py`.
  - Steps: in `Loop.start`, the loaded `state.personality` goes to
    `Cat(...)`. Nothing is rolled: a file without traits gives a cat
    without a personality, as today, and its file stays without the
    key. Nothing else changes.
  - Tests: a file with traits gives a cat with exactly those
    (`loop.cat.personality`); a file without, or no file, gives None;
    the traits are still in the file after a save by the clock, after
    a new name and after quit, and a second loop on that file has the
    same cat; bad traits in the file give a cat without one and stop
    nothing; every test that exists passes unchanged.
  - Done when: the full suite passes; only the two files changed.
  - Done: one line in `Loop.start`. 9 new test cases, none that
    existed changed; 4 mutation checks by the agent (not handed to the
    cat, a cat without one given one, always the same one whatever
    the file says, the traits dropped from what is saved), each seen
    to fail and put back. Checked by the main agent: the change read,
    the suite run.
  - For P5c: the new test
    `test_a_file_without_traits_and_no_file_give_a_cat_without_a_personality_and_none_is_rolled`
    holds that nothing is rolled, so it is a seventh test the roll
    will change.

- [x] **F3. Windows: a hidden cat rests** (done 2026-11-30, by agent `platform`; round 36; never run on Windows)
  - Why: spec section 11, "pauses completely when hidden". Since F2b
    the hidden cat is still worked out and drawn ten times a second
    behind a video or a game, for nobody.
  - Files: `deskcat/windows/app.py`, `tests/test_windows_app.py`.
  - Steps: when `watch` hides the window, the tick that is waiting is
    taken back and none is set. A `set_timer` from the driver while
    hidden sets none either, but its rate is the one used afterwards.
    When the window comes back: one tick first (the loop counts the
    time away as rest and puts the cat where it is), then `show()`,
    and from then on exactly one tick is waiting again, as before.
    `watch` itself goes on every second while hidden. The cat's own
    files are not changed: no new method on the loop or the driver.
  - Tests (with the fakes of that test file): no tick comes while
    hidden, however long; `watch` still comes every second, and a
    stop file is obeyed while hidden, with the save; a `set_timer`
    while hidden sets no tick; on the way back the tick comes before
    `show()`, and after it there is exactly one tick waiting, never
    two or none, at the rate the cat asks for; with the real loop, a
    cat hidden for ten minutes has rested (more energy) and has not
    walked ten minutes' worth. One test of F2b says the opposite, that
    the ticks go on while hidden: that one is rewritten to say this,
    and named in the report. Every other test that exists passes
    unchanged.
  - Done when: the full suite passes; only the two files changed.
    Never run on Windows.
  - Done: on hiding, `watch` takes the waiting tick back; `set_timer`
    while hidden keeps the rate and sets no tick; on the way back
    `hidden` is cleared, then one tick, then `show()`. Chosen by the
    agent and accepted: `hidden` is cleared before that tick, so a
    rate the driver asks for during it does set a timer. The F2b test
    `test_a_hidden_cat_is_ticked_moved_drawn_and_saved_as_always` is
    now `test_a_hidden_cat_is_not_ticked_moved_drawn_or_saved_however_long_it_lasts`;
    4 new tests, no other test changed; nine mutation checks by the
    agent (ticks going on while hidden, a timer set while hidden, show
    before the tick, two timers on the way back, among them), each
    seen to fail and put back. Checked by the main agent: the code
    read, the suite run (923 passed).
  - Worth knowing: a cat hidden for under two seconds (`LONGEST_TICK`)
    has not rested, the gap is played as one step; the tick on the way
    back also saves if a minute has passed. With this the note under
    F2b, "the cat goes on living meanwhile", is no longer so, and line
    27 of W3k was reworded: the cat comes back where it was.

Round 36 ended 2026-11-30 with P5b and F3 done (923 tests).

Round 37, on the owner's word the same day ("logic is going to get
... first start rolls the personality and platform ... cat rests
while the screen is locked"): one item each. `logic` takes P5c,
`platform` takes F4a. No file is shared.

Decided before round 37 went out:
- The roll is saved with the next save, as everything is (within a
  minute by the clock, at a new name, at quit), and not at once: a
  save inside `start` would be a new thing with tests of its own. A
  cat that dies in its first minute is rolled again at the next
  start; nobody has met it yet.
- The generator of the roll, as decided in round 36: a twin of the
  loop's generator is made from its state, one number is taken from
  the twin, and a fresh generator seeded with that number rolls. The
  loop's own generator is not moved. This asks that the loop's
  generator is a `random.Random` (it has `getstate`); both apps hand
  it one.
- "The cat rests while the screen is locked" is two things and was
  cut in two before it went out: the question (F4a, the file that
  asks Windows), and the app acting on it (F4b, the app's file). Only
  the question now.
- Locked is state 1 of F1's list ("a screen saver is displayed, the
  machine is locked, or a nonactive Fast User Switching session is in
  progress"; Microsoft Learn, read 2026-11-30). It is a question of
  its own, `screen_is_locked()`, beside `app_is_full_screen()`, which
  keeps its meaning and its tests. For F4b: the app treats a yes to
  either the same way, the window away and no ticks (F2b and F3), so
  nothing new is built for the rest itself.

- [x] **P5c. Personality: a cat without one is rolled at its start** (done 2026-11-30, by agent `logic`; round 37; second part of "the first start rolls", cut off 2026-11-30)
  - Why: spec section 6, "three traits rolled once at first run and
    saved". Everything else is there (P1 to P5b); this is the roll.
  - Files: `deskcat/loop.py`, `tests/test_loop.py`, and
    `tests/test_menu.py` for the one test named below.
  - Steps: in `Loop.start`, when the loaded state has no personality,
    one is rolled with the generator decided above and put into the
    state before the cat is made, so the cat has it and the next save
    writes it. A state that has one is left as it is. The loop's own
    generator must draw exactly what it drew before.
  - Tests that exist and change, only by the personality they now
    find (nothing else in them is touched, and each is named in the
    report): in `tests/test_loop.py`
    `test_a_save_happens_after_a_minute_by_the_clock_and_not_before`
    (two cases), `test_quit_saves_and_the_file_reloads_to_the_same_cat`,
    `test_a_new_name_is_kept_and_saved_at_once_and_survives_a_restart`,
    `test_a_new_name_before_start_or_after_quit_does_nothing`, and
    P5b's `test_a_file_without_traits_and_no_file_give_a_cat_without_a_personality_and_none_is_rolled`
    (it now says the opposite: one is rolled); in `tests/test_menu.py`
    `test_settings_asks_with_the_name_it_has_and_keeps_and_saves_the_one_typed`.
    If any other test fails, stop and say which.
    Added the same day, after the agent stopped and said which: an
    eighth, P5b's
    `test_bad_traits_in_the_file_give_a_cat_without_a_personality_and_stop_nothing`
    (six cases). It holds that bad traits give a cat without a
    personality; with the roll such a cat is rolled again, as decided
    when phase 2 was opened ("one bad number drops all three and the
    cat is rolled again"). It now says that, and still that nothing is
    stopped. Missed by the main agent: the try in round 36 was made
    before P5b's tests existed.
  - New tests: a first start (no file, and a file without traits)
    gives a cat with a personality; the same seed gives the same one
    and another seed another; it is in the file after the next save
    and a second loop on that file has the same cat, not a new roll;
    a file with traits is never rolled over; the loop's generator
    draws the same numbers after `start` as it did before this item
    (a start with traits in the file and one without leave it in the
    same place); the traits are not the first numbers the loop's
    generator gives.
  - Done when: the full suite passes; only the three files changed.
  - Done: `_rolled(rng)` in `deskcat/loop.py` (the twin, one number
    from it, a fresh generator seeded with that) and the roll in
    `Loop.start`; nothing is saved there. The agent stopped once, with
    the roll taken back out and the suite green, to say that an eighth
    test failed, and went on when it was named above. Tests changed,
    each only by the personality it now finds:
    `test_a_save_happens_after_a_minute_by_the_clock_and_not_before`,
    `test_quit_saves_and_the_file_reloads_to_the_same_cat`,
    `test_a_new_name_is_kept_and_saved_at_once_and_survives_a_restart`,
    `test_a_new_name_before_start_or_after_quit_does_nothing` (it now
    starts from a file with traits, so its byte-for-byte comparison
    still holds), P5b's two, renamed
    `..._give_a_cat_that_is_rolled_a_personality` and
    `..._are_rolled_over_whole_and_stop_nothing`, and in
    `tests/test_menu.py`
    `test_settings_asks_with_the_name_it_has_and_keeps_and_saves_the_one_typed`
    (one line). 5 new tests. 8 mutation checks by the agent (no roll,
    rolled over traits that are there, rolled with the loop's own
    generator, rolled with the twin itself, the seed taken from the
    loop's generator, the twin not set, a constant seed, not put into
    the state), each seen to fail and put back. Checked by the main
    agent: the changes read, the suite run (957 passed).

- [x] **F4a. Windows: is the screen locked?** (done 2026-11-30, by agent `platform`; never run on Windows; round 37; first part of "the cat rests while the screen is locked", cut in two on 2026-11-30 before it went out)
  - Why: spec section 11, "pauses completely when hidden or when the
    screen is locked". Only the question here; the app acting on it is
    F4b.
  - Files: `deskcat/windows/fullscreen.py`,
    `tests/test_windows_fullscreen.py`. Nothing is wired.
  - Steps: `screen_is_locked()` returns True for state 1 and False
    for every other, and False when Windows cannot be asked or says
    the call failed; it never raises and remembers nothing, like
    `app_is_full_screen()`. The asking is shared by the two so that
    it is written once; `app_is_full_screen()` answers exactly as
    before. State 1 gets a name, and the file's opening words say
    that it now asks two things.
  - Tests: each of the states 1 to 7 (and a number Windows never
    gives) gets the right answer from `screen_is_locked()`; a failed
    call, no `windll`, no `shell32`, no such call and an `OSError`
    give False; asked again on every call; no state is both locked
    and full screen; every test that exists passes unchanged.
  - Done when: the full suite passes; only the two files changed.
    Never run on Windows.
  - Done: the asking is in one private `_state()` (the number, or
    None when Windows could not be asked); `screen_is_locked()` and
    `app_is_full_screen()` both read it; state 1 is `_NOT_PRESENT`.
    29 new tests; the 21 of F1 untouched. Seven mutation checks by the
    agent (the failed call, the `AttributeError`, the `OSError`,
    locked for busy too, never locked, None taken for locked, the
    state remembered), each seen to fail and put back. Checked by the
    main agent: the file read, the suite run.
  - For the owner's look (W3k, with F4b): state 1 is also a screen
    saver and another user's session, not only a lock.

Round 37 ended 2026-11-30 with P5c and F4a done (957 tests). The
personality is complete as far as it can act today: rolled at the
first start, saved, kept, and heard by the brain (lazy: more naps;
playful: more walks; shy: nothing until hiding exists). "Adopt a new
cat" (spec section 6) is not built.

Round 38, on the owner's word the same day ("the platform is going
to get app rests the cat on a lock screen and the logic ... the tired
cat walks slower"): one item each. `platform` takes F4b, `logic`
takes E1a. No file is shared.

Decided before round 38 went out:
- A locked screen is treated exactly like a full-screen app: the
  window away, no ticks, one tick and `show()` on the way back (F2b
  and F3). One question in `watch` becomes "full screen or locked";
  nothing else is built. Hiding the window behind a lock screen
  changes nothing one can see; it is done so that there is one path
  and not two.
- "A tired cat walks slower" is two things and was cut in two before
  it went out: the world can walk at a pace (E1a, now), and the cat
  picks the pace from its energy (E1b, next). The second will move
  where cats stand in tests that exist, wherever one walks with
  little energy; which tests is found by a try right before E1b goes
  out, not now (the lesson of P5c).
- The pace is a number the walk is multiplied by: 1.0 is the walk as
  it is. It must be a real number above 0: a pace of 0 would be a cat
  that never arrives. Above 1 is allowed; a run and a kitten will
  want it later.
- For E1b: full pace at energy 50 and above, falling evenly to 0.6 at
  energy 20 (`Brain.TIRED`) and below. Not lower: the slowest walk,
  0.6 x 60 = 36 points a second, must stay above `Brain.WANDER_PACE`
  (30), or a walk across all of the ground would not arrive in its
  time (item 14h).

- [x] **F4b. Windows: the cat rests while the screen is locked** (done 2026-11-30, by agent `platform`; never run on Windows; round 38; second part, needs F4a)
  - Why: spec section 11, "pauses completely when hidden or when the
    screen is locked". A cat ticked ten times a second behind a lock
    screen works for nobody.
  - Files: `deskcat/windows/app.py`, `tests/test_windows_app.py`.
  - Steps: in `watch`, the one question "is an app full screen?"
    becomes "is an app full screen, or is the screen locked?"
    (`screen_is_locked()` of F4a). Everything after it is as it is:
    hidden once, no ticks, a held cat stays, one tick and `show()` on
    the way back. Going from locked straight to full screen, or the
    other way, is no change: the cat stays away and nothing is hidden
    or shown twice. The comments say both reasons.
  - Tests (with the fakes of that file, both questions replaced): a
    locked screen is seen within a second, the window is hidden once
    and no tick comes; when it is unlocked, one tick, then `show()`,
    and one timer again; locked then full screen then neither hides
    once and shows once; a stop file is obeyed while locked, with the
    save; with the real loop a cat locked away for ten minutes has
    rested; with neither ever, nothing is hidden. Every test that
    exists passes unchanged.
  - Done when: the full suite passes; only the two files changed.
    Never run on Windows: the main agent adds a line to W3k with it.
  - Done: `watch` asks `app_is_full_screen() or screen_is_locked()`
    and calls the answer `away`; the rest is F2b and F3 as they were.
    Chosen by the agent and accepted: the lock is asked only when full
    screen says no, so Windows is asked at most twice a second. 8 new
    tests, none that existed changed; six mutation checks by the agent
    (the lock not asked, only the lock asked, "and" for "or", "the two
    differ", a held cat hidden when locked, ticks going on behind a
    lock), each seen to fail and put back. Checked by the main agent:
    the change read, the suite run (1003 passed). Lines 32 and 33 of
    W3k are the owner's look at it.
  - Worth knowing: one of the agent's mutation checks passed the first
    time on a compiled file left from the run before, and failed as it
    should when done again. Two edits of a file within the same second
    can leave Python running the old one.

- [x] **E1a. The world can walk at a pace** (done 2026-11-30, by agent `logic`; round 38; first part of "a tired cat walks slower", cut in two on 2026-11-30 before it went out)
  - Why: spec section 6, energy, "effect when low: sleeps more, walks
    slower". v1 built the sleep. For the walk the world must first be
    able to walk at something other than its one speed. Nothing uses
    it yet.
  - Files: `deskcat/world.py`, `tests/test_world.py`.
  - Steps: `World.walk_toward(target_x, seconds, pace=1.0)`: the step
    is `WALK_SPEED * pace * seconds`. `pace` must be a real number
    above 0 (not a bool, not nan, not infinite), else `ValueError`, in
    the way `_number` refuses; it is checked on every call, also when
    the cat is in the air or no time passes. Without it the walk is
    exactly as it is.
  - Tests: at pace 0.5 the cat covers half the ground in the same
    time, and at 2.0 twice; it still never passes the target and still
    says True on arriving; many small steps and one large step at the
    same pace end in the same place; pace 1.0 and no pace are the
    same; each bad pace is refused (0, below 0, nan, infinity, True, a
    string, None), also in the air; every test that exists passes
    unchanged.
  - Done when: the full suite passes; only the two files changed.
  - Done: `World.walk_toward(target_x, seconds, pace=1.0)`; a bad pace
    is refused on every call. 38 new test cases, none that existed
    changed; 7 mutation checks by the agent (the pace unused, the pace
    dividing, 0 let in, only the kind checked, only "above 0" checked,
    no check, checked only when the cat walks), each seen to fail and
    put back. Checked by the main agent: the change read, the suite
    run.

Round 38 ended 2026-11-30 with F4b and E1a done (1003 tests).

Round 39, on the owner's word the same day ("we are going to assign
E1B for the logic agent and S1 to platform one"), in the chat
`fun-shi-v2-alt` with two agents of its own: one item each. Both
named items were a little too big and were cut before they went out;
each agent takes the first part. `logic` takes E1b, `platform` takes
S1a. No file is shared.

Decided before round 39 went out:
- E1b as it was named was two things: the rule for the pace, and the
  cat handing the pace to its walk. A try on 2026-11-30 (the hand-over
  put into `deskcat/cat.py`, the suite run, the file put back) showed
  that the second moves three tests that exist, all in
  `tests/test_loop.py` (their cat has energy 40):
  `test_one_tick_moves_the_window_and_updates_the_frame`,
  `test_a_gap_of_two_seconds_is_still_one_step_and_anything_longer_is_time_away`,
  `test_a_clock_that_stands_still_or_goes_back_moves_nothing_and_the_cat_carries_on_from_there`.
  So: E1b is the rule alone, used by nothing, and no test that exists
  moves; E1c is the hand-over, with those three tests.
- The rule lives on the cat, as `Cat.pace_at(energy)`: the cat is the
  one place that knows both the energy and the brain's `TIRED`. Not in
  `needs.py` (it would have to know the brain) and not in the world
  (it knows no energy).
- S1 is cut into S1a to S1f, listed under "Not sent yet" below.
- How Windows is told to start the cat: one text value named
  `DeskCat` under the user's own Run key in the registry,
  `HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Run`,
  holding the command to run. Read and written with Python's own
  `winreg`. Chosen over a shortcut in the Startup folder (Python has
  no way of its own to write a shortcut, and it would be a file made
  outside the cat's folder) and over the Task Scheduler (a second
  program to call and far more to get wrong): one value, for this
  user only, no administrator rights, gone when the value is deleted,
  and Windows lists it under Task Manager's "Startup apps", where the
  user can switch it off too. Written from what the main agent knows
  of Windows; nothing was looked up online for it, and none of it has
  run on a PC, so it gets a line in the list of W3k when it is wired
  (S1f).
- "Starts at login" means for now: the value is there and holds some
  text. Whether the text still points at this folder (a cat that was
  moved) is asked when the command is built (S1c).

- [x] **E1b. The rule for the pace: `Cat.pace_at(energy)`** (done 2026-11-30, by agent `logic`; round 39; first part of "the cat picks its pace from its energy", cut in two on 2026-11-30 before it went out; needs E1a)
  - Why: spec section 6, energy, "effect when low: sleeps more, walks
    slower". E1a gave the world a pace. This is the rule that turns an
    energy into a pace. Nothing uses it yet (E1c).
  - Files: `deskcat/cat.py`, `tests/test_cat.py`.
  - Steps: a static method `Cat.pace_at(energy)` and two numbers on
    the class, `RESTED_PACE_FROM = 50.0` and `SLOWEST_PACE = 0.6`.
    1.0 at energy 50 and above; `SLOWEST_PACE` at `Brain.TIRED` (20)
    and below; between the two a straight line (35 gives 0.8). What
    is not a real number (a bool, nan, infinity, a string, None) is
    refused with `ValueError`, as `Brain.weights` refuses its energy.
    `_think` is not touched: the cat walks as it does.
  - Tests: 1.0 at 50, 75 and 100; 0.6 at 20, 10 and 0; 0.8 at 35; the
    line is even (the same rise for each point of energy between 20
    and 50) and never falls as energy rises; an energy below 0 or
    above 100 still gives 0.6 and 1.0; for every whole energy from 0
    to 100 the pace times `World.WALK_SPEED` is above
    `Brain.WANDER_PACE` (a slow walk still arrives in its time); the
    low end follows `Brain.TIRED`; each bad energy is refused; every
    test that exists passes unchanged.
  - Done when: the full suite passes; only the two files changed.
  - Done: `Cat.pace_at(energy)`, a static method, with
    `Cat.RESTED_PACE_FROM` (50.0) and `Cat.SLOWEST_PACE` (0.6); the
    low end is read from `Brain.TIRED`. The refusal is `Energy`'s
    own (`Energy(energy).value`), so an energy outside 0 to 100 is
    first brought inside it. 19 new test cases, none that existed
    changed (one import line in the test file grew). Seven mutation
    checks by the agent (the top corner at 60, the top cap gone, the
    floor at 0.5, the floor gone, a curved line, a plain 20 for
    `Brain.TIRED`, the refusal off), each seen to fail and put back.
    Checked by the main agent: the change read, the suite run.

- [x] **S1a. Windows: does the cat start at login?** (done 2026-11-30, by agent `platform`; round 39; first part of S1, cut on 2026-11-30 before it went out; never run on Windows)
  - Why: spec section 9, the toggle "start at login". Before a switch
    can be shown it must be known which way it stands. Only the
    question is built; nothing asks it yet.
  - Files: new `deskcat/windows/startup.py`, new
    `tests/test_windows_startup.py`.
  - Steps: `starts_at_login()`: opens the Run key above under
    `winreg.HKEY_CURRENT_USER` for reading only, asks for the value
    `DeskCat` (the key's path and the value's name are two named
    constants in the module), and says True when it is there as text
    that is not empty. False when the value or the key is missing,
    when the value is not text or is empty, when Windows refuses
    (any `OSError`), and when there is no `winreg` at all (not
    Windows). `winreg` is loaded inside the function, not at the top:
    a Mac has none. The key that was opened is closed again, also
    when the question fails. Asked each time, nothing remembered.
    Never raises.
  - Tests: with a fake `winreg` put into `sys.modules` (no real
    registry is touched): True for a text value; False for no value,
    no key, an empty text, a value that is not text, an `OSError`
    from the open and from the question; False with no `winreg`; the
    key asked for is the user's Run key and the right is read only;
    the value asked for is `DeskCat`; the key is closed in each case
    where it was opened; asked twice it asks Windows twice; every
    test that exists passes unchanged.
  - Done when: the full suite passes; only the two new files exist,
    nothing else changed.
  - Done: `deskcat/windows/startup.py` with `RUN_KEY`, `VALUE_NAME`
    and `starts_at_login()`; the key is opened with `KEY_READ` in a
    `with`, which closes it. 21 new test cases over a fake `winreg`
    in `sys.modules`; no file that existed changed. Twelve mutation
    checks by the agent (the missing value, the missing key, another
    `OSError`, no `winreg`, the empty text, the value that is not
    text, the close, the right, the value's name, the key's path,
    the machine's key for the user's, an answer remembered), each
    seen to fail and put back. Checked by the main agent: both files
    read, the suite run.
  - Known and left: a text of spaces only counts as "starts"; what
    the text says is not looked at (S1c). The fake's numbers and
    errors are written from memory of `winreg`, not from a PC.
  - For the owner's look (W3k, written in with S1f): when the cat is
    switched off under Task Manager's "Startup apps", Windows may
    leave the value where it is, and the cat's menu would then still
    show the switch as on.

Round 39 ended 2026-11-30 with E1b and S1a done (1043 tests). Neither
is used by anything yet.

Round 40, on the owner's word the same day ("let's assign E1C to the
logic agent and S1B to the platform agent"): one item each. `logic`
takes E1c, `platform` takes S1b. No file is shared.

Decided before round 40 went out:
- The try for E1c was run again on 2026-11-30, right before it went
  out, with `pace_at` in place: the same three tests in
  `tests/test_loop.py` move and no other (1040 pass, 3 fail).
- How the three move: they are tests of the loop's time, not of the
  pace, so they keep their cat (energy 40) and each distance they
  expect is multiplied by `Cat.pace_at(loop.cat.energy)`, read after
  the tick in question. That is the very pace the cat used: in
  `Cat.tick` the energy falls first and the walk comes after.
- The pace is read on every tick, from the energy of that tick: a
  cat that tires on its way slows on its way.
- S1b writes with `winreg.CreateKeyEx` (opens the Run key, and makes
  it for a user who has none) and the right `KEY_SET_VALUE` alone:
  the switch can set a value and nothing else. The value's kind is
  `REG_SZ`, plain text.
- What is written is run by Windows at every login, so the command
  is looked at before it goes in: text, not blank, no control
  characters (a line break, a NUL), and at most 260 characters, the
  longest command the Run key is known to take (from what the main
  agent knows of Windows; not looked up, and to be seen on a PC). A
  command that fails this is a mistake in the cat's own code and
  raises `ValueError`; nothing is written.
- A write that Windows refuses is not an error to the user's click:
  the function says False and the switch stays where it was.

- [x] **E1c. The cat hands its pace to its walk** (done 2026-11-30, by agent `logic`; round 40; second part of "the cat picks its pace from its energy"; needs E1b)
  - Why: spec section 6, energy, "effect when low: ... walks slower".
    The world can walk at a pace (E1a) and the rule exists (E1b);
    this joins them, and with it a tired cat is seen to walk slower.
  - Files: `deskcat/cat.py`, `tests/test_cat.py`,
    `tests/test_loop.py` (the three tests named below, nothing else
    in it).
  - Steps: in `Cat._think` the walk gets
    `self.pace_at(self._energy.value)` as its pace. Nothing else in
    `cat.py` changes. In `tests/test_loop.py` the three tests
    `test_one_tick_moves_the_window_and_updates_the_frame`,
    `test_a_gap_of_two_seconds_is_still_one_step_and_anything_longer_is_time_away`
    and
    `test_a_clock_that_stands_still_or_goes_back_moves_nothing_and_the_cat_carries_on_from_there`
    expect each distance times `Cat.pace_at(loop.cat.energy)`, read
    after that tick; what else they hold stays.
  - Tests (new, in `tests/test_cat.py`): a walking cat with energy
    50 or more covers `WALK_SPEED * seconds` in a tick, as before;
    one with energy 20 or less covers 0.6 of it; one at 35 covers
    0.8 of it; the pace follows the energy of the tick itself (a cat
    just above 50 that falls below it on its way slows); a slow cat
    still arrives at its target and never passes it; a cat that is
    held, falling or asleep is not moved by any of it; every other
    test that exists passes unchanged.
  - Done when: the full suite passes; only the three files changed,
    and in `tests/test_loop.py` only the three tests.
  - Done: one line in `Cat._think`; the three tests in
    `tests/test_loop.py` moved as decided, nothing else in that
    file. 10 new test cases in `tests/test_cat.py` (helpers
    `stroller` and `stride`). Five mutation checks by the agent (the
    pace not handed over, a fixed 0.8, a fixed slowest, the pace of
    energy 100, the pace of the energy at the start of the walk),
    each seen to fail and put back. Checked by the main agent: the
    change read, the suite run. "A tired cat walks slower" (E1a,
    E1b, E1c) is complete; the spec's section 6 says so.
  - Known and left: a cat below `Brain.TIRED` (20) is never sent on
    a walk, its brain has only sleep to pick. So the slowest pace is
    seen only in a cat that tires on its way; the walk that is seen
    most is the one between energy 20 and 50.

- [x] **S1b. Windows: switch "start at login" on** (done 2026-11-30, by agent `platform`; round 40; second part of S1; needs S1a; never run on Windows)
  - Why: spec section 9, the toggle "start at login". S1a can say
    which way the switch stands; this is the hand that sets it to
    on. Nothing calls it yet, and which command is written is S1c.
  - Files: `deskcat/windows/startup.py`,
    `tests/test_windows_startup.py`.
  - Steps: `start_at_login(command)`: looks at the command first
    (text, not blank, no character below a space and no DEL, at most
    260 characters, held in a named constant; else `ValueError`,
    before Windows is touched); then
    `winreg.CreateKeyEx(HKEY_CURRENT_USER, RUN_KEY, 0, KEY_SET_VALUE)`
    in a `with`, and
    `winreg.SetValueEx(key, VALUE_NAME, 0, winreg.REG_SZ, command)`,
    the command exactly as it was given. True when written. False
    when Windows refuses (any `OSError`) or there is no `winreg`;
    never raises for those. A value that is there already is written
    over. `starts_at_login()` is not changed. The module's first
    lines say what is in it now.
  - Tests: the fake `winreg` of S1a learns `CreateKeyEx` and
    `SetValueEx` (as the real ones are, nothing made up). After a
    yes the question of S1a says True and the value holds the very
    command, as `REG_SZ`, under the user's Run key; the right asked
    for is `KEY_SET_VALUE` and nothing more; a user with no Run key
    gets one; an old value is written over and other programs'
    values are left; the key is closed, also after a refusal; an
    `OSError` from the open and from the write gives False and
    writes nothing; no `winreg` gives False; each bad command raises
    `ValueError` and Windows is not asked at all (not text, empty,
    spaces only, a line break, a NUL, 261 characters), and 260
    characters are taken; every test that exists passes unchanged.
  - Done when: the full suite passes; only the two files changed.
  - Done: `start_at_login(command)`, the look in
    `_refuse_a_bad_command(command)`, `LONGEST_COMMAND = 260`; the
    module's first lines brought up to date; `starts_at_login()` as
    it was. 41 new test cases, the 21 of S1a untouched. Thirteen
    mutation checks by the agent (the four parts of the look, the
    look moved after the write, `OpenKey` for `CreateKeyEx`, a wider
    right, another kind than `REG_SZ`, another value name, the
    command changed on its way in, the `OSError` let out, the
    `ImportError` let out, the key left open), each seen to fail and
    put back. Checked by the main agent: the file read, the suite
    run.
  - Known and left: control characters above DEL and Unicode's own
    line breaks are let through (the command is built by the cat
    itself, S1c).
  - For the owner's look (W3k, written in with S1f): whether 260
    characters is the true limit; and whether a cat switched off
    under Task Manager's "Startup apps" stays off when the value is
    written again.

Round 40 ended 2026-11-30 with E1c and S1b done (1094 tests). A tired
cat walks slower now. `start_at_login` is called by nothing yet.

Round 41, on the owner's word the same day ("S1C for platform and
S1E part 1 for logic"): one item each. `platform` takes S1c, `logic`
takes S1e. No file is shared.

Decided before round 41 went out:
- The command Windows runs at login is
  `"<folder>\.venv\Scripts\pythonw.exe" "<folder>\start_cat.pyw"`,
  both paths whole and each in quote marks; `<folder>` is the cat's
  own folder, worked out from the code's own place as the save file
  is. Why this one:
  - `pythonw.exe` has no console, so no window opens at login, not
    even for a moment. Going through `run_cat.bat` would show its
    window for five seconds or more at every login.
  - Windows does not start a Run command in the cat's folder, so
    `-m deskcat` would not find the cat. A script named with its
    whole path is found from anywhere, and it puts its own folder
    first on Python's path. That script, `start_cat.pyw`, is a new
    small file and an item of its own (S1g).
  - Nothing is lost by passing the launcher by: the cat itself
    refuses to be a second cat (its lock, in `deskcat/windows/app.py`)
    and finds its save file from its own place. The setup is done
    already: the switch is in the menu of a cat that runs.
- S1c is the text alone: a function that builds it and touches
  nothing on the disk. It gives None where no good command can be
  built (a folder that is not a whole Windows path, a quote mark in
  it, a text the look of S1b would refuse, such as one over 260
  characters): the switch then has nothing to write, which S1f
  shows as an entry that cannot be chosen.
- Built with `pathlib.PureWindowsPath`, so the same text comes out
  on any system and the tests here see what a PC would.
- The tick: `Entry` gets a fourth field, `checked`, with None as
  its default. None is an entry as it is today, with no place for a
  tick; True and False are a switch that is on or off. So no entry
  that exists changes. A try on 2026-11-30, right before it went
  out (the field put in, the suite run, the file put back), moved
  no test: 1094 pass.
- "S1e part 1" is that field alone. The rest of S1e is cut into
  S1h (the menu holds "Start at login" and switches it) and S1i
  (the Windows menu draws the tick), listed below.

- [x] **S1c. Windows: the command that starts the cat at login** (done 2026-11-30, by agent `platform`; round 41; part of S1; needs S1b; never run on Windows)
  - Why: spec section 9, "start at login". S1b can write a command;
    this says which one. Nothing calls it yet, and the script it
    names does not exist yet (S1g).
  - Files: `deskcat/windows/startup.py`,
    `tests/test_windows_startup.py`.
  - Steps: `LOGIN_SCRIPT = "start_cat.pyw"` and
    `login_command(folder=None)`. Without a folder it takes the
    cat's own (two above this file's, from `__file__`, resolved).
    With `PureWindowsPath`: the text
    `"<folder>\.venv\Scripts\pythonw.exe" "<folder>\start_cat.pyw"`.
    None when the folder is not a whole Windows path (no drive or
    share, or not from the root), when it holds a quote mark, or
    when the text does not pass `_refuse_a_bad_command`. Nothing on
    the disk is looked at or touched; Windows is not asked. Never
    raises for a folder that is text or a path.
  - Tests: `C:\Users\me\cat_companion` gives the exact text; a
    folder with spaces stays inside its quote marks; a folder given
    with a `\` at its end gives the same text as without; a share
    (`\\server\share\cat`) is taken; a `Path`-like and a text give
    the same; the text passes the look of S1b and, handed to
    `start_at_login` over the fake `winreg`, is the value written;
    None for a folder without a drive, for one not from the root
    (`C:cat`), for one with a quote mark, for one with a line break,
    and for one so long that the text passes 260 (and the longest
    that fits is taken); without a folder the cat's own is used
    (shown with the file's place set in the test) and on this Mac
    the answer is None without an error; no file is made or read;
    every test that exists passes unchanged.
  - Done when: the full suite passes; only the two files changed.
  - Done: `LOGIN_SCRIPT`, `login_command(folder=None)` and
    `_own_folder()` (the one place the tests set for "the cat's own
    folder"); the module's first lines brought up to date; the two
    functions of S1a and S1b as they were. 27 new test cases, the 62
    that existed untouched. Nine mutation checks by the agent (the
    quote marks dropped, the paths swapped, `python.exe` for
    `pythonw.exe`, another script name, any folder taken, the quote
    mark let in, the look of S1b skipped, the own folder one level
    off either way), each seen to fail and put back. Checked by the
    main agent: the function read, the suite run.
  - Put right by the agent: "the longest that fits is exactly 260"
    in the tests above cannot be. The folder is in the text twice,
    so the text's length is always odd: a folder of 107 characters
    gives 259 and is taken, one of 108 gives 261 and gets None. The
    tests hold that edge.
  - Known and left: a folder that is neither text nor a path raises
    `TypeError`.
  - For the owner's look (W3k, written in with S1f): a cat in a
    folder with a `%` in its name (does Windows change the text at
    login?), and a cat on a mapped drive (which path does the value
    hold?).

- [x] **S1e. A menu entry can carry a tick** (done 2026-11-30, by agent `logic`; round 41; first part of "the menu gets an entry that can show a tick", cut in three on 2026-11-30 before it went out)
  - Why: spec section 9, toggles. Every entry so far is a thing to
    do; "start at login" is a switch, and a switch must show which
    way it stands. This is the place for that in an entry. No entry
    uses it yet (S1h), and no window layer draws it yet (S1i).
  - Files: `deskcat/menu.py`, `tests/test_menu.py`.
  - Steps: `Entry` gets a fourth field `checked: bool | None = None`
    with its comment: None is an entry with no tick, True and False
    are a switch that is on or off. The module's first lines say
    that a window layer shows the tick. `ENTRIES`, `Menu.entries`
    and `Menu.choose` are not changed.
  - Tests: an entry made as before has `checked` None; one made
    with True or False keeps it; the field is the fourth, after
    `enabled`, so entries made by place still mean what they meant;
    every entry in `ENTRIES` has None; an entry with a tick that is
    not enabled can be made (a switch that cannot be reached is
    still shown as it stands); every test that exists passes
    unchanged.
  - Done when: the full suite passes; only the two files changed.
  - Done: `Entry.checked`, the fourth field, None unless given; the
    module's first lines say that a window layer shows the tick. 8
    new test cases, none that existed changed. Four mutation checks
    by the agent (the default False, the default True, the field
    before `enabled`, an entry of `ENTRIES` given a tick), each seen
    to fail and put back. Checked by the main agent: the change
    read, the suite run.
  - Known and left: an entry with `checked=False` and one with None
    are both "not ticked" to a careless `if entry.checked`; a window
    layer must ask `is None` to tell a switch from a plain entry
    (said again in S1i).

Round 41 ended 2026-11-30 with S1c and S1e done (1129 tests). Nothing
calls `login_command` yet, no entry has a tick yet, and the script
the command names does not exist yet (S1g).

Round 42, on the owner's word the same day ("S1G is going on
platform and S1H is going on logic"): one item each. `platform`
takes S1g, `logic` takes S1h. No file is shared.

Decided before round 42 went out:
- `start_cat.pyw` sets no `TMP` and no `TEMP`. `run_cat.bat` sets
  them for its own setup (pip); the cat itself makes no temp file
  (looked for on 2026-11-30: no `tempfile` and no temp folder is
  named anywhere under `deskcat/` outside `macos/`).
- The script does two things and no more: its own folder goes first
  on Python's path (also when Python was told not to put it there),
  and `deskcat.__main__.main()` is called and its code is the
  script's. With `pythonw.exe` there is no console, and `main()`
  already sends what is printed to `data\cat.log` then.
- The script's name and place are the ones `login_command` writes;
  a test holds the two together, so neither can be renamed alone.
- S1h as it was named was two things: the entry is in the menu and
  shows how the switch stands, and a choice turns the switch over.
  S1h is the first; the second is S1j, right after.
- How the switch is handed to the menu: a fourth thing given to
  `Menu`, `login`, None unless given. It is anything with
  `starts()` (does the cat start at login, now) and `available()`
  (can the switch be turned at all). The menu asks both each time
  its entries are read, so the tick follows the registry (the user
  can switch the cat off in Task Manager too). A menu given none
  has no such entry: that is macOS, and every menu that exists.
- The entry is `Entry("login", "Start at login", enabled, checked)`
  and stands before Quit, which stays last. Both answers are made
  plain yes or no on the way in: an answer of None must not turn
  the switch into an entry with no tick.
- An error from the switch comes out of `entries` as it is: the
  Windows menu already shows such an error and opens as it was
  (`CatMenu.popup`).

- [x] **S1g. Windows: the script the login runs, `start_cat.pyw`** (done 2026-11-30, by agent `platform`; round 42; part of S1; needs S1c; never run on Windows)
  - Why: the command of S1c names this file. Windows does not start
    a Run command in the cat's folder, so the cat needs a file that
    is found by its whole path and finds the rest itself.
  - Files: new `start_cat.pyw` (in `cat_companion/`, next to
    `run_cat.bat`), new `tests/test_start_script.py`.
  - Steps: the script works out its own folder from `__file__`
    (resolved), puts it first on `sys.path` unless it is first
    already, and then, only when run as the main program, calls
    `deskcat.__main__.main()` and ends with its code. A few plain
    lines at its top say what it is for and that `run_cat.bat` is
    the way to start the cat by hand. Nothing else: no setup, no
    temp folder, no window of its own.
  - Tests: run with `runpy` and a `main` put in its place (no cat
    is started, no window, no file written): the script ends with
    the code `main` gave (0 and 1); its folder is first on the path
    afterwards, also when it was not on the path at all, and it is
    not put there twice; loaded as something other than the main
    program it starts nothing; the file's name is
    `startup.LOGIN_SCRIPT` and it lies in `startup._own_folder()`;
    every test that exists passes unchanged.
  - Done when: the full suite passes; only the two new files exist,
    nothing else changed.
  - Done: `start_cat.pyw` (its folder first on the path, then,
    as the main program only, `sys.exit(main())`) and
    `tests/test_start_script.py`, 12 test cases; one runs a copy of
    the script beside a stand-in `deskcat` in the test's own folder
    and sees it find the cat next to itself. Seven mutation checks
    by the agent (the path line dropped, the folder put last, put
    first when first already, the guard dropped, the exit code
    dropped, the file renamed, `deskcat` loaded before the path is
    set), each seen to fail and put back. An eighth of its own (the
    script setting `TMP`) passed at first; a test was added and it
    failed then. Checked by the main agent: the script read, the
    suite run.
  - Known and left: a folder that is further back on the path is
    put first and stays where it was too, so it is there twice;
    harmless, and a test holds it.
  - For the owner's look (W3k, written in with S1f): on a mapped
    drive Windows may spell the folder otherwise than Python does,
    which also puts it on the path twice; harmless if so.

- [x] **S1h. The menu holds "Start at login" and shows how it stands** (done 2026-11-30, by agent `logic`; round 42; part of S1; needs S1e; first part of "the menu holds the switch", cut in two on 2026-11-30 before it went out)
  - Why: spec section 9, the toggle "start at login". The entry can
    carry a tick (S1e); this puts the entry into the menu for a
    window layer that hands a switch in. Choosing it does nothing
    yet (S1j), and no window layer hands one in yet (S1f).
  - Files: `deskcat/menu.py`, `tests/test_menu.py`.
  - Steps: `Menu(loop, ask_name, end, login=None)`. With a `login`,
    `entries` gives the entries as they are with one more before
    Quit: `Entry("login", "Start at login",
    enabled=bool(login.available()), checked=bool(login.starts()))`,
    asked anew on every read. Without one, `entries` gives `ENTRIES`
    as today. `choose("login", clock)` does nothing yet and asks
    nothing of the switch; a menu without a switch has no such key,
    which is the `ValueError` every unknown key gets. The class's
    first lines say what `login` is.
  - Tests: without a switch the entries are `ENTRIES` itself; with
    one there is one entry more, before Quit, Quit last, the others
    as they were and in order; the tick follows `starts()` and the
    grey follows `available()`, each both ways and all four
    together; both are asked again on every read; an answer of None
    or 1 comes out as plain False or True, so the entry is always a
    switch; an error from the switch comes out of `entries`;
    choosing "login" changes nothing (the cat, the save file, the
    window) and asks the switch for nothing; without a switch
    choosing "login" is a `ValueError`; every test that exists
    passes unchanged.
  - Done when: the full suite passes; only the two files changed.
  - Done: `Menu(loop, ask_name, end, login=None)`; with a switch
    `entries` gives the one entry more before Quit, asked anew each
    time; no line of `choose` changed. 19 new test cases, none that
    existed changed. Eight mutation checks by the agent (the entry
    after Quit, the entry there without a switch, grey and tick
    swapped, each `bool()` dropped, the answers remembered, another
    key, another title), each seen to fail and put back. Checked by
    the main agent: the change read, the suite run.
  - Found by the agent and left for an item of its own (S1k):
    `choose` reads `entries` for every key, so with a switch every
    choice asks the switch once more, and an error from the switch
    would come out of `choose("quit")` before the app ends. The
    Windows functions never raise, so nothing is wrong today; but
    Quit must not hang on anything.

Round 42 ended 2026-11-30 with S1g and S1h done (1160 tests). The
file the command names is there now. The entry is shown by nothing
yet: no window layer hands a switch in.

Round 43, on the owner's word the same day ("S1D to platform and
S1K to logic"): one item each. `platform` takes S1d, `logic` takes
S1k. No file is shared.

Decided before round 43 went out:
- Off is the value deleted, with `winreg.DeleteValue`. The key is
  opened with `OpenKey` and not `CreateKeyEx`: switching off must
  not make a key that was not there. The right is `KEY_SET_VALUE`
  alone, which is what deleting a value needs.
- `stop_at_login()` says True when the value is not there
  afterwards: it was deleted, it was never there, or there is no
  Run key at all. Off is off, however it came about. False when
  Windows refuses, and when there is no `winreg`, as in
  `start_at_login`. Never raises.
- S1k: with a switch, `choose` asks the switch only when the
  switch's own entry is chosen. Every other key is looked up in
  the entries the menu always has (`ENTRIES`), so Quit, Sleep and
  Name do not wait on the switch and cannot fail with it.
- A menu without a switch looks its key up in `entries` as it
  always did. A try on 2026-11-30, right before it went out,
  showed why: looking every key up in `ENTRIES` moves three cases
  of
  `test_greyed_out_is_what_stops_an_entry_and_not_that_feed_and_play_do_nothing_yet`,
  which puts entries of its own in the menu's place. With the
  narrower change no test moves: 1160 pass.

- [x] **S1d. Windows: switch "start at login" off** (done 2026-11-30, by agent `platform`; round 43; part of S1; needs S1b; never run on Windows)
  - Why: spec section 9, the toggle "start at login". A switch that
    can only be set to on is no switch. Nothing calls it yet.
  - Files: `deskcat/windows/startup.py`,
    `tests/test_windows_startup.py`.
  - Steps: `stop_at_login()`:
    `winreg.OpenKey(HKEY_CURRENT_USER, RUN_KEY, 0, KEY_SET_VALUE)`
    in a `with`, then `winreg.DeleteValue(key, VALUE_NAME)`. True
    when deleted, and True when the value or the key was not there
    (`FileNotFoundError`). False for any other `OSError` and for no
    `winreg`. Never raises. Nothing else in the key is touched and
    no key is made. The other three functions are not changed. The
    module's first lines say what is in it now.
  - Tests: the fake `winreg` learns `DeleteValue` (as the real one
    is). After a yes the value is gone and `starts_at_login()` says
    False; other programs' values stay; on, off and on again ends
    on; off twice is True both times; no value is True and nothing
    is deleted; no key is True and no key is made; the right asked
    for is `KEY_SET_VALUE` and nothing more, and the key is the
    user's Run key; the value asked to go is `DeskCat`; a refusal
    from the open and from the delete gives False and the value
    stays; no `winreg` gives False; the key is closed in every case
    where it was opened; every test that exists passes unchanged.
  - Done when: the full suite passes; only the two files changed.
  - Done: `stop_at_login()`; the module's first lines brought up to
    date; the other three functions as they were. 13 new test
    cases, the 89 that existed untouched. Eleven mutation checks by
    the agent (`CreateKeyEx` for `OpenKey`, a wider right, another
    value name, the missing value let out, the missing value as
    False, the missing key as False, a refusal as True, the
    `OSError` let out, the `ImportError` let out, the key left
    open, the delete dropped), each seen to fail and put back.
    Checked by the main agent: the function read, the suite run.
  - For the owner's look (W3k, written in with S1f): whether the
    right `KEY_SET_VALUE` alone is enough to delete the value (from
    memory, not seen on a PC); and whether Task Manager keeps a
    note of its own about a cat switched off there, which this
    does not touch.

- [x] **S1k. The menu asks the switch only for its own entry** (done 2026-11-30, by agent `logic`; round 43; part of S1; needs S1h; found by `logic` in S1h)
  - Why: `choose` reads `entries` for every key, and with a switch
    `entries` asks the switch. So a switch that raised would stop
    Quit. Nothing raises today; Quit must not hang on anything, and
    this is put right before a switch is wired in.
  - Files: `deskcat/menu.py`, `tests/test_menu.py`.
  - Steps: in `Menu.choose`, with a switch and a key that is not
    "login", the key is looked up in `ENTRIES`; in every other case
    in `self.entries`, as today. Nothing else changes: "login"
    still does nothing when chosen (S1j).
  - Tests: with a switch that raises on every question, Quit ends
    the app, Sleep puts the cat to sleep, Name asks and renames,
    Feed and Play still do nothing; with a switch that counts,
    none of those five asks it anything; a key no entry has is
    still a `ValueError` and the switch is not asked; choosing
    "login" still asks the switch (an error from it comes out);
    a menu without a switch behaves as before; every test that
    exists passes unchanged.
  - Done when: the full suite passes; only the two files changed.
  - Done: one line of look-up in `Menu.choose`, with its reason
    beside it. 16 new test cases, none that existed changed. Four
    mutation checks by the agent (always `self.entries`, always
    `ENTRIES`, `ENTRIES` whenever there is a switch, the test on
    the key turned round), each seen to fail and put back. Checked
    by the main agent: the change read, the suite run.
  - Known and left: a menu that puts entries of its own in place
    and is also given a switch has its own entries passed over for
    every key but "login". No such menu exists.

Round 43 ended 2026-11-30 with S1d and S1k done (1189 tests). The
Windows side of the switch is whole (ask, on, off, the command, the
script); none of it is called yet.

Round 44, on the owner's word the same day ("let's assign S1I to
platform and S1J to logic"): one item each. `platform` takes S1i,
`logic` takes S1j. No file is shared.

Decided before round 44 went out:
- The Windows menu draws a switch as Tk's own checkbutton item, so
  the tick is the one Windows draws in every menu. An entry whose
  `checked` is None stays a plain command item, as today; the
  question is `is None`, since False is a switch too.
- Tk shows a checkbutton's tick from a variable. One
  `tkinter.BooleanVar` for each switch, set to the entry's `checked`
  when the menu is filled, and kept by the menu for as long as the
  items stand: a variable that Python throws away takes the tick
  with it.
- Tk turns that variable over by itself at the click, before the
  cat is told. That is let be: the menu is closed by then, and it
  is filled again from the entries each time it opens, so the tick
  shown is always what the switch says, also when turning it did
  not work.
- A switch that is greyed out still shows its tick.
- S1j: a choice of "Start at login" asks the switch for the other
  way: `login.set(not checked)`, with the tick the entry was just
  read with. `set(on)` is the third thing a switch has, beside
  `starts()` and `available()`. What it gives back is not looked
  at: the next read of the entries asks `starts()` again and shows
  what is so. An error from it comes out of `choose`, as from any
  entry.
- A greyed-out switch is not turned (the rule for every entry).
- It works before the cat has started too: the switch asks nothing
  of the cat. With Quit it is the second entry that does.
- Nothing is saved and the cat is not touched: the switch lives in
  Windows, not in the save file.
- A try on 2026-11-30, right before it went out (the choice put
  into `deskcat/menu.py`, the suite run, the file put back): one
  test that exists moves, S1h's own
  `test_choosing_start_at_login_does_nothing_yet_and_asks_no_more_than_a_read_does`
  in `tests/test_menu.py`, in its two cases where the switch can
  be turned; 1187 pass. Its other two cases (greyed out: nothing
  happens) stay true.

- [x] **S1i. Windows: the menu draws a switch with its tick** (done 2026-11-30, by agent `platform`; round 44; part of S1; needs S1e; never run on Windows)
  - Why: an entry can be a switch (S1e) and the menu will hold one
    (S1h). The Windows menu draws every entry as a plain item, so a
    switch would show no tick.
  - Files: `deskcat/windows/menu.py`, `tests/test_windows_menu.py`.
  - Steps: in `CatMenu.fill`, an entry whose `checked` is not None
    is added with `add_checkbutton` (label, state and command as
    for a plain item, and `variable`, `onvalue=True`,
    `offvalue=False`), its variable a `tkinter.BooleanVar` on the
    root holding `checked`; every other entry with `add_command`,
    as today. The variables are made in the first part of `fill`,
    with everything else that can fail, before the menu is
    emptied, and are kept on the menu object until the next
    `fill`. The module's first lines and `fill`'s say so.
  - Tests: the fake `tkinter` learns `add_checkbutton` and
    `BooleanVar` (as the real ones are). A switch that is on is a
    checkbutton item whose variable holds True, one that is off
    holds False; a plain entry is a command item with no variable;
    `checked=False` is a switch, not a plain item; a greyed-out
    switch is disabled and still holds its tick; the item still
    sends its own key to the driver; filled again the tick follows
    the entries (on, then off) and the old variables are let go;
    the variables are still held after `fill` is over; entries
    that cannot be read leave the menu, and its variables, as they
    were; the menu's existing entries (no switch) give the same
    items as before; every Tk name used exists in the real
    `tkinter` (the test that exists for that still passes); every
    test that exists passes unchanged.
  - Done when: the full suite passes; only the two files changed.
  - Done: `CatMenu.fill` adds a switch with `add_checkbutton` and
    a `tkinter.BooleanVar` on the root; the variables are in
    `CatMenu.ticks`, top first, and replaced at each fill. 13 new
    test cases. One test that existed was added to, as the item
    foresaw: the check that every Tk name used is in the real
    `tkinter` got `BooleanVar` and `add_checkbutton` in its two
    lists; no other changed. Nine mutation checks by the agent
    (truthiness for `is None`, every entry a checkbutton, the
    variable given the wrong value, the variables not kept, the
    old ones kept too, the variables made after the menu is
    emptied, `onvalue` and `offvalue` dropped, the state dropped,
    the command dropped), each seen to fail and put back. Checked
    by the main agent: the change read, the suite run.
  - How the test knows a variable was thrown away: the fake menu
    holds each variable weakly, as Tk holds only its name.
  - For the owner's look (W3k, written in with S1f): whether a
    greyed-out switch shows its tick, and whether the place for
    the tick moves the other titles to the right.

- [x] **S1j. A choice of "Start at login" turns the switch over** (done 2026-11-30, by agent `logic`; round 44; part of S1; needs S1h and S1k; second part of "the menu holds the switch")
  - Why: the entry shows how the switch stands (S1h) and does
    nothing when chosen. This makes it a switch.
  - Files: `deskcat/menu.py`, `tests/test_menu.py`.
  - Steps: in `Menu.choose`, for the key "login" (after the look
    for greyed out, before the look for a cat that has not
    started): `self._login.set(not entry.checked)`. Nothing else:
    no save, no refresh, the clock not read. The class's first
    lines name `set(on)` as the third thing a switch has; the line
    in `choose` that says the entry does nothing yet goes, and the
    one about "before the loop has started" names both entries
    that work then.
  - Tests: the test named above is rewritten in place: a switch
    that is off is asked for on, one that is on for off, once, with
    a plain True or False; one that is greyed out is asked for
    nothing, either way; the cat, the save file and the window are
    as before and the clock is not read; what `set` gives back
    changes nothing (True, False, None); an error from `set` comes
    out of `choose`; it works on a menu whose cat has not started;
    after a turn the next read of the entries asks the switch
    again and shows what it says, also when the switch did not
    move; every other test that exists passes unchanged.
  - Done when: the full suite passes; only the two files changed,
    and of the tests that existed only the one named.
  - Done: the branch for "login" in `Menu.choose`, after the look
    for greyed out and before the look for a cat that has not
    started; the class's and `choose`'s first lines as decided.
    The one test named is now
    `test_choosing_start_at_login_asks_for_the_other_way_once_unless_greyed_out_and_does_nothing_else`,
    with its four cases; 7 new test cases beside it. Eight
    mutation checks by the agent (`set(entry.checked)`, `set(True)`
    always, the branch after the look for a start, the branch
    before the look for grey, the answer of `set` raising, the
    answer deciding a second turn, a refresh added, a save added),
    each seen to fail and put back. Checked by the main agent: the
    change read, the suite run.
  - Known and left: a menu that puts a "login" entry of its own in
    place without a switch would fail when it is chosen. No such
    menu exists.

Round 44 ended 2026-11-30 with S1i and S1j done (1209 tests). The
menu's side of the switch is whole (shown, turned, drawn on
Windows) and so is the Windows side (S1a to S1d, S1g). The two are
not joined: the app hands the menu no switch yet (S1f).

Not sent yet (cut, in order; each is sent when the one before is
checked):
- **S1f.** Windows: the app hands the menu a switch made of the
  functions in `startup.py` (`starts`, `available`, `set`), and
  the list of W3k gets its lines. To be looked at for its size
  when it is cut: the thing that is handed in, and the handing
  in, may be two items. (`platform`; needs all of the above.)
- Later, not cut: a cat that was moved to another folder still has
  its old command in the registry; whether the switch then shows
  on, and who puts it right.
- For `logic` after S1j nothing is cut. From the list of phase 2,
  in its suggested order, next is the laser dot (reuses run and
  pounce), to be planned and cut first.

Round 45, 2026-11-30, in chat `fun-shi-v2-dev`, on the owner's word
("S1F to platform and the laser dot plan to logic"): one item each.
Both were a little too big and were cut first; only the first part
of each goes out. No file is shared.

S1f is cut into three, in order:
- S1l: the switch itself, in `startup.py` (`platform`; this round).
- S1m: `windows/app.py` hands the menu that switch at the one line
  that makes the menu (`platform`; not sent).
- S1n: the lines for W3k, collected from "For the owner's look" in
  S1a, S1b, S1c, S1d, S1g, S1i and S1l (the main agent, docs only;
  not sent).

Decided before round 45 went out:
- The switch is a small class, `LoginSwitch`, in
  `deskcat/windows/startup.py`, next to the four functions it is
  made of. It keeps nothing: every question goes to Windows again,
  as the menu expects.
- `starts()` is `starts_at_login()`.
- `set(on)`: on writes `login_command()` with `start_at_login`;
  off is `stop_at_login()`. With no good command, on writes
  nothing and gives False. It gives back what the function gave,
  and never raises.
- `available()`: True when the switch can be turned the way the
  menu would ask next: a cat that starts at login can always be
  switched off, a cat that does not needs a good command to be
  switched on. So: `starts_at_login() or login_command() is not
  None`. Reason: a cat whose folder gives no good command (too
  long a path, a quote mark) but whose value is still in the
  registry must not be left on with a greyed-out switch.
- The laser dot's plan is made in two parts. First `logic` reads
  the code and the spec and reports what is there, what is
  missing and a list of small items with the decisions each
  needs (LZ0, this round; nothing is written by the agent). Then
  the main agent writes the plan here from that report, with the
  decisions made, and cuts the first items (LZ1 on; not sent).

- [x] **S1l. Windows: the login switch, made of the four functions** (done 2026-11-30, by agent `platform`; round 45; part of S1; first part of S1f; needs S1a to S1d)
  - Why: the menu wants one thing with `starts()`, `available()`
    and `set(on)` (S1h, S1j); `startup.py` has four loose
    functions. This is the thing that is handed in.
  - Files: `deskcat/windows/startup.py`,
    `tests/test_windows_startup.py`.
  - Steps: class `LoginSwitch` with the three methods as decided
    above; no `__init__` of its own, nothing kept. The file's
    first lines say that the switch calls the four and that
    nothing hands the switch to the menu yet (S1m).
  - Tests: with the fake `winreg` the file already has and
    `_own_folder` replaced: `starts()` follows the registry on
    every call; `set(True)` writes exactly `login_command()`;
    `set(False)` deletes the value; with no good command
    `set(True)` writes nothing and gives False; `available()` in
    all four cases (on or off, command or none); what `set` gives
    back when Windows refuses; nothing raises without `winreg`;
    the menu of `deskcat/menu.py` given a `LoginSwitch` shows and
    turns it. A mutation check for each rule. Every test that
    exists passes unchanged.
  - Done when: the full suite passes; only the two files changed.
  - Done: class `LoginSwitch` at the end of `startup.py`, the three
    methods as decided, nothing kept; the file's first lines name
    it. 8 new test functions (18 cases), one beyond the list:
    through the real menu, a cat with no good command can be
    switched off and is then greyed out. No test that existed
    changed. Eight mutation checks by the agent (`or` to `and`,
    only the command asked, only the registry asked, the look for
    no command taken out, on and off swapped, `starts` remembered
    on the object, on the class, another folder's command
    written), each seen to fail and put back. Checked by the main
    agent: the change read, the suite run (1209 to 1227), one
    mutation check of its own (2 failed, put back).
  - For the owner's look (W3k, written in with S1n): whether the
    entry really adds and takes away `DeskCat` under Task
    Manager's "Startup apps"; a cat switched off there (not
    deleted) keeps its value, so the menu would still show a tick.
  - Known and left: `set` and `available` count on
    `login_command()` never raising; `_own_folder()` asks the disk
    (`resolve()`) and has no catch round it.

- [x] **LZ0. Laser dot: what is there and what is missing** (done 2026-11-30, by agent `logic`; round 45; first part of the laser dot's plan; reading only)
  - Why: the spec's section 5 has two lines on it ("switched on
    from the menu; the pointer becomes a red dot the cat chases
    flat out. Switches itself off after a minute so the cat can
    win"), and the list of phase 2 says it reuses run and pounce,
    which v1 never drew. A plan needs the facts first.
  - Files: none changed. Read: `CAT_COMPANION.md`,
    `deskcat/sprites.py`, `animation.py`, `brain.py`, `cat.py`,
    `world.py`, `hand.py`, `menu.py`, `loop.py`, `driver.py`,
    `store.py`, and how `deskcat/windows/` gets the pointer.
  - Steps: report what exists that the laser dot can stand on,
    what is missing (frames, a pointer the logic can read, a
    timer, a menu switch), the decisions to make with a pick for
    each, and a list of small items in order, each with its
    files and tests, marked `logic` or `platform`.
  - Done when: the report is in; no file changed; the suite still
    passes.
  - Done: the report is in, written down below as it came. No
    file changed by the agent; the suite passes (1227).

What `logic` reported for the laser dot (LZ0, 2026-11-30). The
picks are the agent's proposals; they are made, or changed, when
the plan is written (next, the main agent, docs only).

There is:
- Frames (`sprites.py`): idle 4, walk 6, sit 2, sleep 4, dragged
  2, fall 2, land 2 (the only one that plays once). No run, no
  pounce. Art is 32 rows of 32 characters; four whole grids, every
  other frame is a few changed rows of one of them.
- `World.walk_toward(target_x, seconds, pace=1.0)`: along the
  ground only, `WALK_SPEED = 60.0`, a pace above 1 is allowed.
  `Cat.pace_at(energy)` 1.0 down to 0.6.
- Brain: IDLE, WANDER, SLEEP; `nap()` is the model of a state that
  is forced from outside. Not ticked while held, falling, landing.
- Menu: five entries; a switch handed in adds a ticked entry.
- Timers: `Loop.tick` at 10 or 1 a second; a gap over 2 s counts
  as rest; a hidden cat gets no ticks.
- Mouse: only press, drag, release and right click on the cat.

Missing:
- Run (6 frames) and pounce (5, once): never drawn.
- The pointer when it is not on the cat: the logic cannot learn
  it, and neither `Loop` nor `Cat.tick` has a way in for one.
- A chase state, a speed for "flat out", the minute, the win, the
  menu switch; what held, falling, asleep, a click and a hidden
  cat do to a chase. Nothing needs saving.

Proposed picks (13):
1. Chase with the walk frames first; run and pounce art last.
2. The chase is a state of the brain: `Brain.CHASE`, `chase()`
   like `nap()`, `CHASE_SECONDS = 60.0`, ends into idle; no draw
   added, so no seeded test moves.
3. The pointer is asked each tick: `Loop(..., pointer=None)`
   takes something to call that gives `(x, y)` or None, asked only
   while chasing.
4. The window layer hands the pointer in already centred on the
   cat (the cat's x is its left corner, the window is 64 wide).
5. `Cat.RUN_PACE = 3.0` (180 points a second); a guess until
   seen.
6. `CHASE_REACH = 8.0`: within it the cat stands, or it would turn
   at every wiggle.
7. The win: when the minute is over, `land` once, then sit.
   Switched off by hand, the cat just stops.
8. A tired or sleeping cat chases too (the switch wakes it), at
   `RUN_PACE * pace_at(energy)`.
9. The switch is ignored while held, falling or landing; picking
   the cat up ends the chase; a click on a chasing cat does
   nothing.
10. Hidden or a long gap: the chase waits; only ticked time
    counts. Needs no code.
11. No extra cost in energy for now.
12. The red dot is a second small topmost window with a red disc
    that follows the pointer; the system's own pointer is left
    alone (a changed one would outlive a crash). The logic only
    says `loop.chasing`.
13. "Laser dot" stands after Sleep, only when a pointer was handed
    in, ticked while on.

Proposed items, in order (two files each; none shared in a round):
- LZ1 `logic`: `Brain.CHASE`, `chase()`, `end_chase()`
  (`brain.py`, `tests/test_brain.py`). Needs nothing.
- LZ2 `logic`: `Cat.chase()`, `stop_chase()`, `chasing`
  (`cat.py`, `tests/test_cat.py`). Needs LZ1.
- LZ3 `logic`: `Cat.tick(seconds, now, pointer_x=None)`,
  `RUN_PACE`, `CHASE_REACH`. Needs LZ2.
- LZ4 `logic`: the win. Needs LZ3.
- LZ5 `logic`: `Loop` takes `pointer`; `can_chase`, `chasing`,
  `chase(on)` (`loop.py`, `tests/test_loop.py`). Needs LZ2.
- LZ6 `logic`: `Loop.tick` reads the pointer while chasing; a bad
  answer counts as none. Needs LZ3, LZ5.
- LZ7 `logic`: the menu entry (`menu.py`, `tests/test_menu.py`).
  Needs LZ5.
- LZP1 `platform`: `pointer(window)` in `windows/window.py`, a
  function, not a method (the two windows keep the same methods).
  Needs nothing.
- LZP2 `platform`: the dot window, new `windows/dot.py`.
- LZP3 `platform`: the dot follows the pointer. Needs LZP1, LZP2.
- LZP4 `platform`: `app.py` hands the pointer to `Loop`; moves two
  named tests of `test_windows_app.py`. Needs S1m, LZ7, LZP1.
- LZP5 `platform`: `app.py` shows the dot while chasing. Needs
  LZP3, LZP4.
- LZA1 to LZA4 `logic`: run frames, the chase shows them, pounce
  frames, the win plays them. Move three named tests of
  `test_sprites.py`.
- Lines for W3k (the main agent).

Risks named: how Tk gives the pointer on a second or scaled
screen is a guess; the dot window may take clicks meant for what
is under it; whether an open menu holds ticks back is a guess; a
bad pointer value reaching `walk_toward` would end the cat (LZ6
must stop it); `Menu.choose` must find "laser" without asking the
login switch. Only the eye can tell: whether 180 points a second
looks like running, sliding legs, the dot lagging or flickering,
CPU against the 1% goal.

Round 45 ended 2026-11-30 with S1l and LZ0 done (1227 tests).

Not sent yet (in order; each is sent when the one before is
checked):
- **S1m.** `windows/app.py` hands the menu a `LoginSwitch` at the
  line that makes the menu (`platform`; needs S1l). A try first
  for the tests of `test_windows_app.py` it moves.
- **S1n.** The lines for W3k (the main agent, docs only; needs
  S1m).
- **LZ-plan.** The laser dot's plan written here from the report
  above: the 13 picks decided, the items written so each can be
  done cold (the main agent, docs only). Until then no LZ item
  goes out.

Round 46, 2026-11-30, on the owner's word ("S1M for the platform
and LZ1 for the logic"): one item each. No file is shared. Before
LZ1 could go out the laser dot's plan had to stand, so the plan's
first part is written here: the picks decided and the phases. The
second part is that each LZ item is written out to be done cold
right before it goes out, as LZ1 is below.

The laser dot's plan (the main agent, 2026-11-30; from the report
of LZ0 above).

What it is for the user: "Laser dot" in the cat's menu, with a
tick. On, a red dot rides on the pointer and the cat runs after it
wherever it goes along the ground. After a minute the cat gets it:
the dot goes, the cat has won. Off by hand, the cat just stops.

Phases, in building order:
- A. The chase in the logic, with the frames that exist (LZ1 to
  LZ7). Whole and tested without art and without a window.
- B. Windows: where the pointer is, the red dot, the app joins
  them (LZP1 to LZP5). LZP1 and LZP2 need nothing of A; LZP4
  needs S1m (same file) and LZ7.
- C. The art: run frames, then pounce frames, each then shown
  (LZA1 to LZA4).
- D. The lines for the owner's look on a PC (into W3k) and the
  spec's section 5 (the main agent, docs only), when B is whole.

Decided (the 13 picks of the report, by number):
1. As proposed: the chase is built with the walk frames first.
   Reason: all of A can be tested without art, and the run frames
   then change one line of what is shown.
2. As proposed, made exact for LZ1: the chase is a state of the
   brain, `CHASE = "chase"`, forced from outside like a nap.
   `Brain.CHASE_SECONDS = 60.0`. `chase()` starts it from idle,
   wander or sleep for a fresh minute and draws nothing from the
   generator; while already chasing it is ignored, so the minute
   is never started again and the cat can win. A chase ends in
   three ways, each into idle through `_idle()` (one `uniform`
   draw, on a path no cat walks today, so no seeded test moves):
   its minute is over (in `tick`, without the draw by weight: a
   cat that has just won stands a moment before anything else),
   `end_chase()` (ignored in any other state), and `nap()`, which
   sleeps from any state as before. `target_x` stays None: where
   the dot is, is handed to the cat on each tick and is not the
   brain's to keep. `weights()` does not know the chase.
3. As proposed: the pointer is asked on each tick through
   something to call that the window layer hands to `Loop`, and
   only while chasing.
4. As proposed: the window layer hands it in ready for the cat's
   x (the cat's left corner), as it does with the bounds.
5. As proposed: `Cat.RUN_PACE = 3.0`. A guess until seen on a PC.
6. As proposed: `CHASE_REACH = 8.0`.
7. In outline: when the minute is over the cat lands on the dot
   (`land`, once) and then sits. Made exact when LZ4 is cut.
8. As proposed: a tired or sleeping cat chases too, slower by
   `pace_at(energy)`; afterwards the brain's own rule for a tired
   cat sends it to sleep.
9. As proposed: ignored while held, falling or landing; picking
   the cat up ends the chase; a click on a chasing cat does
   nothing.
10. As proposed: a hidden cat's chase waits; only ticked time
    counts.
11. As proposed: no extra cost in energy. A later item if wanted.
12. As proposed: the red dot is a small topmost window of its
    own; the system's pointer is never changed. The logic says
    only whether the cat is chasing.
13. As proposed: "Laser dot" after Sleep, only where a pointer
    was handed in, ticked while on.

Decided for S1m before it went out:
- `app.py` makes one `LoginSwitch()` and hands it to `Menu` as
  `login`, at the line that makes the menu. Nothing else in the
  app changes: the Windows menu already draws a switch (S1i) and
  the driver already takes the choice.
- No test of the app may reach the registry, also not on a
  Windows PC, where `winreg` is real and a test that chooses the
  entry would write to it. So the fixture that loads the app for
  the tests puts a fake switch in place of the app's
  `LoginSwitch` for every test, and one test holds that the name
  the app uses is the class of `startup.py`.
- A try, 2026-11-30: with the switch handed in, two tests that
  exist fail, both because the menu now has six entries and they
  compare with `AS_MADE` (five):
  `test_a_right_click_on_the_real_cat_opens_the_menu_there_with_the_five_entries_and_lets_the_mouse_go`
  and
  `test_a_menu_that_cannot_open_stays_out_of_tk_is_shown_saves_once_and_ends_with_code_1`.
  Both are rewritten in place; nothing else moves.
- The first lines of `startup.py` say "Nothing hands the switch
  to the menu yet": that one sentence is put right in this item,
  and nothing else in that file.

- [x] **S1m. Windows: the app hands the menu the login switch** (done 2026-11-30, by agent `platform`; round 46; part of S1; second part of S1f; needs S1l, S1h, S1i, S1j)
  - Why: every part of "start at login" exists and none is seen:
    the app makes its menu without a switch.
  - Files: `deskcat/windows/app.py`, `tests/test_windows_app.py`;
    in `deskcat/windows/startup.py` one sentence of the first
    lines.
  - Steps: as decided above. The app's first lines and the
    comment over the menu say that the switch is handed in.
  - Tests: the fake switch in the fixture; the two tests named
    above rewritten in place for six entries; the menu the app
    opens shows "Start at login" before Quit with the tick the
    fake says, greyed out when the fake says so; a choice of it,
    through the driver as a click on the real menu goes, turns
    the fake once and the next opening shows the other way; an
    error from the switch ends the cat with a save like any other
    error in a choice (the driver's rule), not into Tk; the name
    the app uses is `startup.LoginSwitch`; no test reaches
    `winreg`. A mutation check for each. Every other test passes
    unchanged.
  - Done when: the full suite passes; only the three files
    changed, `startup.py` in its first lines only.
  - Done: `app.py` imports `LoginSwitch` and makes one at the
    line that makes the menu; its first lines and the comment
    there say so; the sentence in `startup.py` put right. In the
    tests `loaded_app` puts a fresh fake switch in for every app
    and keeps the real class as `real_switch`. 11 new test cases;
    the two tests named rewritten in place (the first is now
    `..._with_the_six_entries_...`); no other test changed. Five
    mutation checks by the agent (no switch handed in, the class
    in place of an object, the fixture not replacing it, a
    subclass named, two switches made), each seen to fail and put
    back. Checked by the main agent: the change read, the suite
    run.
  - Found by the agent, nothing changed for it: an error from the
    switch at a choice is shown, saved once and ends the cat with
    code 1; an error as the menu opens is shown and the cat
    stays; an `OSError` at a choice is swallowed by the driver;
    an error at the menu's first fill comes out of `run()` with
    no save. The real switch is written not to raise.
  - For the owner's look (W3k, written in with S1n): the entry
    stands before Quit with Windows' own tick, and the tick
    follows Task Manager.

- [x] **LZ1. Laser dot: the chase is a state of the brain** (done 2026-11-30, by agent `logic`; round 46; first item of phase A; needs nothing)
  - Why: everything else of the chase asks "is the cat chasing,
    and for how long yet?". That is the brain's to know, as with
    sleep.
  - Files: `deskcat/brain.py`, `tests/test_brain.py`.
  - Steps: as decided in pick 2 above: `CHASE`, `CHASE_SECONDS`,
    `chase()`, `end_chase()`, and in `tick` the end of the
    minute. Nothing calls them yet.
  - Tests: `chase()` from idle, from wander and from sleep gives
    CHASE with 60.0 left and no target, and draws nothing; a
    second `chase()` leaves the time left as it is; ticks count
    the minute down and draw nothing; when it is over the brain
    is idle with a time from `IDLE_SECONDS`, by one `uniform`
    draw and no draw by weight, for a tired cat too; time left
    over is dropped as in any state; `end_chase()` gives idle
    and is ignored, with no draw, in the three other states;
    `nap()` ends a chase in sleep; `wake()` and `arrived()` do
    nothing to a chase; a bad energy, hour or bounds on a tick
    is refused while chasing as always; `weights()` has no
    chase. A mutation check for each rule. Every test that
    exists passes unchanged: a seeded run without a chase draws
    what it drew.
  - Done when: the full suite passes; only the two files changed.
  - Done: `CHASE`, `Brain.CHASE_SECONDS`, `chase()`,
    `end_chase()`, and in `tick` a chase whose time is up goes to
    idle before the draw by weight; the first lines of the file,
    the class, `weights`, `tick` and `nap` name the chase. 46 new
    test cases in 11 functions; no test that existed changed. Six
    mutation checks by the agent (a draw on entry, the minute
    started again, the end through the draw by weight, `end_chase`
    without its look at the state, the minute at 30 and at 61),
    each seen to fail and put back. Checked by the main agent: the
    change read, the suite run, one mutation check of its own (the
    end of the minute taken out: 21 failed, put back).
  - For LZ2, from the agent: `Cat._show` shows a chase as idle
    until told otherwise; `Cat.pick_up` calls `wake()` and
    `arrived()`, neither ends a chase, so it needs `end_chase()`;
    the win can be seen in `Cat._think` as "chase before the
    brain's tick, idle after it".

Round 46 ended 2026-11-30 with S1m and LZ1 done (1284 tests).
"Start at login" is whole for Windows: every part is joined, none
has run on a PC.

Not sent yet (in order; each is written out to be done cold right
before it goes out):
- **S1n.** The lines for W3k from "For the owner's look" in S1a,
  S1b, S1c, S1d, S1g, S1i, S1l and S1m (the main agent, docs
  only).
- **LZ2.** `Cat.chase()`, `stop_chase()`, `chasing`: wakes the
  cat, ignored while held, falling or landing, picking up ends
  it, a click on a chasing cat does nothing (`logic`; `cat.py`,
  `tests/test_cat.py`; needs LZ1). To be looked at for its size:
  the switch and the three meetings may be two items.
- **LZP1.** `pointer(window)` in `windows/window.py`, a function
  and not a method (`platform`; needs nothing).
- Later, not cut: `LoginSwitch` counts on `login_command()` never
  raising, and `_own_folder()` asks the disk; an error at the
  menu's first fill would come out of `run()`.

Round 47, 2026-11-30, on the owner's word ("LZ2 is going to logic
and LZP1 is going to platform"): one item each. No file is shared.
LZ2 was looked at for its size and is two things, so it is cut:
- LZ2a: the cat can be told to chase and to stop, and says
  whether it is chasing (`logic`; this round).
- LZ2b: what a hand does to a chasing cat: picking it up ends the
  chase, a click does nothing (`logic`; not sent).

Decided before round 47 went out:
- `Cat.chasing`: whether the brain is in a chase. Nothing of its
  own is kept in the cat, so the two cannot disagree; the menu's
  Sleep, which naps the brain from any state, ends a chase by
  that alone.
- `Cat.chase()`: ignored while the cat is busy (held, falling,
  landing), as `nap()` is. Else the brain chases, the cat is not
  sitting, and what it shows is set at once, so a cat that slept
  is awake in the same call and not a tick later. Draws nothing.
- `Cat.stop_chase()`: the brain's `end_chase()` and the show set
  at once. Not chasing, it does nothing and draws nothing.
- Until LZ3 gives the cat a place to run to, a chasing cat stands
  where it is and shows idle; its minute runs in the brain and
  ends in idle, standing (the draw for sitting down belongs to
  the end of a walk and is not made).
- LZP1: `pointer(window)` in `windows/window.py`, a function of
  the module and not a method, as `tk_root` and `hide` are. It
  asks Tk where the pointer is now (`winfo_pointerxy()` of the
  root, both numbers of one moment) and gives it in the logic's
  coordinates, as `_pointer(event)` gives a mouse event's:
  `(x, ground - y)`. None when Windows gives no work area, when
  Tk cannot say (its error), and when Tk says (-1, -1), its
  answer for a pointer that is not on this screen (from memory,
  not seen on a PC). Never raises: it will be asked inside the
  tick, where an error ends the cat. Moving the place so that
  the cat's middle, not its left corner, comes under the dot is
  LZP4's, in the app.

- [x] **LZ2a. Laser dot: the cat can be told to chase and to stop** (done 2026-11-30, by agent `logic`; round 47; phase A; first part of LZ2; needs LZ1)
  - Why: the brain can chase (LZ1) and nothing reaches it. The
    loop and the menu will speak to the cat, not to its brain.
  - Files: `deskcat/cat.py`, `tests/test_cat.py`.
  - Steps: `chasing`, `chase()`, `stop_chase()` as decided above;
    the class's first lines name them. `_show` is not changed: a
    chase falls through to idle, and a comment says until when.
  - Tests: `chase()` on a standing, a sitting, a walking and a
    sleeping cat: chasing, not sitting, not asleep, showing idle,
    at once and with no draw; ignored while held, while falling
    and while landing; a second `chase()` does not start the
    minute again; ticks through the minute leave the cat where
    it stands, take the energy of a cat that is awake, and end
    with a cat that is not chasing, standing, with one `uniform`
    draw and no other; `stop_chase()` ends it at once and is
    ignored, with no draw, when the cat is not chasing; `nap()`
    on a chasing cat gives a sleeping cat that is not chasing. A
    mutation check for each rule. Every test that exists passes
    unchanged.
  - Done when: the full suite passes; only the two files changed.
  - Done: `Cat.chasing` (asked of the brain each time),
    `Cat.chase()`, `Cat.stop_chase()`; a comment in `_show`, the
    class's first lines. `_think`, `nap`, `pick_up` and `poke`
    untouched. 17 new test cases in 8 functions; no test that
    existed changed; `tests/test_cat.py` now takes `twin_of` from
    `tests/test_brain.py`. Mutation checks by the agent: not
    ignored while busy, sitting not cleared, no show in `chase()`,
    a flag of its own: each seen to fail and put back. Checked by
    the main agent: the change read, the suite run, one mutation
    check of its own (busy not looked at: 1 failed, put back).
  - Known and left: with the show left out of `stop_chase()` no
    test fails yet, since a chasing cat shows idle already and
    stopping changes nothing to see. LZ3 closes it: once a
    running cat shows a walk, the test that stopping shows idle
    at once.
  - For LZ2b, from the agent: picking a chasing cat up leaves it
    chasing today (shown dragged, the minute waits); a click on a
    chasing cat sets sitting and shows "sit" until the next tick.
  - For LZ3, from the agent: tests should tick 0.5 s for a
    minute's exact end (600 ticks of 0.1 s may end one late); the
    file's `Rigged` generator never changes, so a draw is seen
    only with a real one (the new helper `a_cat`).

- [x] **LZP1. Windows: where the pointer is, asked at any time** (done 2026-11-30, by agent `platform`; round 47; phase B; needs nothing)
  - Why: the cat is told about the mouse only when it is on the
    cat. A chase needs the pointer wherever it is.
  - Files: `deskcat/windows/window.py`,
    `tests/test_windows_window.py`.
  - Steps: `pointer(window)` as decided above. Nothing calls it
    yet.
  - Tests: the place in the logic's coordinates against the fake
    work area, for several places; it follows a work area that
    changed; None for no work area, for Tk's error and for
    (-1, -1), and a place with only one -1 is a place; nothing
    raises; asking does nothing to the window (no call but the
    one question); it is a function of the module and no method
    of `CatWindow` (the two windows keep the same methods); the
    Tk name it uses is one the real tkinter has (the test of
    names that exists). A mutation check for each rule. Every
    test that exists passes unchanged.
  - Done when: the full suite passes; only the two files changed.
  - Done: `pointer(window)` after `hide`, as decided; with no
    work area Tk is not asked at all. In the tests the fake `Tk`
    answers `winfo_pointerxy` with what a test set, and the fake
    module has `TclError`. 15 new test cases in 7 functions. One
    test that existed got one line, as allowed:
    `test_every_tkinter_class_and_method_used_exists_in_the_real_tkinter`
    now also says that `winfo_pointerxy` is among the names it
    looked up. Ten mutation checks by the agent (y not turned
    over, the top edge, (-1, -1) as a place, one -1 as none, the
    `OSError` let out, the `TclError` let out, asked twice,
    another call on Tk, the name misspelt, made a method too),
    each seen to fail and put back. Checked by the main agent:
    the change read, the suite run.
  - Known and left: this Python has no Tk, so `winfo_pointerxy`
    was looked up in tkinter's source and never called;
    `TclError` is not looked up at all (the check sees calls
    only).
  - For the owner's look (W3k): on a second screen, whether Tk
    says (-1, -1) or gives places below zero (a real pixel at
    (-1, -1) up-left of the main screen would be read as none);
    on a display scaled to 125% or 150%, whether Tk's pointer
    and the work area count in the same pixels.

Round 47 ended 2026-11-30 with LZ2a and LZP1 done (1316 tests).
The cat can be told to chase and stands still while it does;
Windows can be asked where the pointer is. Nothing calls either.

Not sent yet (in order; each is written out to be done cold right
before it goes out):
- **LZ2b.** Picking a chasing cat up ends the chase; a click on a
  chasing cat does nothing (`logic`; `cat.py`,
  `tests/test_cat.py`; needs LZ2a).
- **LZP2.** The dot's window: a small topmost window with a red
  disc, made, shown, hidden (`platform`; new `windows/dot.py`,
  `tests/test_windows_dot.py`; needs nothing). To be looked at
  for its size first.
- **S1n.** The lines for W3k (the main agent, docs only).
- Then LZ3 (the cat runs to the pointer it is handed), LZ4 (the
  win), LZ5 to LZ7, LZP3 to LZP5, LZA1 to LZA4, as in the plan.

Round 48, 2026-11-30, on the owner's word ("LZ2B is going for
logic and LZP2 is for platform"): one item each. No file is
shared. LZP2 was looked at for its size and is two things, so it
is cut:
- LZP2a: the dot's window is made, with its disc, and nothing is
  on the screen (`platform`; this round).
- LZP2b: it is shown, hidden and put at a place (`platform`; not
  sent). LZP3, the following, comes after it.

Decided before round 48 went out:
- LZ2b: `pick_up` ends a chase, with the brain's `end_chase()`
  beside `wake()` and `arrived()`: a cat is put down standing,
  whatever it did before. One `uniform` draw, only for a cat that
  was chasing. A chase that was ended this way stays ended: it is
  not taken up again when the cat is dropped.
- LZ2b: `poke` on a chasing cat does nothing at all: it stays
  chasing, is not sat down, its minute goes on, nothing is drawn.
  A click is how a user would try to catch the pointer back from
  the cat, not a wish to end the game. The look comes after the
  one for busy.
- LZP2a: the dot is a class `Dot` in a new file
  `deskcat/windows/dot.py`, made with the cat's Tk root
  (`Dot(root)`), as a `tkinter.Toplevel` of it: a second root
  would be a second Tk. Hidden first of all (`withdraw()`), then
  no border, on top, the cat window's `KEY_COLOUR` as its
  see-through colour and background (one key colour for the
  whole cat, taken from `window.py`), `DOT_SIDE = 14` screen
  pixels square. In it one `tkinter.Canvas` of the same size with
  no border and no highlight, and on that one filled circle from
  edge to edge in `DOT_COLOUR = "#ff1a1a"`, outline the same.
  No timer and no main loop. Size and colour are guesses until
  seen on a PC.
- For LZP2b and LZP3, noted now so the window is made for it:
  Windows is believed to pass a click on the see-through colour
  to what is underneath, but not one on the red. So the disc will
  stand up-left of the pointer's tip, touching it, and the tip's
  own pixel stays clear: every click still lands on what the
  user aims at. No click-through style is set by hand.

- [x] **LZ2b. Laser dot: a chasing cat picked up or clicked** (done 2026-11-30, by agent `logic`; round 48; phase A; second part of LZ2; needs LZ2a)
  - Why: today a chasing cat that is picked up goes on chasing
    in the hand, and a click sits it down until the next tick.
  - Files: `deskcat/cat.py`, `tests/test_cat.py`.
  - Steps: as decided above, in `pick_up` and in `poke`; their
    first lines and the class's say so.
  - Tests: a chasing cat picked up is held, not chasing, shows
    dragged, by one `uniform` draw and no other; dropped above
    the ground it falls, lands and stands, and never chases
    again by itself, also past the time its minute would have
    ended; dropped on the ground it stands; a cat that is not
    chasing is picked up exactly as before (no new draw). A
    click on a chasing cat: still chasing, not sitting, shows
    idle, no draw, and the chase ends when it would have; after
    the chase a click sits the cat down as before. A mutation
    check for each rule. Every test that exists passes
    unchanged.
  - Done when: the full suite passes; only the two files changed.
  - Done: `end_chase()` in `pick_up` beside `wake()` and
    `arrived()`; in `poke` a look for a chase after the one for
    busy; their first lines and the class's. `tick`, `_think` and
    `_show` untouched. 9 new test cases in 5 functions; no test
    that existed changed. Three mutation checks by the agent
    (`end_chase()` out of `pick_up`, the look out of `poke`,
    `poke` ending the chase), each seen to fail and put back.
    Checked by the main agent: the change read, the suite run.
  - For LZ3, from the agent: the mutation left open in LZ2a is
    still open (the show in `stop_chase()`); a chase begun from a
    walk leaves the cat facing as it was; `poke` in a chase
    returns before the show, which holds while only a tick
    changes what a chasing cat shows.

- [x] **LZP2a. Windows: the dot's window is made** (done 2026-11-30, by agent `platform`; round 48; phase B; first part of LZP2; needs nothing)
  - Why: the red dot the cat chases has to be something on the
    screen. The system's pointer is never changed (it would stay
    changed after a crash), so the dot is a small window of its
    own.
  - Files: new `deskcat/windows/dot.py`, new
    `tests/test_windows_dot.py`.
  - Steps: `Dot`, `DOT_SIDE`, `DOT_COLOUR` as decided above.
    Nothing makes one yet.
  - Tests: with a fake tkinter (the one of the window's tests,
    with what it lacks added in the new test file): the window
    is a `Toplevel` of the root it was given and no `Tk` is
    made; `withdraw` is the first thing asked of it; no border,
    on top, the key colour see-through and as background, 14 by
    14; the canvas fills it with no border and no highlight; one
    circle from edge to edge, fill and outline `DOT_COLOUR`;
    `DOT_COLOUR` is not the key colour and is written as the key
    colour is (lower case, six digits); nothing is shown, no
    timer is set, no main loop started; every Tk name the file
    uses is one the real tkinter has (the check the window's
    tests have); no other test sees the fake. A mutation check
    for each rule. Every test that exists passes unchanged.
  - Done when: the full suite passes; only the two new files
    exist beside what was there.
  - Done: `deskcat/windows/dot.py` with `DOT_SIDE`, `DOT_COLOUR`
    and `Dot(root)`, made as decided; the window and the canvas
    are kept as `_window` and `_canvas`. The circle is
    `create_oval(0, 0, 13, 13)`: the outline is drawn on the
    corner pixels themselves, so 0 to 13 is 14 across, and 14 as
    the far corner would be cut off (from memory). 10 tests in
    `tests/test_windows_dot.py`; `Toplevel` and `Canvas` are
    added to the window's fake inside that file only. Twelve
    mutation checks by the agent (a `Tk()`, `withdraw` not first,
    no see-through colour, not on top, the disc in the key
    colour, two discs, a `deiconify`, an `after`, the far corner
    at 14, a border, a key colour of its own, the canvas on the
    root), each seen to fail and put back. Checked by the main
    agent: the file read, the suite run, one mutation check of
    its own (the outline in the key colour: 1 failed, put back).
  - For the owner's look (W3k): whether the circle is whole and
    round at 14 pixels; whether a pink rim shows at its edge;
    whether size and red look right beside the cat, also on a
    scaled display.
  - For LZP2b, from the agent: Tk places a window by its top-left
    corner, so "up-left of the tip" is the place less `DOT_SIDE`
    both ways; `geometry` sets only the size here, a place is
    `+x+y`; the test holds the order of all ten calls of
    `__init__`.

Round 48 ended 2026-11-30 with LZ2b and LZP2a done (1335 tests).
LZ2 is whole: a cat can be told to chase and to stop, and a hand
or a click meets a chasing cat rightly. The dot's window can be
made. Nothing calls either.

Not sent yet (in order; each is written out to be done cold right
before it goes out):
- **LZ3.** The cat runs to the pointer it is handed:
  `Cat.tick(seconds, now, pointer_x=None)`, `RUN_PACE`,
  `CHASE_REACH`, shows the walk while it runs (`logic`; `cat.py`,
  `tests/test_cat.py`; needs LZ2). To be looked at for its size
  first; it also closes the mutation left open in LZ2a.
- **LZP2b.** The dot is shown, hidden and put at a place, its
  disc up-left of the place (`platform`; `windows/dot.py`,
  `tests/test_windows_dot.py`; needs LZP2a). To be looked at for
  its size first.
- **S1n.** The lines for W3k (the main agent, docs only).
- Then LZ4 (the win), LZ5 to LZ7, LZP3 to LZP5, LZA1 to LZA4, as
  in the plan.

Round 49, 2026-11-30, on the owner's word ("LZ3 is for logic and
LZP2B is for platform"): one item each. No file is shared. Both
were looked at for their size and each is two things, so both are
cut:
- LZ3a: a chasing cat moves toward the pointer it is handed
  (`logic`; this round).
- LZ3b: what it shows while it does: the walk while it runs, idle
  at the dot, idle at once when stopped; closes the mutation left
  open in LZ2a (`logic`; not sent).
- LZP2b: the dot is shown and hidden (`platform`; this round).
- LZP2c: the dot is put at a place, its disc up-left of it
  (`platform`; not sent). LZP3, the following, comes after it.

Decided before round 49 went out:
- LZ3a: `Cat.tick(seconds, now, pointer_x=None)`. The third is
  where the dot is, as an x for the cat (its left corner; the
  window layer has already moved it by half the cat). It is
  looked at only by a cat that is chasing and on its feet; any
  other cat does not look at it at all, also not to refuse a bad
  one, and ticks exactly as before.
- `Cat.RUN_PACE = 3.0`: a chase is three times the walk, 180
  points a second, times `pace_at(energy)` as for a walk, so a
  tired cat runs at 108. `Cat.CHASE_REACH = 8.0` points. Both
  are guesses until seen on a PC.
- The place the cat runs to is the pointer brought inside the
  ground (`x_range`), as the world would bring it. Farther from
  it than `CHASE_REACH`, the cat runs toward it with
  `World.walk_toward` and never past it. Within `CHASE_REACH`
  (the edge counts as within) it stands and does not turn: a
  hand that trembles must not flip the cat left and right.
- With no pointer (None) a chasing cat stands, and its minute
  runs on. On the tick in which the minute ends the cat does not
  run: the brain is asked first.
- Running draws nothing from the generator and costs the energy
  of a cat that is awake, no more (pick 11).
- A pointer that is no real number, in a chase, is refused by the
  world with its ValueError and comes out of `tick`. Keeping such
  a one away from the cat is the loop's (LZ6).
- What a running cat shows is LZ3b's. Until then it shows idle
  while it moves; no test of LZ3a holds that.
- LZP2b: `Dot.show()` and `Dot.hide()`, methods of the dot (it
  has no twin on macOS to keep in step with). They ask the dot's
  own `Toplevel` to `deiconify` and to `withdraw`, and nothing
  else: never the root, which is the cat's window and may be
  hidden for a full-screen app while the dot is asked to show.
  Nothing is remembered: shown twice or hidden twice asks Tk
  twice, which changes nothing. Size, place and disc are kept
  through both.

- [x] **LZ3a. Laser dot: a chasing cat moves toward the pointer** (done 2026-11-30, by agent `logic`; round 49; phase A; first part of LZ3; needs LZ2)
  - Why: a chasing cat stands still. This is the chase itself.
  - Files: `deskcat/cat.py`, `tests/test_cat.py`.
  - Steps: `tick` takes `pointer_x` and hands it to `_think`;
    there, after the brain's tick, a cat still chasing runs as
    decided above. `RUN_PACE`, `CHASE_REACH`. `_show` is not
    changed.
  - Tests: a rested chasing cat moves 180 points a second toward
    a pointer on its right and on its left and faces that way; a
    tired one 108, one in between by `pace_at`; it arrives and
    never passes; within 8.0 it stands and does not turn, at
    exactly 8.0 too, just beyond it moves; with None it stands;
    a pointer beyond an edge takes it to that edge and no
    farther; a bad pointer in a chase is a ValueError; a cat
    that is not chasing (standing, walking, asleep, held,
    falling) ticks exactly as without a pointer, a bad one
    included; on the tick the minute ends it does not move, and
    the minute ends when it would have; running draws nothing;
    the energy falls as for a cat that is awake. A mutation
    check for each rule. Every test that exists passes
    unchanged.
  - Done when: the full suite passes; only the two files changed.
  - Done: `Cat.RUN_PACE`, `Cat.CHASE_REACH`;
    `tick(seconds, now, pointer_x=None)` hands the pointer to
    `_think`, which after the brain's tick calls the new
    `_run_toward(pointer_x, seconds)` for a cat still chasing
    with a pointer. A bad pointer is refused there by the world's
    own rule for a number (a copy of it), before it is brought
    inside the ground, wherever the cat stands; `True` and
    `10**400` are refused too. `_show` untouched. 68 new test
    cases in 12 functions; no test that existed changed. Nine
    mutation checks by the agent (no `RUN_PACE`, no `pace_at`,
    no reach, `<` for `<=`, the run before the brain's tick, the
    pointer looked at when not chasing, None not guarded, the
    number check out, only the type checked), each seen to fail
    and put back. Checked by the main agent: the change read, the
    suite run, one mutation check of its own (`<` for `<=`: 1
    failed, put back).
  - As decided, and held by a test: the cat does not always end
    on the pointer itself. A step that lands within 8.0 of it is
    the last: from 500 toward 480 in ticks of 0.1 s it stands at
    482.
  - For LZ3b, from the agent: nothing says "ran on this tick"
    yet; `_run_toward` is the one place, it ran exactly when it
    reached `walk_toward`. A flag for it must be set on every
    `_think` and cleared in `chase()`, or a second chase starts
    by showing the walk of the first. The tests' new helper
    `faces(pet)` tells the facing whatever is shown.

- [x] **LZP2b. Windows: the dot is shown and hidden** (done 2026-11-30, by agent `platform`; round 49; phase B; second part of LZP2; needs LZP2a)
  - Why: the dot's window is made and can never be seen.
  - Files: `deskcat/windows/dot.py`,
    `tests/test_windows_dot.py`.
  - Steps: `show()` and `hide()` as decided above. `__init__` is
    not changed. The file's first lines say what is there now.
  - Tests: `show()` asks the dot's window to `deiconify`, once,
    and asks nothing else of anything; `hide()` likewise with
    `withdraw`; neither is ever asked of the root; a new dot has
    had no `deiconify`; show, hide, show is three calls in that
    order; no timer, no new size or place, the canvas untouched;
    the names are ones the real tkinter has. A mutation check for
    each rule. Every test that exists passes unchanged.
  - Done when: the full suite passes; only the two files changed.
  - Done: `Dot.show()` asks the dot's window to `deiconify`,
    `Dot.hide()` to `withdraw`, nothing else, no flag; `__init__`
    unchanged; the file's first lines say what is there. 6 new
    tests. Eight mutation checks by the agent (`show()` on the
    root, `hide()` on the root, a lift, a place, a destroy, a
    flag on `show()`, a flag on `hide()`, the canvas touched),
    each seen to fail and put back. Checked by the main agent:
    the change read, the tests run.
  - One test that existed got one word, allowed after the agent
    stopped and asked:
    `test_every_tkinter_class_and_method_the_dot_uses_exists_in_the_real_tkinter`
    holds the exact list of Tk's methods that `dot.py` uses, and
    `deiconify` is new in it. The brief had said the check takes
    new names by itself; it does not.
  - For the owner's look (W3k): whether a dot that is shown takes
    typing away from the app in front; whether it comes up behind
    the cat; whether it shows in the taskbar or in Alt-Tab.
  - For LZP2c, from the agent: `SHOWN` and `HIDDEN` in the test
    file are the two rows of the log to compare with; a place set
    while hidden should be kept by `deiconify`, as the cat's is
    (believed, not seen); the size test holds one `geometry`
    call, so a place adds to it; the list of names gets nothing
    new (`geometry` is in it).

Round 49 ended 2026-11-30 with LZ3a and LZP2b done (1409 tests).
A chasing cat that is handed a pointer runs to it, showing idle
while it does; the dot can be shown and hidden. Nothing calls
either.

Not sent yet (in order; each is written out to be done cold right
before it goes out):
- **LZ3b.** What a chasing cat shows: the walk on a tick it ran,
  idle when it stands at the dot or has no pointer, idle at once
  when stopped; closes the mutation left open in LZ2a (`logic`;
  `cat.py`, `tests/test_cat.py`; needs LZ3a).
- **LZP2c.** The dot is put at a place: its disc up-left of it,
  touching it, in the logic's coordinates as `pointer(window)`
  gives them (`platform`; `windows/dot.py`,
  `tests/test_windows_dot.py`; needs LZP2b).
- **S1n.** The lines for W3k (the main agent, docs only).
- Then LZ4 (the win), LZ5 to LZ7, LZP3 to LZP5, LZA1 to LZA4, as
  in the plan.

Round 50, 2026-11-30, on the owner's word ("LZ3B to logic and
LZP2C to platform"): one item each. No file is shared. Both were
looked at for their size: each is one thing, and goes out whole.

Decided before round 50 went out:
- LZ3b: a chasing cat shows the walk on a tick in which it ran,
  and idle on a tick in which it stood (at the dot, at the edge,
  with no pointer). "Ran" is: `_run_toward` reached
  `walk_toward`, which then always moves the cat. The cat keeps
  that as one flag, put to "did not run" at the start of every
  `_think` and in `chase()`, so a new chase begins standing
  whatever the last one ended with.
- The walk is shown only for a cat that is chasing AND ran: a
  flag left over from a chase that has ended never shows. So a
  cat stopped in mid-run (`stop_chase()`, the minute's end,
  picked up, Sleep) shows what it then is, at once. That is what
  makes the show in `stop_chase()` visible to a test, and closes
  the mutation left open in LZ2a.
- The walk's frames play at their own speed, as in a walk. That
  the legs may slide at three times the walk is for the owner's
  look, and for the run frames of phase C.
- LZP2c: `Dot.move_to(x, y)` takes a place in Tk's own counting
  (screen pixels from the top-left corner of the screen, y
  downward), as `winfo_pointerxy()` gives the pointer and as the
  cat's menu is handed its place. Not the logic's coordinates:
  the dot has nothing to do with the ground, and so no work area
  is asked and none can be missing. (The pointer for the CAT
  still goes through `pointer(window)` in the logic's
  coordinates.)
- The dot's window is put with its lower right corner at the
  place: its top-left at `(round(x) - DOT_SIDE, round(y) -
  DOT_SIDE)`, one `geometry` call with the place only
  (`+left+top`, no size in it). So the disc stands up-left of
  the place, its last pixel is the one up-left of the place's
  own, and the place's pixel, where the pointer's tip is, is
  outside the window: a click there goes to what is under it.
- Nothing else is asked: it is not shown by being placed, and a
  place given while hidden is believed to be kept until it is
  shown (as the cat's is; not seen). Numbers are taken as Tk
  gives them and rounded, as `CatWindow.move_to` does; a place
  left of or above the screen is written as Tk writes it
  (`+-14+-14`).

- [x] **LZ3b. Laser dot: what a chasing cat shows** (done 2026-11-30, by agent `logic`; round 50; phase A; second part of LZ3; needs LZ3a)
  - Why: a running cat shows idle and glides. And the show in
    `stop_chase()` could not be seen by any test.
  - Files: `deskcat/cat.py`, `tests/test_cat.py`.
  - Steps: the flag as decided, set in `_run_toward`, cleared at
    the start of `_think` and in `chase()`; in `_show` a cat
    that is chasing and ran shows "walk", before the look for
    sitting or idle; the comment there that says "until LZ3" is
    put right.
  - Tests: a chasing cat shows the walk, facing the way it ran,
    on a tick it ran; idle on a tick it stood within reach, at
    an edge, with no pointer; run then stand and stand then run
    change it on that tick; `stop_chase()` after a tick it ran
    shows idle at once, with no tick; a new chase right after
    shows idle at once and on a tick with no pointer; picked up
    in mid-run it shows dragged, then falls, lands and stands,
    never the walk; the minute ending after a tick it ran shows
    idle, standing; Sleep in mid-run shows sleep; a cat that is
    not chasing shows exactly what it showed before, with a
    pointer handed in. A mutation check for each rule, the show
    left out of `stop_chase()` among them. Every test that
    exists passes unchanged.
  - Done when: the full suite passes; only the two files changed.
  - Done: one flag, `_ran`: down in `__init__`, at the start of
    every `_think` and in `chase()`, up in `_run_toward` just
    before `walk_toward`. In `_show` a new branch after sleep and
    before the last one: chasing and `_ran` shows "walk"; the old
    comment put right. 16 new test cases in 9 functions; no test
    that existed changed. Six mutation checks by the agent (the
    flag not cleared in `_think`, not cleared in `chase()`, the
    walk whenever chasing, the walk for the flag alone, the show
    out of `stop_chase()`, the show out of `chase()`), each seen
    to fail and put back. Checked by the main agent: the change
    read, the suite run, and the mutation left open in LZ2a run
    again here (the show out of `stop_chase()`: 1 failed, put
    back). It is closed.
  - For LZ4, from the agent: the win is seen in `_think` as
    "chase before the brain's tick, idle after", and only the
    minute's end does that there. Tests that exist hold "idle and
    not sitting" on that tick and will move with LZ4:
    `..._then_stands_idle_by_one_draw`,
    `..._minute_ends_when_it_would_have`,
    `test_a_click_sits_the_cat_down_again_...`,
    `test_the_minute_ending_right_after_...`, and the one for a
    tired cat. Their whole names are found by a try before LZ4
    goes out. The cat stands up to 8 points short of the dot or
    of an edge when it wins.

- [x] **LZP2c. Windows: the dot is put at a place** (done 2026-11-30, by agent `platform`; round 50; phase B; third part of LZP2; needs LZP2b)
  - Why: the dot can be shown, and only where Windows happens to
    put a new window.
  - Files: `deskcat/windows/dot.py`,
    `tests/test_windows_dot.py`.
  - Steps: `move_to(x, y)` as decided above. `__init__`,
    `show()` and `hide()` are not changed. The file's first
    lines say what is there now.
  - Tests: for several places the one `geometry` call and its
    text, nothing else asked of anything; the place's own pixel
    is outside the window and the window's last pixel is the one
    up-left of it; numbers with a fraction are rounded first;
    the top-left corner of the screen gives `+-14+-14`; no size
    in the text; not shown by it, and show and hide after it ask
    for no place; the root is never asked; it follows
    `DOT_SIDE`. A mutation check for each rule. Every test that
    exists passes unchanged (`geometry` is already in the list
    of Tk's names).
  - Done when: the full suite passes; only the two files changed.
  - Done: `Dot.move_to(x, y)`: `left, top = round(x) - DOT_SIDE,
    round(y) - DOT_SIDE`, one `geometry(f"+{left}+{top}")` on the
    dot's own window; `__init__`, `show()`, `hide()` unchanged;
    the file's first lines say what is there. 16 new test cases
    in 8 functions; no test that existed changed, the list of
    names included. Eleven mutation checks by the agent (the side
    not taken off, one less than the side, only x shifted, only y
    shifted, a size in the text, a `deiconify`, asked of the
    root, the side taken off before rounding, not rounded, x and
    y swapped, the side fixed at 14), each seen to fail and put
    back. Checked by the main agent: the change read, the tests
    run.
  - Known: "the side taken off before rounding" differs from the
    rule only for an odd side and a place at a half; the test for
    it uses a side of 9. With 14 nothing on a screen differs.
  - For the owner's look (W3k): whether Tk takes `+-14+-14`;
    whether a place given while hidden is kept; whether a click
    at the pointer's tip really goes past the dot.
  - For LZP3, from the agent: `move_to` takes the numbers of
    `winfo_pointerxy()` as they are; the same place twice asks Tk
    twice, nothing is remembered; the tests' helper
    `placed(left, top)` gives the row of the log to compare with.

Round 50 ended 2026-11-30 with LZ3b and LZP2c done (1441 tests).
LZ3 is whole: a chasing cat runs to the pointer it is handed and
shows the walk while it runs. LZP2 is whole: the dot's window is
made, shown, hidden and placed. Nothing calls either.

Not sent yet (in order; each is written out to be done cold right
before it goes out):
- **LZ4.** The win: when the minute is over the cat lands on the
  dot (`land`, once) and then sits (`logic`; `cat.py`,
  `tests/test_cat.py`; needs LZ3). To be made exact and looked
  at for its size first; a try first for the tests that move
  (about five, named in part above).
- **LZP3.** The dot follows the pointer on a timer of its own
  (`platform`; `windows/dot.py`, `tests/test_windows_dot.py`;
  needs LZP2). To be looked at for its size first: the timer,
  its rate, who starts and stops it, an error inside it.
- **S1n.** The lines for W3k (the main agent, docs only).
- Then LZ5 to LZ7, LZP4, LZP5, LZA1 to LZA4, as in the plan.

### Round 51 (2026-11-30, chat `fun-shi-v2-main`): LZ4a, LZP3a

Asked by the owner: "LZ4 to logic and LZP3 to platform". One item
each. Both were looked at for their size first and both were cut:
only the first part of each goes out. The two agents (`logic`,
`platform`) are started in this chat, once.

LZ4 is cut in two, because "lands and then sits" is two things:
- LZ4a (goes out): the win shows. On the tick the chase's minute
  ends the cat plays `land` once, where it stands, and after it
  stands idle as it does today.
- LZ4b (not sent): after the land the cat sits.

Decided for LZ4a before it went out:
- The win is the end of the chase's minute and nothing else. In
  `Cat._think` it is seen as "chase before the brain's tick, idle
  after": only the minute's end does that there. A chase ended by
  `stop_chase()`, by a hand (`pick_up`) or by the menu's Sleep
  (`nap`) is no win and shows no `land`.
- The cat is not moved by the win. It lands where it stands: up
  to `CHASE_REACH` short of the dot or at an edge, and wherever
  it is when the dot ran away from it or there was no dot
  (`pointer_x` None). One rule for all of these: the minute is
  the game, and a cat that never got there still ends it the same
  way. Putting the cat on the dot would be a jump across the
  screen.
- The land is the one a fall ends with, and is kept the same way:
  `self._landing = True`. So the cat is busy for it, as after a
  fall: the brain waits (the idle time it drew begins when the
  land is over), a click, the menu's Sleep and `chase()` are
  ignored, and `pick_up` ends it. `land` is two frames at 10 a
  second: 0.2 s.
- Nothing is drawn for it: the generator is asked what it was
  asked before and in the same order (the brain's one draw for
  its idle time), so every seeded test keeps its draws.
- A tired cat wins too; after the land the brain's own rule sends
  it to sleep when its idle time is up.
- Tried on a copy by the main agent right before it went out (the
  three lines in `_think`, then put back): 8 cases in 5 functions
  of `tests/test_cat.py` fail and nothing else in the suite
  (1433 pass). They hold "idle" on the tick the minute ends:
  `test_a_chasing_cat_stands_where_it_is_for_its_minute_and_then_stands_idle_by_one_draw`
  (4 cases),
  `test_a_tired_cat_chases_too_and_is_not_asleep_on_the_tick_its_minute_ends`,
  `test_a_click_does_nothing_to_a_chasing_cat_and_its_minute_ends_when_it_would_have`,
  `test_a_click_sits_the_cat_down_again_once_its_chase_has_ended`,
  `test_the_minute_ending_right_after_a_tick_in_which_the_cat_ran_leaves_it_standing_idle`.

LZP3 is cut in three:
- LZP3a (goes out): one step of following. `Dot.follow()` asks
  where the pointer is and puts the dot there.
- LZP3b (not sent): the timer that calls it, its rate, starting
  and stopping it.
- LZP3c (not sent; may fall into LZP5): showing starts it and
  hiding stops it.

Decided for LZP3a before it went out:
- `Dot.follow()` asks the dot's own window once,
  `self._window.winfo_pointerxy()`, and hands the two numbers as
  they are to `move_to`. Not `pointer(window)` of
  `windows/window.py`: that one answers in the logic's counting
  (up from the ground) and needs the work area and the cat's
  window; the dot is placed in Tk's own counting and needs
  neither.
- A pointer that is not on this screen (both numbers -1, as in
  `pointer()`; only one of them at -1 is a real place): the dot
  is not moved and stays where it was.
- `tkinter.TclError` (a window that is gone) is caught: nothing
  is moved and nothing is raised, because this is to run inside a
  timer. No other error is caught.
- It gives nothing back, shows nothing, sets no timer and never
  asks the root.

- [x] **LZ4a. Laser dot: the cat lands when its minute is over** (done 2026-11-30, by agent `logic`; round 51; phase A; first part of LZ4; needs LZ3)
  - Why: a chase ends with the cat simply standing; the game has
    no end that is seen. The cat is to win.
  - Files: `deskcat/cat.py`, `tests/test_cat.py`.
  - Steps: in `_think`, note whether the brain is in a chase
    before its tick; when it was and is idle after it, set
    `self._landing = True`. Nothing else is changed: `_show`
    already shows `land` for it and `tick` already ends it when
    the animation is over. The class's first lines say it.
  - Tests: on the tick the minute ends the cat shows `land`, is
    not chasing, is not sitting and has not moved, also with the
    pointer far away and with no pointer; the land is over after
    0.2 s and the cat then stands idle, not sitting; during it a
    click, Sleep and `chase()` do nothing and the brain's time
    does not run; picked up during it the cat is held and, put
    down on the ground, stands with no second land; no land after
    `stop_chase()`, `pick_up` or `nap`; a tired cat lands too and
    sleeps afterwards by the brain's rule; the generator is asked
    nothing more. The five functions named above are changed only
    as far as the land needs. A mutation check for each rule.
  - Done when: the full suite passes; only the two files changed;
    no test outside the five named ones changed.
  - Done: in `Cat._think`, `chased = brain.state == CHASE` before
    the brain's tick and, after the run, `if chased and
    brain.state == IDLE: self._landing = True`; the class's first
    lines say it. 16 new test cases in 8 functions and a helper
    `winner()`. The five named tests changed only for the land
    ("idle" became "land" on the end tick, the runs after it
    begin with one "land", one `tick(0.2)` before the click);
    three of them were renamed because their names were no longer
    true (`..._then_lands_and_stands_idle_by_one_draw`,
    `..._has_ended_and_it_has_landed`,
    `..._lands_it_and_leaves_it_standing_idle`). Twelve mutation
    checks by the agent (no land; a land after `stop_chase()`,
    after `nap()`, kept across ticks; a land when the brain was
    not chasing, or had not gone idle; `pick_up` keeps the land;
    the cat moved by the win; one more draw; the brain ticks
    during the land; the landing not busy; sits on the win), each
    seen to fail and put back. Checked by the main agent: the
    change read, the suite run, one mutation run again (the land
    without "idle after": 42 failed, put back).
  - For LZ4b, from the agent: `_sitting = True` on the win tick
    fails 11 test functions that hold "not sitting" during or
    after the land; the land is cleared in `tick` before `_think`
    is reached, so "sit after the land" needs a hook of its own
    there; `pick_up` during the land must still leave the cat
    standing.

- [x] **LZP3a. Windows: the dot goes to where the pointer is, once** (done 2026-11-30, by agent `platform`; round 51; phase B; first part of LZP3; needs LZP2)
  - Why: the dot can be put at a place, and nothing asks where
    the pointer is for it.
  - Files: `deskcat/windows/dot.py`,
    `tests/test_windows_dot.py`.
  - Steps: `follow()` as decided above. `__init__`, `show()`,
    `hide()` and `move_to()` are not changed. The file's first
    lines say what is there now. The fake Toplevel of the tests
    (`add_dot_fakes`) learns to answer `winfo_pointerxy`;
    `tests/test_windows_window.py` is not touched.
  - Tests: one `winfo_pointerxy` on the dot's own window and then
    the one `geometry` call of that place, nothing else asked of
    anything; several places; (-1, -1) asks and moves nothing;
    (-1, 5) and (5, -1) are places; a `TclError` moves nothing
    and is not raised; another error is raised; nothing is given
    back; not shown, no timer, the root never asked; twice asks
    twice. `winfo_pointerxy` joins the list of Tk's names in
    `test_every_tkinter_class_and_method_the_dot_uses_exists_in_the_real_tkinter`.
    A mutation check for each rule.
  - Done when: the full suite passes; only the two files changed;
    no other test that exists changed.
  - Done: `Dot.follow()`: `x, y = self._window.winfo_pointerxy()`
    inside a `try` that catches `tkinter.TclError` and returns;
    `(x, y) == (-1, -1)` returns; else `self.move_to(x, y)`. The
    file's first lines say what is there. 21 new test cases in 10
    functions; the fake Toplevel answers `winfo_pointerxy`. The
    one test that existed and changed is the list of Tk's names.
    Seventeen mutation checks by the agent (asked of the root;
    moved at (-1, -1); not moved at (-1, 5) or (5, -1); the error
    let through; every error swallowed; x and y swapped; a
    `deiconify`; something given back; asked twice; `move_to`
    gone round; a timer; never moved; one pixel off), each seen
    to fail and put back.
  - Changed by the main agent after the read: the agent had
    written the call as `place = self.move_to; place(x, y)`,
    because the test of Tk's names takes a call on anything for
    one of Tk's and would have asked the real tkinter for
    `move_to`. The source now says `self.move_to(x, y)`, and that
    test hands `{"self"}` to `used_in_source` as plain: a call on
    the dot itself is the dot's own. A source is not bent round a
    test. Checked: the suite run, and one mutation run again
    (`geometry` called in `follow()` itself: 2 failed, put back).
  - For the owner's look (W3k): whether Tk really answers
    (-1, -1) for a pointer that is not on this screen; whether
    the disc stands up-left of the pointer's tip; whether a place
    set while hidden is kept.
  - For LZP3b, from the agent: only the asking is inside the
    `try`; a `TclError` out of `geometry` in `move_to` would
    still be raised inside the timer.

Round 51 ended 2026-11-30 with LZ4a and LZP3a done (1478 tests).
The cat lands when its chase's minute is over; the dot can be
sent once to where the pointer is. Nothing calls either.

Not sent yet (in order; each is written out to be done cold right
before it goes out):
- **LZ4b.** After the land of a win the cat sits (`logic`;
  `cat.py`, `tests/test_cat.py`; needs LZ4a). To be decided
  first: what remembers the win until the land is over (the land
  is cleared in `tick`, before `_think`), and that a hand during
  the land leaves the cat standing. A try first: 11 functions
  hold "not sitting" during or after the land.
- **LZP3b.** The timer that calls `follow()` (`platform`;
  `windows/dot.py`, `tests/test_windows_dot.py`; needs LZP3a). To
  be decided first: its rate, the names for starting and
  stopping it, and a `TclError` out of `move_to` inside it.
- **LZP3c.** Showing starts the timer and hiding stops it; may
  fall into LZP5.
- **S1n.** The lines for W3k (the main agent, docs only), now
  also with LZP3a's.
- Then LZ5 to LZ7, LZP4, LZP5, LZA1 to LZA4, as in the plan.

### Round 52 (2026-11-30, chat `fun-shi-v2-main`): LZ4b, LZP3b

Asked by the owner: "LZ4B for logic and LZP3B for platform". One
item each, the same two agents. Both were looked at for their
size first. LZ4b is one thing and goes out whole. LZP3b is cut in
two: starting the timer (LZP3b, goes out) and stopping it (LZP3d,
not sent; it stands before LZP3c).

Decided for LZ4b before it went out:
- The win is remembered in a flag of its own, `self._won`: put up
  on the win's tick together with `_landing`, and put down in
  `tick` where the land is cleared, which is where the cat is sat
  down (`_sitting = True`). The land is cleared before `_think`
  is reached, so `_think` cannot do it.
- Not `_sitting = True` on the win's tick: `cat.sitting` would
  say "sitting" of a cat that shows `land`, and a hand that took
  the cat in the land would have to undo it.
- `pick_up` puts the flag down: a cat taken in the land of its
  win is put down standing, as any cat is. Nothing else can end
  a land (a changed screen never lifts a cat off the ground), so
  the flag is never left up for the land of a fall.
- The cat then sits as any sitting cat does: until a click
  stands it up, or the brain's idle time is up and it draws a
  walk or sleep. A tired cat sits and then sleeps.
- Nothing is drawn for it: the generator is asked what it was
  asked before.
- Tried on a copy by the main agent right before it went out
  (the flag, then put back): 13 cases in 9 functions of
  `tests/test_cat.py` fail and nothing else in the suite (1465
  pass). They hold "idle" or "not sitting" after the land:
  `test_a_chasing_cat_stands_where_it_is_for_its_minute_and_then_lands_and_stands_idle_by_one_draw`
  (4 cases),
  `test_a_tired_cat_chases_too_and_is_not_asleep_on_the_tick_its_minute_ends`,
  `test_a_click_sits_the_cat_down_again_once_its_chase_has_ended_and_it_has_landed`,
  `test_the_minute_ending_right_after_a_tick_in_which_the_cat_ran_lands_it_and_leaves_it_standing_idle`,
  `test_the_land_of_a_win_is_over_after_a_fifth_of_a_second_and_the_cat_then_stands_idle`,
  `test_a_click_the_menus_sleep_and_chase_do_nothing_to_a_cat_that_lands_from_a_win`
  (3 cases),
  `test_the_idle_a_cat_won_begins_when_its_land_is_over`,
  `test_a_tired_cat_lands_too_and_sleeps_when_the_idle_it_won_is_up`.

Decided for LZP3b before it went out:
- `Dot.start()`: the dot follows the pointer from now on. One
  step at once, and each step sets the next:
  `self._window.after(FOLLOW_MS, <the step>)`, on the dot's own
  window, never the root.
- `FOLLOW_MS = 33`: about 30 times a second, three times as often
  as the cat is ticked, so the dot does not drag behind the hand.
  A guess until it is seen on a PC.
- In a step the dot is moved first (`follow()`) and the next step
  is set after it. The other way round, as the cat's own tick has
  it, a fault in `follow()` would be told 30 times a second; this
  way it is told once, the dot stands still and the cat lives on.
- A `tkinter.TclError` anywhere in a step (out of `move_to`'s
  `geometry` or out of `after`: a window that is gone) is caught:
  no next step is set and nothing is raised. Any other error is
  let through, and no next step is set then either.
- One timer only: what `after` gives back is kept
  (`self._waiting`, None when no step is waiting), and `start()`
  while one is waiting asks nothing of Tk. After a timer that
  ended by itself, `start()` begins anew.
- Not shown by it; `__init__`, `show()`, `hide()`, `move_to()`
  and `follow()` are not changed and set no timer.
- Stopping is LZP3d and is not built here.

- [x] **LZ4b. Laser dot: after the land of a win the cat sits** (done 2026-11-30, by agent `logic`; round 52; phase A; second part of LZ4; needs LZ4a)
  - Why: the cat lands when it has won and then stands as if
    nothing was. The plan's pick 7: it lands and then sits.
  - Files: `deskcat/cat.py`, `tests/test_cat.py`.
  - Steps: `self._won = False` in `__init__`; up on the win's
    tick in `_think`; in `tick`, where the land is cleared, a win
    that is remembered sits the cat down and is forgotten;
    `pick_up` forgets it. The class's first lines say it.
  - Tests: during the land the cat is not sitting; on the tick
    the land is over it sits and shows `sit`; it goes on sitting
    through the idle it won; a click stands it up; a tired cat
    sits and then sleeps; taken in the land and put down it
    stands, and does not sit later; the land of a fall sits no
    cat, also the one after a win; a second chase from the sit
    is up at once; the generator is asked nothing more. The nine
    functions named above are changed only as far as the sit
    needs. A mutation check for each rule.
  - Done when: the full suite passes; only the two files changed;
    no test outside the nine named ones changed.
  - Done: `self._won = False` in `__init__`; `self._won = True`
    next to `self._landing = True` at the win in `_think`; in
    `tick`, where the land is cleared, `if self._won:
    self._sitting = True; self._won = False`; `self._won = False`
    in `pick_up`. The class's first lines say it. 8 new test
    cases in 6 functions and a helper `sat_down()`. The nine
    named tests changed only for the sit ("idle" became "sit"
    after the land and sitting became True; in the click test the
    first click now stands the cat up and the second sits it
    down); four were renamed because their names were no longer
    true (`..._lands_and_sits_by_one_draw`,
    `..._click_stands_the_cat_up_and_sits_it_down_again...`,
    `..._lands_it_and_sits_it_down`, `..._the_cat_then_sits`).
    Ten mutation checks by the agent; nine seen to fail and put
    back (never sits; the flag never put up; sits on the win's
    tick; the flag not put down in `pick_up`; sits after any
    land; one more draw; a new chase leaves the cat sitting;
    `pick_up` leaves it sitting; the flag neither forgotten nor
    put down). Checked by the main agent: the change read, the
    suite run, one mutation run again (the flag not put down in
    `pick_up`: 1 failed, put back; my first run of it did not
    apply and was done again).
  - Known, a mutation that cannot be seen: "the flag not
    forgotten after the sit" alone passes every test, and no test
    can catch it. A land of a fall needs a hand first, and
    `pick_up` puts the flag down already. The line is kept so
    that the flag says what is true at every moment.
  - For LZ5, from the agent: after a win `chasing` is False while
    the cat is busy for 0.2 s, and `chase()` is ignored in it; a
    cat with the tests' `Rigged` generator at x=500 "walks" to
    where it stands, so a test that is to see a walk uses x=100.

- [x] **LZP3b. Windows: the dot follows the pointer on a timer of its own** (done 2026-11-30, by agent `platform`; round 52; phase B; second part of LZP3; needs LZP3a)
  - Why: the dot goes to the pointer once, when asked; nothing
    asks again.
  - Files: `deskcat/windows/dot.py`,
    `tests/test_windows_dot.py`.
  - Steps: `FOLLOW_MS`, `start()` and the step as decided above.
    The file's first lines say what is there now. The fake
    Toplevel of the tests learns `after` (writes the call down,
    gives back a name for it, can raise).
  - Tests: `start()` moves the dot at once and then sets one
    `after` of `FOLLOW_MS` on the dot's own window; the thing
    handed to `after`, called, moves the dot and sets the next;
    several steps in a row; a second `start()` while one is
    waiting asks nothing; a `TclError` out of the pointer's
    asking still sets the next step (that is `follow()`'s own
    rule: the dot stays), one out of `geometry` or `after` sets
    none and is not raised, and `start()` after it begins anew;
    another error is raised and sets no next step; not shown;
    the root never asked; `__init__`, `show()`, `hide()`,
    `move_to()` and `follow()` still set no timer. `after` joins
    the list of Tk's names. A mutation check for each rule.
  - Done when: the full suite passes; only the two files changed;
    no other test that exists changed.
  - Done: `FOLLOW_MS = 33`; `self._waiting = None` in `__init__`;
    `start()`: `if self._waiting is None: self._step()`;
    `_step()`: `self._waiting = None`, then inside a `try` that
    catches `tkinter.TclError` and passes: `self.follow()` and
    `self._waiting = self._window.after(FOLLOW_MS, self._step)`.
    The file's first lines say what is there. 25 new test cases
    in 14 functions; the fake Toplevel learned `after` and a
    `geometry` that can raise. The one test that existed and
    changed is the list of Tk's names, by `after`. 22 mutation
    checks by the agent (the next step before the move; `after`
    on the root; a second timer; the error let through, out of
    `geometry` and out of `after`; every error swallowed; a next
    step after another error; `_waiting` not cleared; the rate;
    shown by it; the timer's name not kept; no step at once; the
    timer calls `follow` and not the step; a timer set by
    `__init__` or `show()`), each seen to fail and put back.
    Checked by the main agent: the change read, the suite run,
    one mutation run again (the next step set before the move: 19
    failed, put back).
  - For the owner's look (W3k): whether 33 ms looks smooth;
    whether the timer runs while the dot is hidden; what `after`
    does on a window that is gone.
  - For LZP3d, from the agent: `_waiting` holds Tk's name for the
    step that waits, ready for `after_cancel`; `_step` clears it
    first; `start()` moves the dot at once, also a hidden one.

Round 52 ended 2026-11-30 with LZ4b and LZP3b done (1511 tests).
LZ4 is whole: when its minute is over the cat lands once and then
sits. The dot follows the pointer once started, and nothing can
stop it yet. Nothing calls either.

Not sent yet (in order; each is written out to be done cold right
before it goes out):
- **LZ5.** `Loop` takes a pointer; `can_chase`, `chasing`,
  `chase(on)` (`logic`; `loop.py`, `tests/test_loop.py`; needs
  LZ2). To be looked at for its size first: it names four things.
- **LZP3d.** `Dot.stop()`: the step that waits is taken back
  (`after_cancel`) (`platform`; `windows/dot.py`,
  `tests/test_windows_dot.py`; needs LZP3b). To be decided
  first: a `TclError` out of `after_cancel`, and stopping from
  inside a step.
- **LZP3c.** Showing starts the timer and hiding stops it; may
  fall into LZP5.
- **S1n.** The lines for W3k (the main agent, docs only), now
  also with LZP3a's and LZP3b's.
- Then LZ6, LZ7, LZP4, LZP5, LZA1 to LZA4, as in the plan.

### Round 53 (2026-11-30, chat `fun-shi-v2-main`): LZ5a, LZP3d

Asked by the owner: "LZ5 to logic and LCP3D to platform" (read
as LZP3d, the item named last for `platform`). One item each, the
same two agents. Both were looked at for their size first. LZ5
names four things and is cut in two; LZP3d is one thing and goes
out whole.

LZ5 is cut in two:
- LZ5a (goes out): the loop takes a pointer and can be asked.
  `Loop(window, path, rng, pointer=None)`, `can_chase`,
  `chasing`. Reading only: no cat does anything it did not do.
- LZ5b (not sent): `Loop.chase(on)`, which starts and stops the
  chase.

Decided for LZ5a before it went out:
- `pointer` is the fourth thing a loop is made with, None when
  left out, so every loop that is made today is made as before.
  It is something to call with nothing that says where the dot
  is as an x for the cat (the place of the cat's left corner
  when it stands at the dot), or None when it cannot say. The
  window layer hands it in ready, as it does the bounds (the
  plan's picks 3 and 4).
- One that is neither None nor something to call is refused when
  the loop is made, with ValueError: a wrong thing is found where
  it is handed in, not on the first tick of a chase.
- `can_chase`: whether a pointer was handed in. True before
  `start()` and after `quit()` too: the menu is made round a loop
  that has not started and asks on every read, and "Laser dot"
  stands in it only for a loop that can chase (pick 13).
- `chasing`: whether the cat is in a chase now. False before
  `start()` and after `quit()`, like every other thing a loop
  that is not running is asked; else the cat's own `chasing`,
  asked each time and not kept.
- The pointer is never called here: not when the loop is made,
  started, ticked, refreshed or ended. Calling it is LZ6.

Decided for LZP3d before it went out:
- `Dot.stop()`: the step that waits is taken back,
  `self._window.after_cancel(<what after gave>)`, on the dot's
  own window. With no step waiting nothing is asked of Tk.
- `_waiting` is put to None first and Tk is asked after it: so
  whatever comes of the asking, nothing waits, and `start()`
  begins anew.
- A `tkinter.TclError` out of `after_cancel` (a window that is
  gone) is caught and nothing is raised. Any other error is let
  through.
- The dot is not hidden and not moved by it. `start()` after it
  begins anew, with one step at once.
- Not handled, because it cannot happen: a `stop()` from inside
  a step. Nothing in a step calls out of the dot.
- `__init__`, `show()`, `hide()`, `move_to()`, `follow()`,
  `start()` and the step are not changed.

- [x] **LZ5a. Laser dot: the loop takes a pointer and says whether it can chase and is chasing** (done 2026-11-30, by agent `logic`; round 53; phase A; first part of LZ5; needs LZ2)
  - Why: the cat can chase, and nothing between the menu and the
    cat knows of it. The loop is where the window layer's pointer
    meets the cat.
  - Files: `deskcat/loop.py`, `tests/test_loop.py`.
  - Steps: the fourth argument, kept and refused as decided; the
    two things to ask. The class's first lines say what a
    pointer is.
  - Tests: a loop made with three things is as before and cannot
    chase; made with a pointer it can, before `start()`, while
    running and after `quit()`; a wrong pointer (a number, a
    text) is refused when the loop is made; `chasing` is False
    before `start()`, False for a running cat that does not
    chase, True once the cat is told to chase, False again when
    it is stopped and when its minute is over, False after
    `quit()` also for a cat that chases; the pointer is never
    called through start, ticks, refresh, a screen change, a
    rename and quit; a loop with a pointer draws and saves what
    one without does. No test that exists changes. A mutation
    check for each rule.
  - Done when: the full suite passes; only the two files changed;
    no test that exists changed.
  - Done: `Loop.__init__(self, window, path, rng, pointer=None)`;
    `if pointer is not None and not callable(pointer): raise
    ValueError(...)`; `self._pointer = pointer`; `can_chase`:
    `self._pointer is not None`; `chasing`: `self._running and
    self._cat.chasing`. The class's first lines say what a
    pointer is. 17 new test cases in 8 functions, with a counting
    `Pointer` and a helper `pointed()`; no test that existed
    changed. 19 mutation checks by the agent (`can_chase` always
    True, only while running, only once started; the pointer not
    kept; `chasing` not looking at `_running`, kept per tick,
    only with a pointer, true after quit; the pointer called in
    `__init__`, `start`, `tick`, `refresh`, `quit`, or handed to
    the cat while chasing; a wrong pointer let in, only numbers
    refused, None refused; a loop with a pointer starting its
    cat chasing), each seen to fail and put back. Checked by the
    main agent: the change read, the suite run, one mutation run
    again (`chasing` asking the cat and not `_running`: 1 failed,
    put back).
  - For LZ5b, from the agent: a loop without a pointer still says
    `chasing` True when its cat is told to chase directly;
    `chase(on)` must refuse there.
  - For LZ6, from the agent:
    `test_the_pointer_is_not_called_yet_while_the_cat_chases_and_the_cat_stands`
    is the one test that must change; the other seven stay true.

- [x] **LZP3d. Windows: the dot's timer can be stopped** (done 2026-11-30, by agent `platform`; round 53; phase B; cut off LZP3b; needs LZP3b)
  - Why: a started dot follows the pointer for ever.
  - Files: `deskcat/windows/dot.py`,
    `tests/test_windows_dot.py`.
  - Steps: `stop()` as decided above. The file's first lines say
    what is there now. The fake Toplevel of the tests learns
    `after_cancel` (writes the call down, can raise).
  - Tests: `stop()` after `start()` is one `after_cancel` with
    the very name `after` gave, on the dot's own window, and
    nothing else asked of anything; with nothing waiting (never
    started, stopped twice, a timer that ended by itself)
    nothing is asked; `start()` after `stop()` begins anew: one
    step at once and one `after`; a `TclError` out of
    `after_cancel` is not raised and `start()` still begins
    anew; another error is raised and `start()` still begins
    anew; not hidden, not moved, the root never asked; after
    several steps the name taken back is the last one's.
    `after_cancel` joins the list of Tk's names. A mutation check
    for each rule.
  - Done when: the full suite passes; only the two files changed;
    no other test that exists changed.
  - Done: `Dot.stop()`: `waiting, self._waiting = self._waiting,
    None`; `if waiting is None: return`; then
    `self._window.after_cancel(waiting)` inside a `try` that
    catches `tkinter.TclError` and passes. The file's first lines
    say what is there; one sentence of `start()`'s own words was
    made true ("Nothing stops the timer yet." is now "stop() ends
    the timer."), its code untouched. 15 new test cases in 8
    functions; the fake Toplevel learned `after_cancel`. The one
    test that existed and changed is the list of Tk's names, by
    `after_cancel`. 17 mutation checks by the agent, each seen to
    fail and put back; one ("something given back with nothing
    waiting") passed at first, and the agent added what catches
    it. Checked by the main agent: the change read, the suite
    run, one mutation run again (`_waiting` not put down: 6
    failed, put back).
  - For the owner's look (W3k): that no step arrives after
    `stop()`; what `after_cancel` does on a window that is gone.
  - For LZP5, from the agent: no test says yet that `hide()`
    leaves the timer alone; `start()` and `stop()` can each be
    called twice; `start()` moves the dot before anything shows
    it, so start first and show second, or the dot flashes at
    its old place.

Round 53 ended 2026-11-30 with LZ5a and LZP3d done (1543 tests).
The loop takes a pointer and says whether it can chase and is
chasing; it never calls the pointer yet. The dot's timer can be
started and stopped. Nothing calls either.

Decided here: LZP3c is not an item of its own. `show()` and
`hide()` stay what they are, and the app does both pairs in
LZP5: start then show, hide then stop.

Not sent yet (in order; each is written out to be done cold right
before it goes out):
- **LZ5b.** `Loop.chase(on)`: on tells the cat to chase, off
  stops it; ignored for a loop that is not running or has no
  pointer (`logic`; `loop.py`, `tests/test_loop.py`; needs
  LZ5a). To be decided first: whether the window is drawn anew
  at once.
- **LZP4.** `windows/app.py` hands the pointer to `Loop`
  (`platform`; needs S1m, LZP1, LZ5a). To be looked at for its
  size first: the pointer as an x for the cat (the cat's left
  corner, so half the cat's width comes off) is a thing of its
  own, in `windows/window.py`, before `app.py` hands it over; a
  try first for the tests of `test_windows_app.py` it moves.
- **S1n.** The lines for W3k (the main agent, docs only), now
  also with LZP3a's, LZP3b's and LZP3d's.
- Then LZ6, LZ7, LZP5, LZA1 to LZA4, as in the plan.

### Round 54 (2026-11-30, chat `fun-shi-v2-main`): LZ5b, LZP4a

Asked by the owner: "LZ5B to logic and LZP4 to platform". One
item each, the same two agents. Both were looked at for their
size first. LZ5b is one thing and goes out whole. LZP4 is cut in
two:
- LZP4a (goes out): the pointer as an x for the cat,
  `pointer_x(window)` in `windows/window.py`.
- LZP4b (not sent): `windows/app.py` hands it to `Loop`; a try
  first for the tests of `test_windows_app.py` it moves.

Decided for LZ5b before it went out:
- `Loop.chase(on)`: anything true tells the cat to chase
  (`cat.chase()`), anything false stops it (`cat.stop_chase()`).
  What the cat's own rules ignore stays ignored: a busy cat is
  not sent, a chase that runs is not begun again, a cat that
  does not chase is not stopped.
- For a loop that is not running, or that has no pointer, it
  does nothing at all, on and off alike: a cat that cannot be
  told where the dot is, is not sent after it. (Told directly,
  `loop.cat.chase()`, such a cat still chases and stands; the
  loop is the door, not a lock.)
- The loop draws the cat anew at once (`refresh()`), also when
  the cat ignored it: a cat that slept is up on screen from the
  call on, and one that was stopped stands, without a wait for
  the next tick. As after the menu's Sleep, an OSError of a
  window with no screen comes out of here.
- It gives nothing back and never calls the pointer.
- The rate is not its business: a woken cat changes
  `loop.rate`, and who called asks again, as after a click.

Decided for LZP4a before it went out:
- `pointer_x(window)` in `windows/window.py`, a function and not
  a method, for the reason `tk_root`, `hide` and `pointer` are
  functions (the two windows keep the same methods).
- It asks `pointer(window)` once. None stays None. Else the
  pointer's x less half the side of the cat's window
  (`window._side / 2`): the cat's x is its left corner, so a cat
  standing there has its middle under the dot. y is dropped: the
  cat runs along the ground.
- No rounding, no bringing inside the ground: the cat does both.
- It raises for nothing `pointer()` does not raise for: this is
  what the loop will call inside the tick.

- [x] **LZ5b. Laser dot: the loop starts and stops a chase** (done 2026-11-30, by agent `logic`; round 54; phase A; second part of LZ5; needs LZ5a)
  - Why: the loop says whether the cat chases, and nothing can
    tell it to. The menu is to have one thing to call.
  - Files: `deskcat/loop.py`, `tests/test_loop.py`.
  - Steps: `chase(on)` as decided above. The class's first lines
    say it.
  - Tests: on sends a running cat with a pointer chasing and it
    is shown at once (a cat that slept shows no sleep before any
    tick); off stops it and it is shown at once; on twice does
    not begin the minute again; off for a cat that does not
    chase changes nothing; before `start()`, after `quit()` and
    without a pointer nothing is done and nothing is drawn; a
    held cat is not sent; nothing is given back; the pointer is
    never called; `loop.rate` is the awake one after a sleeping
    cat was sent; an OSError out of the window comes out. No test
    that exists changes. A mutation check for each rule.
  - Done when: the full suite passes; only the two files changed;
    no test that exists changed.
  - Done: `Loop.chase(on)`: `if not self._running or
    self._pointer is None: return`; `self._cat.chase()` when `on`
    is true, else `self._cat.stop_chase()`; then
    `self.refresh()`. One sentence more in the class's first
    lines. 35 new test cases in 9 functions, with a helper
    `doing()` and a `GoneWindow` whose `move_to` can raise; no
    test that existed changed. 21 mutation checks by the agent
    (no refresh, only when on, only when the cat obeyed, before
    the cat is told; works without a pointer, after quit, before
    start; on and off swapped; off calls `nap`, a click, a
    pick-up, or does nothing; the pointer called; something given
    back; only `True` or only `False` itself counted; on begins
    the minute again; a held cat sent; the OSError swallowed),
    each seen to fail and put back. Checked by the main agent:
    the change read, the suite run, one mutation run again (works
    without a pointer: 2 failed, put back).
  - Known: one test holds something the decision did not say:
    when the window raises, the cat was told already. It is what
    the code does, and it stays.
  - For LZ6, from the agent: still only
    `test_the_pointer_is_not_called_yet_while_the_cat_chases_and_the_cat_stands`
    must change; the chase tests of this item use a pointer at
    900 and a cat at 300, so any of them that ticks while chasing
    and then looks at `pointer.asked == 0` or at x will change
    too. A try right before LZ6 goes out names them.
  - For LZ7, from the agent: the menu can call
    `loop.chase(not loop.chasing)` with no refresh of its own.

- [x] **LZP4a. Windows: where the dot is, as an x for the cat** (done 2026-11-30, by agent `platform`; round 54; phase B; first part of LZP4; needs LZP1)
  - Why: `pointer(window)` says where the pointer is; the loop
    wants the place of the cat's left corner when it stands at
    the dot.
  - Files: `deskcat/windows/window.py`,
    `tests/test_windows_window.py`.
  - Steps: `pointer_x(window)` as decided above, next to
    `pointer`. `pointer` and everything else are not changed.
  - Tests: for several places the pointer's x less half the
    side; it follows the window's own side (another size or
    scale); y makes no difference; None for each thing
    `pointer()` gives None for (no work area, a `TclError`,
    (-1, -1)); Tk is asked once and nothing is done to the
    window; a pointer left of the screen gives a number below
    zero, not brought inside. No test that exists changes. A
    mutation check for each rule.
  - Done when: the full suite passes; only the two files changed;
    no test that exists changed.
  - Done: `pointer_x(window)`: `place = pointer(window)`; None
    stays None; else `place[0] - window._side / 2`. One sentence
    of `pointer()`'s own words was made true ("Nothing calls it
    yet" is now "Only pointer_x() calls it yet"), its code
    untouched. 27 new test cases in 8 functions; no test that
    existed changed. 19 mutation checks by the agent (the side
    not taken off; the whole side; half added; halved in whole
    pixels; the sprite's size or the usual side instead of the
    window's; rounded; y given back too; held at zero; `pointer`
    asked twice; None made 0; a nought taken for nowhere; Tk
    asked directly; every error swallowed; the window shown),
    each seen to fail and put back. Checked by the main agent:
    the change read, the suite run, one mutation run again (the
    whole side taken off: 20 failed, put back).
  - For the owner's look (W3k): whether the cat's middle really
    stands under the dot.
  - For LZP4b, from the agent, by reading only:
    `FakeLoop.__init__(self, window, path, rng)` in the `loops`
    fixture of `tests/test_windows_app.py` takes three things, so
    every test that uses `loops` fails until it takes a fourth;
    the `real` fixture hands on `*args` only, so the pointer goes
    in fourth by its place, not as `pointer=`;
    `test_the_loop_gets_the_window_the_save_path_and_its_own_random_numbers`
    is where the pointer is to be held; `pointer_x` joins the
    import from `deskcat.windows.window`.

Round 54 ended 2026-11-30 with LZ5b and LZP4a done (1605 tests).
LZ5 is whole: the loop takes a pointer, says whether it can chase
and is chasing, and starts and stops a chase. Windows says where
the dot is as an x for the cat. The loop never calls its pointer
yet, and the app hands none over.

Not sent yet (in order; each is written out to be done cold right
before it goes out):
- **LZ6.** `Loop.tick` asks the pointer while the cat chases and
  hands the answer to `Cat.tick`; a bad answer counts as none
  (`logic`; `loop.py`, `tests/test_loop.py`; needs LZ3, LZ5). To
  be looked at for its size first (the asking, and what a bad
  answer is, may be two); a try first for the tests it moves.
- **LZP4b.** `windows/app.py` makes the loop with
  `functools.partial(pointer_x, window)` as its pointer
  (`platform`; `windows/app.py`, `tests/test_windows_app.py`;
  needs LZP4a, LZ5a). A try first for the tests it moves.
- **S1n.** The lines for W3k (the main agent, docs only), now
  also with LZP3a's, LZP3b's, LZP3d's and LZP4a's.
- Then LZ7, LZP5, LZA1 to LZA4, as in the plan.

### Round 55 (2026-11-30, chat `fun-shi-v2-main`): LZ6a, LZP4b

Asked by the owner: "LZ6 to logic and LZP4B to platform". One
item each, the same two agents. Both were looked at for their
size first and tried on a copy. LZ6 is cut in two; LZP4b is one
thing and goes out whole.

LZ6 is cut in two:
- LZ6a (goes out): `Loop.tick` asks the pointer while the cat
  chases and hands the answer to the cat as it is.
- LZ6b (not sent): a bad answer (anything that is not a real
  number or None) counts as none.

Decided for LZ6a before it went out:
- In `Loop.tick`, right before the cat's own tick and so after
  the long gap is dealt with: when the loop has a pointer and
  the cat is chasing as the tick begins, the pointer is called
  once, with nothing, and what it says goes to
  `Cat.tick(seconds, now, pointer_x)` as it is. In every other
  tick the pointer is not called and the cat is ticked as it is
  today.
- Asked once in a tick, never anywhere else: not in `start`,
  `refresh`, `chase`, `screen_changed`, `rename`, `quit`.
- On the tick the chase's minute ends the pointer is still
  asked: whether it ends is the brain's to find out.
- A loop without a pointer whose cat was told to chase directly
  asks nothing; that cat stands.
- An error out of the pointer is let through: the window layer
  hands in one that raises for nothing, so an error is a fault
  and is to be seen. A bad answer is LZ6b; until then the cat's
  own ValueError for it comes out of `tick`.
- Tried on a copy by the main agent right before it went out
  (the one line, then put back): 6 cases in 3 functions of
  `tests/test_loop.py` fail and nothing else in the suite:
  `test_the_pointer_is_not_called_yet_while_the_cat_chases_and_the_cat_stands`,
  `test_chase_on_for_a_cat_that_chases_does_not_begin_its_minute_again_and_shows_it_all_the_same`,
  `test_chase_off_stops_the_cat_and_shows_it_at_once` (4 cases).

Decided for LZP4b before it went out:
- `windows/app.py` makes the loop with a fourth thing, by its
  place: `Loop(window, path, random.Random(),
  functools.partial(pointer_x, window))`. A `partial` and not a
  `lambda`, as `ask_name` is handed to the menu: a test can look
  into it.
- Nothing else in the app changes. The menu has no "Laser dot"
  yet (LZ7) and the app makes no dot (LZP5), so the pointer is
  never asked on a PC yet.
- Tried on a copy by the main agent right before it went out
  (the line and the import, then put back): 13 functions of
  `tests/test_windows_app.py` fail and nothing else. Twelve fail
  only because `FakeLoop.__init__(self, window, path, rng)` in
  the `loops` fixture takes three things; once it takes a fourth
  they pass unchanged. The thirteenth is
  `test_the_loop_gets_the_window_the_save_path_and_its_own_random_numbers`,
  which is where the pointer is held.

- [x] **LZ6a. Laser dot: the loop asks where the dot is while the cat chases** (done 2026-11-30, by agent `logic`; round 55; phase A; first part of LZ6; needs LZ3, LZ5)
  - Why: the cat runs to the pointer it is handed and the loop
    has a pointer; the loop hands nothing on, so a chasing cat
    stands.
  - Files: `deskcat/loop.py`, `tests/test_loop.py`.
  - Steps: the asking in `tick` as decided above. The class's
    first lines no longer say "not called yet".
  - Tests: a chasing cat runs toward what the pointer says, tick
    by tick, and stands at it; the pointer is called once in each
    tick of a chase, with nothing, and never in a tick without a
    chase, nor in `start`, `refresh`, `chase`, a screen change, a
    rename or `quit`; None from the pointer leaves the cat
    standing; a pointer that moves is followed; the pointer is
    asked on the tick the minute ends and not after it; after a
    long gap it is asked once; a loop without a pointer whose
    cat chases asks nothing; an error out of the pointer comes
    out of `tick`. The three functions named above are changed
    only as far as the asking needs. A mutation check for each
    rule.
  - Done when: the full suite passes; only the two files changed;
    no test outside the three named ones changed.
  - Done: in `Loop.tick`, right before the cat's tick:
    `pointer_x = self._pointer() if self._pointer is not None and
    self._cat.chasing else None`, then `self._cat.tick(seconds,
    now, pointer_x)`. The class's and `tick`'s first lines say
    it. 7 new test cases in 7 functions, with a helper
    `chasing()`, a `Faulty` pointer that can raise and a constant
    `RESTED_TAMA`. Of the three named tests the first was
    replaced
    (`test_the_pointer_is_called_once_in_each_tick_while_the_cat_chases_and_the_cat_runs_to_where_it_says`);
    in the other two only the count of askings changed (0 to 50,
    0 to 120). 20 mutation checks by the agent (never asked; on
    every tick; twice; after the cat's tick or one tick late;
    asked and not handed on; no look at whether there is a
    pointer; only for a chase begun through the loop; the answer
    rounded or made a number; the pointer called with something;
    asked in `refresh`, `chase`, `start`, a screen change, a
    rename, `quit`; the error swallowed; a long gap asked twice
    or not at all), each seen to fail and put back. Checked by
    the main agent: the change read, the suite run, one mutation
    run again (asked without a look at `chasing`: 5 failed, put
    back).
  - Known, not held by a test: a tick of a chase in which no time
    passed still asks the pointer; a pointer that raises leaves
    the loop's time moved on and the cat not ticked.
  - For LZ6b, from the agent: no test holds the cat's ValueError
    coming out of `tick`, so none has to change for it.

- [x] **LZP4b. Windows: the app hands the pointer to the loop** (done 2026-11-30, by agent `platform`; round 55; phase B; second part of LZP4; needs LZP4a, LZ5a)
  - Why: the loop takes a pointer and Windows can say where the
    dot is for the cat; the app does not join them.
  - Files: `deskcat/windows/app.py`,
    `tests/test_windows_app.py`.
  - Steps: the import and the one line as decided above. The
    words above it and the file's first lines say it where they
    speak of what the loop is made with.
  - Tests: the fake loop of the `loops` fixture takes a fourth
    thing and keeps it; the loop is made with a `partial` of
    `pointer_x` over the very window the app made, fourth, by
    its place; called, it asks that window's pointer; the real
    loop made by the app can chase. Of the tests that exist only
    the fixture's one line and
    `test_the_loop_gets_the_window_the_save_path_and_its_own_random_numbers`
    change. A mutation check for each rule.
  - Done when: the full suite passes; only the two files changed.
  - Done: `pointer_x` joins the import from
    `deskcat.windows.window`; `loop = Loop(window, path,
    random.Random(), functools.partial(pointer_x, window))`,
    with four lines of words above it and three in the file's
    first lines (neither spoke of what the loop is made with
    before). 2 new test functions (the pointer handed in asks the
    app's own window once and gives x less half the side; the
    real loop says `can_chase` True and asks no pointer while no
    cat chases). Of the tests that existed only the two places
    named changed: `FakeLoop.__init__` takes `pointer` fourth, by
    its place only, and keeps it; the loop's test holds the
    partial and is now
    `..._its_own_random_numbers_and_the_windows_pointer`. 12
    mutation checks by the agent; 11 seen to fail and put back
    (no pointer handed in; `pointer` and not `pointer_x`; over
    another window or the root; by keyword; called at once; a
    lambda; and others). Checked by the main agent: the change
    read, the suite run, one mutation run again (a partial over
    the root: 2 failed, put back).
  - Known, a mutation that cannot be seen: a partial of a partial
    is the same thing to Python, which makes one of the two.
  - For LZP5, from the agent, by reading only: make `Dot(root)`
    in `_stay` after the `try` that starts the loop (a start that
    fails destroys the root); in `tick()`, after `driver.tick()`,
    compare `loop.chasing` with a kept flag and start and show,
    or hide and stop, on a change; the "away" branch of `watch()`
    must hide and stop the dot too, because a hidden cat is not
    ticked; `loaded_app()` in the tests will need
    `add_dot_fakes`.

Round 55 ended 2026-11-30 with LZ6a and LZP4b done (1614 tests).
A cat that chases through the loop now runs to where the pointer
says; on Windows the loop is handed the window's pointer. Nothing
starts a chase yet: the menu has no entry and the app makes no
dot.

Not sent yet (in order; each is written out to be done cold right
before it goes out):
- **LZ6b.** A bad answer of the pointer (anything that is not a
  real number or None) counts as none (`logic`; `loop.py`,
  `tests/test_loop.py`; needs LZ6a).
- **LZP5.** `windows/app.py` makes a dot and shows it while the
  cat chases (`platform`; needs LZP3, LZP4). To be cut first, at
  least in three: the dot is made; it is started and shown, and
  hidden and stopped, as `loop.chasing` changes; a cat that is
  sent away takes the dot with it.
- **LZ7.** The menu entry "Laser dot" (`logic`; `menu.py`,
  `tests/test_menu.py`; needs LZ5). After LZ6b.
- **S1n.** The lines for W3k (the main agent, docs only).
- Then LZA1 to LZA4, as in the plan.

### Round 56 (2026-11-30, chat `fun-shi-v2-main`): LZ6b, LZP5a

Asked by the owner: "LZ6B to logic and LZP5 to platform". One
item each, the same two agents. Both were looked at for their
size first. LZ6b is one thing and goes out whole. LZP5 is cut in
three:
- LZP5a (goes out): the app makes a dot. It is never shown.
- LZP5b (not sent): while the cat chases the dot is started and
  then shown; when the chase is over it is hidden and then
  stopped. Looked at in the app's `tick()`, after the driver's.
- LZP5c (not sent): a cat that is sent away (full screen, a
  locked screen) takes the dot with it, because a hidden cat is
  not ticked.

Decided for LZ6b before it went out:
- What the pointer says is judged in `Loop.tick` before it goes
  to the cat. None stays None. A real number goes on as it is. A
  real number is what the cat takes: an `int` or a `float`, not
  a `bool`, between minus and plus the largest float (so no nan,
  no infinity, no whole number beyond a float). Anything else (a
  text, a pair, a `bool`, nan, infinity) counts as None: the cat
  stands for that tick and nothing is raised.
- The same rule as the cat's own in `Cat._run_toward`, so that
  nothing the loop lets through can be refused there. The cat's
  rule stays: it is the cat's last word for whoever ticks it
  without a loop.
- An error out of the pointer is still let through: a wrong
  answer is the screen's doing, an error is a fault in the code.
- Nothing is kept or told about a bad answer; the next tick asks
  again.

Decided for LZP5a before it went out:
- `dot = Dot(root)` in `_stay`, right after the root is taken
  from the window and before the loop is made. An error out of
  making it comes out the way one out of making the cat's window
  does: nothing was started, nothing is to be saved. A start
  that fails destroys the root, and the dot's window, which
  hangs on it, goes with it.
- The dot is made once and is not shown, started, moved or
  stopped anywhere in the app yet. At the end nothing is done for
  it: destroying the root takes it along.
- Tried on a copy by the main agent right before it went out
  (the import and the line, then put back): 76 cases of
  `tests/test_windows_app.py` fail, all because the fake tkinter
  that `loaded_app()` builds has no Toplevel and no Canvas. With
  `add_dot_fakes` of `tests/test_windows_dot.py` called in
  `loaded_app()`, and the dot's module put away with the app's
  and the menu's, all 1614 pass and no test that exists moves.

- [x] **LZ6b. Laser dot: a bad answer of the pointer counts as none** (done 2026-11-30, by agent `logic`; round 56; phase A; second part of LZ6; needs LZ6a)
  - Why: what the pointer says goes to the cat as it is, and the
    cat refuses what is no real number with an error, inside the
    tick, which ends the cat.
  - Files: `deskcat/loop.py`, `tests/test_loop.py`.
  - Steps: the judging in `tick` as decided above. The class's
    and `tick`'s first lines say it.
  - Tests: for each bad answer (a text, a pair, a list, `True`,
    `False`, nan, both infinities, a whole number beyond a float,
    an object) the tick raises nothing, the cat stands and shows
    what a cat with no dot shows, and the next tick asks again
    and runs to a good answer; good answers (a whole number, a
    float, zero, one below zero, the largest float) go on as they
    are; None stays None; an error out of the pointer still
    comes out; a bad answer in a tick without a chase is never
    seen, because it is not asked. No test that exists changes.
    A mutation check for each rule.
  - Done when: the full suite passes; only the two files changed;
    no test that exists changed.
  - Done: `_place(answer)` in `loop.py`: the answer as it is when
    it is an `int` or a `float`, no `bool`, and `-sys.float_info.max
    <= answer <= sys.float_info.max`; None for anything else. In
    `tick`: `self._cat.tick(seconds, now, _place(answer))`. The
    class's and `tick`'s first lines say it. 34 new test cases in
    7 functions, with a `handed` fixture that writes down what
    `Cat.tick` was given; no test that existed changed. 22
    mutation checks by the agent (nothing judged; a `bool`, nan,
    infinity, a big whole number or a text of a number let
    through; a float, a whole number, zero, one below zero or the
    largest float refused; the answer made a float or rounded;
    all errors or only ValueError swallowed; a bad answer
    remembered, the last good one kept, the chase ended, the
    pointer dropped, the cat's tick left out, or raising), each
    seen to fail and put back. Checked by the main agent: the
    change read, the suite run, one mutation run again (a `bool`
    let through: 3 failed, put back).
  - For LZ7, from the agent, by reading only: with `ENTRIES` left
    as it is and the entry added only for a loop that can chase,
    no test of `tests/test_menu.py` should move; `NoLoop` in
    `tests/test_windows_startup.py` has no `can_chase`, so two
    tests there break; `choose` looks keys up in `ENTRIES` when
    there is a login switch, and that line must change; it is two
    items: the entry, then choosing it.

- [x] **LZP5a. Windows: the app makes a dot** (done 2026-11-30, by agent `platform`; round 56; phase B; first part of LZP5; needs LZP2)
  - Why: the dot is whole and the app does not have one.
  - Files: `deskcat/windows/app.py`,
    `tests/test_windows_app.py`.
  - Steps: the import and the one line as decided above, with
    words that say why there. `loaded_app()` in the tests learns
    the dot's fakes and puts the dot's module away afterwards.
  - Tests: one Toplevel is made, on the app's own root, before
    the loop is made; it is taken off the screen first and never
    asked to show, and no timer is set on it, through a whole
    run (start, ticks, a look at the work area, a hidden cat and
    its return, the end); an error out of making it comes out
    with no loop made and nothing saved; the real dot's module
    is the one used. No test that exists changes besides
    `loaded_app()`. A mutation check for each rule.
  - Done when: the full suite passes; only the two files changed.
  - Done: `from deskcat.windows.dot import Dot`; `dot = Dot(root)`
    in `_stay` right after the root is taken and before the loop
    is made, with words above it; the file's first lines say a
    dot is made. 5 new test cases in 4 functions (one dot, on the
    app's root, off the screen, before the loop; nothing asked of
    it through a whole run; an error out of making it comes out
    as one out of the window does: no loop, no save, the lock let
    go; the dot's module is the real one and is gone afterwards).
    Of the test code that existed only `loaded_app()` changed (it
    calls `add_dot_fakes` and puts the dot's module away), with
    the import and a constant `DOT_MODULE`. No test moved with
    the dot before the loop. 16 mutation checks by the agent (no
    dot; two; on another root or a new Tk; after the loop; shown
    at once; started at once; the error swallowed; and others),
    each seen to fail and put back. Checked by the main agent:
    the change read, the suite run, one mutation run again (shown
    at once: 2 failed, put back).
  - For the owner's look (W3k): that the dot's window, while it
    is not seen, takes no click and has no entry in the taskbar.
  - For LZP5b, from the agent, by reading only: the fake loop
    answers any name with something to call, which is true, so
    `FakeLoop` needs `chasing = False` or every test that ticks
    would start and show the dot; the whole-run test of this item
    holds only while no cat chases; the fake `Toplevel.after`
    never fires in these tests; anything asked of the dot at the
    end breaks 17 tests that hold the last names in the log.

Round 56 ended 2026-11-30 with LZ6b and LZP5a done (1653 tests).
LZ6 is whole: the loop asks where the dot is on each tick of a
chase and a bad answer counts as none. The app makes a dot and
never shows it. Nothing starts a chase yet: the menu has no
entry.

Not sent yet (in order; each is written out to be done cold right
before it goes out):
- **LZ7.** The menu entry "Laser dot" (`logic`; `menu.py`,
  `tests/test_menu.py`; needs LZ5). Two items: LZ7a the entry
  (after Sleep, only for a loop that can chase, ticked while it
  chases), LZ7b choosing it (`loop.chase(not loop.chasing)`). To
  be decided first: `NoLoop` in `tests/test_windows_startup.py`
  has no `can_chase` (how the menu asks a loop that does not
  know the word), and the look-up of keys in `choose`.
- **LZP5b.** While the cat chases the dot is started and then
  shown; after it, hidden and then stopped (`platform`;
  `windows/app.py`, `tests/test_windows_app.py`; needs LZP5a).
  A try first; the fake loop gets `chasing = False`.
- **LZP5c.** A cat that is sent away takes the dot with it.
- **S1n.** The lines for W3k (the main agent, docs only).
- Then LZA1 to LZA4, as in the plan.

### Round 57 (2026-11-30, chat `fun-shi-v2-work`): LZP5b, LZ7a

Asked by the owner: "LZ7A to logic and LZP5B to platform". One
item each, two agents started once in this chat (`platform`,
`logic`). Both were looked at for their size first and both go
out whole, as they were cut in round 56.

Not at the same time: LZ7a must change four places of
`tests/test_windows_app.py` (see its try below), and that is the
file LZP5b writes its tests into. No file is shared by two agents
at one time, so LZP5b goes out first and LZ7a after it is checked.

Decided for LZP5b before it went out:
- One flag in `_stay`, down at the start: whether the dot is out
  (started and shown).
- Looked at in the app's `tick()`, right after `driver.tick()`:
  `loop.chasing` is asked once. A cat that chases and no dot out:
  `dot.start()` and then `dot.show()` (the first step puts the
  dot at the pointer, so it is not seen at an old place first),
  and the flag goes up after both. No chase and a dot out:
  `dot.hide()` and then `dot.stop()`, and the flag goes down.
  Otherwise nothing is asked of the dot: not on every tick.
- So the dot comes and goes one tick after the chase begins or
  ends, at most: nothing looks after a choice from the menu or
  after the mouse. A later item if the eye wants it.
- Nothing is caught here: `tick` is wrapped by `own`, so an error
  out of the dot is shown and ends the cat with code 1, like any
  other. `Dot.start()` and `Dot.stop()` bear Tk's own error
  themselves.
- `watch()` is not changed: a cat that is sent away while it
  chases leaves its dot out until LZP5c. At the end nothing is
  asked of the dot either: destroying the root takes it along
  (LZP5a's rule), also when it is out.
- `FakeLoop` in `tests/test_windows_app.py` gets
  `chasing = False`: it answers any other name with something to
  call, which is true.
- Tried on a copy by the main agent right before it went out
  (the flag and the lines after `driver.tick()`, then put back):
  all 1653 pass, so no test that exists has to change.

Decided for LZ7a before it went out:
- The entry: `Entry("laser", "Laser dot", checked=...)`, right
  after Sleep and before Name..., only when `loop.can_chase` is
  true; its tick is `bool(loop.chasing)`. Both are asked on every
  read and nothing is kept. Always enabled: what a busy cat
  ignores is the cat's own rule.
- The menu asks `loop.can_chase` as it is, with no "if the loop
  knows the word": every loop has it, and a guard for the sake of
  a test's stand-in would hide a wrong thing handed in. So
  `NoLoop` in `tests/test_windows_startup.py` learns the word:
  `can_chase = False`.
- With "Start at login" the switch still stands before Quit, and
  "Laser dot" stands where it stands without one.
- `choose`: the key "laser" is found, with a login switch and
  without one, and the switch is still asked only for "login".
  So the entries without the switch (the fixed ones and "Laser
  dot") are one thing that `entries` and `choose` both use.
  Choosing "laser" does nothing yet (LZ7b): no chase, no refresh,
  no save, before a start and after it.
- Tried on a copy by the main agent (the entry and the look-up,
  then put back): 10 cases fail and they are all it moves. 2 in
  `tests/test_windows_startup.py` (`NoLoop` has no `can_chase`).
  8 in `tests/test_windows_app.py`, all with the real loop, which
  can chase, so the app's menu holds seven entries: the constant
  `WITH_SWITCH`, the list `held` and the list of ticks in
  `test_the_opened_menu_holds_start_at_login_before_quit_...`,
  and the name of
  `test_a_right_click_on_the_real_cat_opens_the_menu_there_with_the_six_entries_...`.
  No test of `tests/test_menu.py` moves. The try is run again
  after LZP5b.

- [x] **LZP5b. Windows: the dot is out while the cat chases** (done 2026-11-30, by agent `platform`; round 57; phase B; second part of LZP5; needs LZP5a)
  - Why: the app makes a dot and never shows it, so a cat that
    chases would run after nothing that is seen.
  - Files: `deskcat/windows/app.py`,
    `tests/test_windows_app.py`.
  - Steps: the flag and the lines in `tick()` as decided above,
    with words that say why there. The file's first lines say
    what is true now. `FakeLoop` gets `chasing = False`.
  - Tests: with the real loop, a chase begun between two ticks
    brings, on the next tick and after the driver's tick, the
    dot's start (one step: the pointer asked, the place, the
    next step set) and then its showing, once; the ticks after
    it ask nothing more of the dot; a chase stopped brings the
    hiding and then the stopping, once; a chase that ends by
    itself after its minute does the same; a second chase starts
    and shows it again; with the fake loop the same on its word
    alone; an error out of the dot is shown, stays out of Tk and
    ends the cat with code 1; a whole run with no chase asks
    nothing of the dot (LZP5a's test, unchanged). No test that
    exists changes besides `FakeLoop`. A mutation check for each
    rule.
  - Done when: the full suite passes; only the two files changed.
  - Done: the flag `dot_out` in `_stay`, next to `hidden`; in
    `tick()`, after `driver.tick()`, `loop.chasing` is asked once
    and the dot is started and then shown, or hidden and then
    stopped, on a change only; nothing caught. The file's first
    lines and the words at `dot = Dot(root)` say it. 5 new test
    cases in 4 functions (the real loop: a chase begun, stopped
    and begun again; the minute that ends by itself, in that very
    tick; the fake loop on its word alone, asked once a tick
    after the loop's tick; an error out of showing or hiding ends
    the cat with code 1 and one save), with `DOT_OUT`, `DOT_BACK`
    and `dot_since_made`. Of the tests that existed only
    `FakeLoop` changed (`chasing = False`). 16 mutation checks by
    the agent (the two orders; out or back on every tick; the
    word read before the driver's tick; the loop asked twice; the
    cat asked and not the loop; the flag never up or never down;
    an error caught; each of the four calls dropped), each seen
    to fail and put back. Checked by the main agent: the change
    read, the suite run (1658), one mutation run again (shown
    before started: 3 failed, put back).
  - Known and left: "the flag goes up after both" has no test,
    since an error there ends the cat anyway.
  - For the owner's look (W3k): that the dot comes out at the
    pointer with no flash at an old place, and goes cleanly; that
    it comes within a tick of the chase's start, also for a cat
    that was asleep.
  - For LZP5c, from the agent: a hidden cat gets no ticks, so
    nothing asks `loop.chasing`, the chase's minute stands still
    and the dot stays out on its own timer; if `watch()` takes
    the dot back it must put `dot_out` down; the way back calls
    `tick()` before `window.show()`, which brings the dot out
    again by itself. The first lines of `windows/dot.py` are
    stale ("nothing makes a dot yet").

- [x] **LZ7a. Laser dot: the menu holds "Laser dot"** (done 2026-11-30, by agent `logic`; round 57; phase A; first part of LZ7; needs LZ5)
  - Why: nothing starts a chase: the menu has no entry for it.
  - Files: `deskcat/menu.py`, `tests/test_menu.py`; and the
    places named in the try above, in
    `tests/test_windows_startup.py` and
    `tests/test_windows_app.py`, which move with it.
  - Steps: the entry and the look-up as decided above. The
    words of the file, of the class, of `entries` and of `choose`
    say it.
  - Tests: a loop that can chase has "Laser dot" right after
    Sleep, with no tick while the cat does not chase and a tick
    while it does, read anew each time (a chase begun, stopped,
    and one that ended by itself); a loop that cannot chase has
    the menu as it was; before the start the entry is there and
    not ticked; with a login switch both entries stand at their
    places; choosing "laser" does nothing yet, with and without
    a switch, before and after the start, and never asks the
    switch; Quit still does not ask the switch. Only the named
    tests change. A mutation check for each rule.
  - Done when: the full suite passes; only the four files
    changed, the two outside ones only at the named places.
  - Tried again by the main agent after LZP5b, right before it
    went out: 11 cases fail, one more than before. The new one is
    LZP5b's own
    `test_the_dot_goes_by_the_loops_word_alone_asked_once_a_tick_after_the_drivers_tick`:
    the fake loop answers `can_chase` with something to call,
    which is true, so the menu asks it for `chasing` as it is
    made. Decided: `FakeLoop` in `tests/test_windows_app.py` gets
    `can_chase = False` next to its `chasing` (a fifth named
    place), and that test stays as it is. Tried with it: the 10
    cases named above fail and no other.
  - Done: `_AFTER_SLEEP` and the private `Menu._without_switch()`
    in `menu.py` (`ENTRIES` itself for a loop that cannot chase,
    else with `Entry("laser", "Laser dot", checked=bool(loop.chasing))`
    after Sleep); `entries` builds on it and `choose` looks keys
    up in it when there is a login switch (without one still
    `self.entries`); no branch for "laser". The words of the
    file, the class, `entries` and `choose` say it. 16 new test
    cases in 8 functions in `tests/test_menu.py`; no test there
    changed. Outside, only the named places: `NoLoop` gets
    `can_chase = False`; in `tests/test_windows_app.py`
    `FakeLoop.can_chase = False`, `WITH_SWITCH`, `held` and the
    ticks in the one test, and "seven" in the one name. 26
    mutation checks by the agent (the place, two ways; shown for
    a loop that cannot chase; never shown; greyed out; the key or
    the title wrong; the tick always off, always on, not plain,
    kept; `can_chase` kept or asked with a default; `chasing`
    asked of a loop that cannot chase; beside a switch: the entry
    dropped, the switch not before Quit, the switch asked for
    "laser", "laser" not found, every key asking the switch, the
    look-up without a switch not `self.entries`; choosing it
    chases, shows anew or saves), each seen to fail and put back.
    Checked by the main agent: the change read, the suite run
    (1674), one mutation run again (every key asks the switch:
    18 failed, put back).
  - Beyond the brief, kept: one test that a stand-in without
    `can_chase` raises AttributeError (it holds the "asked as it
    is" rule).
  - For LZ7b, from the agent:
    `test_choosing_laser_dot_does_nothing_yet...` puts a recorder
    in place of `loop.chase` and is rewritten then; the branch
    comes before `elif self._loop.cat is None`, or leans on
    `loop.chase` doing nothing before a start; `loop.chase`
    shows the cat itself, so an OSError from the window comes
    out of `choose` as with Sleep.

Round 57 ended 2026-11-30 with LZP5b and LZ7a done (1674 tests).
The app brings its dot out while the cat chases, and the menu
holds "Laser dot" for a loop that can chase, with its tick. The
two are not joined yet: choosing the entry does nothing, so on a
PC the entry is seen and nothing happens.

Not sent yet (in order; each is written out to be done cold right
before it goes out):
- **LZ7b.** Choosing "Laser dot" turns the chase over:
  `loop.chase(not loop.chasing)` (`logic`; `menu.py`,
  `tests/test_menu.py`; needs LZ7a). With it the laser dot works
  from end to end. A try first: the "does nothing yet" test is
  rewritten, and the app's tests with the real loop may move.
  The first lines of `windows/app.py` say "nothing here sends the
  cat chasing yet" and are stale from then on (for `platform`,
  with LZP5c).
- **LZP5c.** A cat that is sent away takes the dot with it
  (`platform`; `windows/app.py`, `tests/test_windows_app.py`;
  needs LZP5b). To be sized first; with it the stale first lines
  of `windows/dot.py`.
- **S1n.** The lines for W3k (the main agent, docs only).
- Then LZA1 to LZA4, as in the plan.

### Round 58 (2026-11-30, chat `fun-shi-v2-work`): LZ7b, LZP5c

Asked by the owner: "LZ7B to logic and LZP5C to platform". One
item each, the same two agents. Both were looked at for their
size first and both go out whole. Side by side this time: the
tries below show that neither moves a test in the other's files.

Decided for LZ7b before it went out:
- One branch in `choose`, beside Sleep and after the look
  whether the cat has started: `self._loop.chase(not entry.checked)`.
  The entry is the one just looked up, so the loop is asked once
  whether its cat chases, at the choice, and told the other way.
- Before the start nothing is asked of the loop for it, like
  Sleep and Name... .
- No refresh, no save and no time read here: `Loop.chase` shows
  the cat itself, a chase is not kept in the save file, and the
  clock is read only when a save needs it. An OSError from a
  window with no screen comes out of `choose`, as with Sleep.
- What the cat ignores stays ignored: a cat that is held, falls
  or lands is not sent, and the entry shows no tick at the next
  read. The login switch is still never asked for it.
- Tried on a copy by the main agent right before it went out
  (the branch, then put back): 3 cases fail, in two functions of
  `tests/test_menu.py`, and no other:
  `test_choosing_laser_dot_does_nothing_yet_no_chase_nothing_shown_or_saved_and_the_switch_not_asked`
  (its two cases after the start) and
  `test_beside_laser_dot_no_entry_but_its_own_asks_the_switch_and_quit_does_not_wait_on_it`.
  No test of the app moves.

Decided for LZP5c before it went out:
- In `watch()`, in the branch that sends the cat away (an app
  has the whole screen, or the screen is locked), after the cat's
  window is hidden and its tick taken back: a dot that is out is
  hidden and then stopped, and `dot_out` goes down. A dot that is
  not out is asked nothing.
- The way back needs nothing new: it calls `tick()` before the
  cat's window is shown, and that tick brings the dot out again
  when the cat still chases.
- The chase itself is left to the loop. A hidden cat is not
  ticked, so its minute stands still while it is away; whether
  being sent away should end the chase is a later pick, not this
  item.
- A cat that is held is not sent away (the rule that is there),
  so its dot stays too.
- Nothing is caught: `watch` is wrapped by `own`.
- The file's first lines say what is true at the end of this
  round: the dot is out while the cat chases and goes away with
  the cat; the cat is sent chasing from the menu's "Laser dot"
  (LZ7b, this round).
- Tried on a copy by the main agent right before it went out
  (the lines in the away branch, then put back): all 1674 pass,
  so no test that exists has to change.

- [x] **LZ7b. Laser dot: choosing "Laser dot" turns the chase over** (done 2026-11-30, by agent `logic`; round 58; phase A; second part of LZ7; needs LZ7a)
  - Why: the entry is in the menu and choosing it does nothing,
    so nothing starts a chase.
  - Files: `deskcat/menu.py`, `tests/test_menu.py`.
  - Steps: the branch as decided above. The words of the file,
    the class and `choose` say it; "does nothing yet" goes.
  - Tests: choosing it on a cat that does not chase starts a
    chase (the cat chases, the next read shows the tick, the cat
    is shown at once); choosing it again stops it; after a chase
    that ended by itself a choice starts a new one; before the
    start nothing happens and the loop is not asked; a held cat
    is not sent and the entry stays without a tick; nothing is
    saved and the clock is not read; the login switch is never
    asked, with one and without; an OSError from the window
    comes out. The two named tests change, and no other. A
    mutation check for each rule.
  - Done when: the full suite passes; only the two files
    changed.
  - Done: one branch in `Menu.choose`, after the look whether the
    cat has started and beside Sleep:
    `elif key == "laser": self._loop.chase(not entry.checked)`.
    The words of the file, the class and `choose` say it. In
    `tests/test_menu.py` the two named tests changed (the first
    is now
    `test_choosing_laser_dot_tells_a_started_loop_the_other_way_once_and_the_menu_itself_shows_and_saves_nothing`;
    the second changed its last line only) and 5 new functions
    came (a choice starts the chase, shown once at once and
    ticked at the next read, and a second choice stops it; a
    sleeping cat is woken into the chase; a landing cat ignores
    the choice and a landed one starts a new chase; a held cat is
    not sent; an OSError from the window comes out, both ways).
    15 mutation checks by the agent (told the same way; always
    on; always off; no branch; the cat told and not the loop; a
    word that is not plain; a refresh of the menu's own; a save;
    the clock read; the name asked; the branch before the look
    whether the cat started; the switch asked; the window's error
    caught; told twice; a held-cat guard of the menu's own), each
    seen to fail and put back. Checked by the main agent: the
    change read, the suite run (1685), one mutation run again
    (told the same way: 7 failed, put back).
  - Beyond the brief, kept: the test for a sleeping cat.
  - For the owner's look (W3k): a choice made in the moment the
    cat lands after a won chase is ignored, so the tick stays
    off; it may feel like a click that was missed.

- [x] **LZP5c. Windows: a cat that is sent away takes the dot with it** (done 2026-11-30, by agent `platform`; round 58; phase B; third part of LZP5; needs LZP5b)
  - Why: a hidden cat is not ticked, so nothing takes its dot
    back: it would stay out over the video, the game or the lock.
  - Files: `deskcat/windows/app.py`,
    `tests/test_windows_app.py`.
  - Steps: the lines in `watch()` as decided above, with words
    that say why there; the file's first lines.
  - Tests: a cat that chases and is sent away (a full screen,
    and a lock) has its dot hidden and then stopped, once, with
    the cat's own hiding; nothing more is asked of the dot while
    it is away; on the way back the dot comes out again, started
    and then shown, when the cat still chases, and stays away
    when it does not; a cat that does not chase is sent away
    with nothing asked of the dot; a held cat keeps its dot; an
    error out of the dot there is shown and ends the cat with
    code 1. No test that exists changes. A mutation check for
    each rule.
  - Done when: the full suite passes; only the two files
    changed.
  - Done: in `watch()`, in the branch that sends the cat away,
    after the window is hidden and the tick taken back:
    `if dot_out:` the dot is hidden, then stopped, and `dot_out`
    goes down; `dot_out` joined the `nonlocal` line. The file's
    first lines and the words at `dot = Dot(root)` say what is
    true now. 6 new test cases in 4 functions (sent away while
    chasing, by a full screen and by a lock, then back, then
    away again; no chase, and a chase that ended while away; a
    held cat keeps its dot, on the fake loop's word; an error
    out of hiding or stopping the dot). No test that existed
    changed. 12 mutation checks by the agent (the dot left out;
    never hidden; never stopped; stopped before hidden; the dot
    before the cat's own window; `dot_out` left up; asked when
    not out; taken back for a held cat; taken back on every look;
    each of the two errors caught; the chase ended by the app),
    each seen to fail and put back. Checked by the main agent:
    the change read, the suite run (1685), one mutation run again
    (`dot_out` left up: 3 failed, put back).
  - Seen by the agent: a chase lives through a long time away.
    After ten minutes behind a video the cat still chases: the
    loop counts the gap as rest and one ordinary tick, so the
    minute loses a tenth of a second.
  - Known and left: a real held cat never chases (picking it up
    ends the chase), so the held-cat test stands on the fake
    loop's word.
  - For the owner's look (W3k): on the way back the dot is shown
    just before the cat's window; that this is not seen as a
    flash.

Round 58 ended 2026-11-30 with LZ7b and LZP5c done (1685 tests).
LZ7 and LZP5 are whole, and with them phases A and B of the
laser dot: on Windows "Laser dot" in the cat's menu sends the cat
after a red dot at the pointer, a second choice or the end of the
minute stops it, and a cat sent away takes its dot along. It runs
with the walk's frames; nothing of it has run on a PC.

Not sent yet (in order; each is written out to be done cold right
before it goes out):
- **LZA1.** Run frames (`logic`; phase C; `sprites.py`,
  `tests/test_sprites.py`). To be sized first: the plan says
  three named tests of `test_sprites.py` move.
- **LZP6.** A test only: "Laser dot" chosen from the opened
  menu of the real app brings the dot out with the next tick,
  shows its tick at the next opening, and a second choice takes
  it back (`platform`; `tests/test_windows_app.py`). The two
  halves are each held by tests; nothing yet holds them joined
  in the app.
- **LZP7.** The first lines of `windows/dot.py` say nothing
  makes a dot; made true (`platform`; words only).
- **LZD.** Phase D, the main agent, docs only: the lines for W3k
  (with S1n: from "For the owner's look" in the S1 items and in
  LZP1 to LZP5c, LZ7b) and the spec's section 5 in full.
- A pick to make, not an item yet: whether a cat that is sent
  away should end its chase (now the minute stands still).
- Then LZA2 to LZA4, as in the plan.

### Round 59 (2026-11-30, chat `fun-shi-v2-work`): LZA1a, LZP6

Asked by the owner: "LZ A1 to logic and LZ P6 to platform". One
item each, the same two agents, side by side (no file shared:
`sprites.py` and its tests for one, `tests/test_windows_app.py`
for the other).

Set right first: round 58's list named "whether a cat that is
sent away should end its chase" as a pick still to make. It was
made in round 46 (pick 10: a hidden cat's chase waits; only
ticked time counts), and LZP5c does just that. Nothing is open.

Both were looked at for their size first. LZP6 is one thing and
goes out whole. LZA1 is two things and is cut:
- LZA1a (goes out): the six run frames are drawn, as `RUN` in
  `sprites.py`. Nothing shows them and they are not in the table.
- LZA1b (not sent): "run" stands in `ANIMATIONS` with its speed.
  This is the part that moves the named tests of
  `tests/test_sprites.py` (the table's counts and speeds).

Decided for LZA1a before it went out:
- Six frames, as the spec's section 3 says for Run. Facing right,
  like all the art.
- Each is `_STAND` with rows 27 to 31 replaced (the belly's line
  with the tops of the legs, and the lower legs). Rows 0 to 26
  stay as they are: the head and the back do not move, as in the
  walk, so the cat does not jump about in its 32 pixels and one
  frame is five rows of drawing and not thirty-two. The tail
  stays too; a tail that streams behind is a later item if the
  eye wants it.
- What makes it a run and not a fast walk: the legs go in pairs,
  the two front ones together and the two hind ones together (the
  walk's go crosswise); they reach further forward and back than
  in any walk frame; and in at least one frame no foot is on the
  ground, in at least one a foot is. The six go round as one
  bound: gathered under the belly, pushing off, stretched in the
  air, coming down on the front feet, gathering again.
- The same letters as the walk's legs: `k` outline, `o` fur, `w`
  paws. No new colour.
- `RUN` stands after `WALK`, with words that say what moves. It
  is not put into `ANIMATIONS` and nothing uses it.
- In `tests/test_sprites.py` the list `FRAMES`, which is made
  from the table, gets the six run frames added by hand until
  they are in the table, so that the tests for every frame (32
  by 32, the palette, the mirror, the bytes) hold them too.
- Tried on a copy by the main agent (a `RUN` made of four walk
  frames added to `sprites.py`, then put back): all 1685 pass, so
  a new name in the file moves nothing.

Decided for LZP6 before it went out:
- A test only, in `tests/test_windows_app.py`, with the real
  loop, the real driver and the real menu: "Laser dot" chosen
  from the opened menu, as Tk makes the choice. No line of the
  app changes. If the joined thing does not do what the tests
  below say, nothing is mended in this item: it is reported.

- [x] **LZA1a. Laser dot: the six run frames are drawn** (done 2026-11-30, by agent `logic`; round 59; phase C; first part of LZA1)
  - Why: a cat that chases runs with the walk's frames, three
    times as fast: sliding legs. The spec has Run with 6 frames.
  - Files: `deskcat/sprites.py`, `tests/test_sprites.py`.
  - Steps: `RUN` as decided above. `FRAMES` in the tests gets its
    six frames.
  - Tests: six frames, each unlike the others, unlike every walk
    frame and unlike the standing one; rows 0 to 26 are the
    standing cat's; only `k`, `o`, `w` and clear in rows 28 to
    31; at least one frame with no foot on the bottom row and at
    least one with one; in at least one frame the legs reach
    further left and further right than in any walk frame; `RUN`
    is not in the table yet; the tests for every frame hold the
    six too. No test that exists changes besides `FRAMES`. A
    mutation check for each rule.
  - Done when: the full suite passes; only the two files
    changed.
  - Done: `RUN` in `sprites.py` after `WALK`, six frames, each
    `_with_rows(_STAND, ...)`, with words above it. The belly's
    line is row 26 and not 27 (the main agent's slip above), so
    rows 0 to 26 stay and rows 27 to 31 are the legs. The six:
    0 the hind feet down under the belly, the front legs tucked
    back and lifted; 1 the push, hind legs slanting back on the
    ground, front legs reaching in the air; 2 stretched out, no
    foot down, the legs reach columns 1 and 30 (the walk's: 4
    and 27); 3 down on the front feet, far forward, the hind
    legs trailing in the air; 4 the body over the front feet,
    the hind legs drawn up short; 5 the front legs left behind
    on the ground, the hind ones swinging forward to come down.
    In `tests/test_sprites.py`: `FRAMES` gets "run 0" to "run 5"
    (24 more cases of the tests for every frame) and 7 new tests
    with a helper `reach` (six unlike frames; only the legs move,
    in the walk's letters; which frames touch the ground; the
    reach; every leg closed and joined to the belly; `RUN` not in
    the table). No test that existed changed. 22 mutation checks
    by the agent (the eight named; five and seven frames; a paw
    of two colours; a leg cut off; an outline left out; a foot
    with no line under it; a row of 31; one run frame in the
    table), each seen to fail and put back. Checked by the main
    agent: the change read, the six frames looked at as text, the
    suite run (1717), one mutation run again (a walk frame
    slipped in: 2 failed, put back).
  - Known and left: the ground test holds the exact pattern
    (only frame 2 in the air), stricter than "at least one";
    frames 1 and 3 share their rows 27 and 28 with `FALL[0]`.
  - For the owner's look (W3k): nobody has seen the run move.
    Whether it reads as a run, and whether the one frame in the
    air makes the cat hop.

- [x] **LZP6. Windows: a test that the choice brings the dot out** (done 2026-11-30, by agent `platform`; round 59; phase B; a test only)
  - Why: the menu's half and the app's half are each held by
    tests, and nothing holds them joined: no test chooses "Laser
    dot" in the real app and sees the dot.
  - Files: `tests/test_windows_app.py`.
  - Tests: "Laser dot" chosen from the opened menu of the real
    app: the cat chases at once and nothing is asked of the dot
    yet; the next tick starts the dot and then shows it; the
    menu opened again shows the entry's tick; a second choice
    stops the chase, the next tick hides and then stops the dot,
    and the tick is off at the next opening; a chase left to
    itself ends after its minute with the dot taken back and the
    tick off. No test that exists changes. Each new test is seen
    to fail once with a line of the app or the menu broken, and
    that line put back.
  - Done when: the full suite passes; only the one file changed.
  - Done: 2 new tests and a helper `laser_tick` in
    `tests/test_windows_app.py`:
    `test_laser_dot_from_the_opened_menu_sends_the_real_cat_chasing_and_the_next_tick_brings_the_dot_out`
    (the choice, the next tick, the tick on, the second choice,
    the dot taken back, the tick off) and
    `test_a_chase_chosen_from_the_menu_and_left_to_itself_ends_after_its_minute_with_the_dot_back_and_no_tick`.
    The joined thing does what the item says; nothing needed
    mending. Six breaks by the agent, each put back, both tests
    failing under every one (in `menu.py`: the branch doing
    nothing, the entry never ticked, always ticked; in `app.py`:
    the dot never out, never taken back by a tick, shown before
    started); the two files have the checksums they had. Checked
    by the main agent: the suite run (1717), one break run again
    (the branch doing nothing: 2 failed, put back).
  - Seen by the agent, by reading and a try that was not kept:
    "Laser dot" chosen on a sleeping cat brings the dot out a
    tenth of a second later, not up to a second: the choice wakes
    the cat and the driver's `follow_rate()` right after it sets
    the fast timer.
  - For the owner's look (W3k): whether the right-click menu
    still opens on a cat that is running after the dot (the
    tests click exactly on the cat, which a hand may not).

Round 59 ended 2026-11-30 with LZA1a and LZP6 done (1717 tests).
The six run frames are drawn and nothing shows them yet. The
joined laser dot is held by tests in the real app.

Not sent yet (in order; each is written out to be done cold right
before it goes out):
- **LZA1b.** "run" stands in `ANIMATIONS` with its speed
  (`logic`; `sprites.py`, `tests/test_sprites.py`). A try first:
  the table's counts and speeds in `test_sprites.py` move, and
  whatever else holds the list of animations. The line that adds
  the run frames to `FRAMES` by hand goes.
- **LZP7.** The first lines of `windows/dot.py` say nothing
  makes a dot; made true (`platform`; words only).
- **LZA2.** A chasing cat that ran in a tick shows "run" (`logic`;
  `cat.py`, `tests/test_cat.py`; needs LZA1b).
- **LZD.** Phase D, the main agent, docs only: the lines for W3k
  (with S1n) and the spec's section 5 in full.
- Then LZA3 and LZA4 (the pounce), as in the plan.

### Round 60 (2026-11-30, chat `fun-shi-v2-work`): LZA1b, LZP7

Asked by the owner: "LZ A1B to Logic, LZ P7 to Platform". One
item each, the same two agents, side by side (no file shared).
Both were looked at for their size first; each is one small
thing and goes out whole.

Decided for LZA1b before it went out:
- `"run": Animation(RUN, fps=10, loops=True)` in `ANIMATIONS`,
  right after "walk". Ten frames a second: the speed has to
  divide the app's ten ticks a second, and the next one down,
  five, would hold each frame for two ticks while the cat covers
  36 points in them. One bound of six frames then takes 0.6
  seconds. A guess until it is seen on a PC.
- It loops, like the walk. Nothing plays it yet (LZA2).
- In `tests/test_sprites.py` the v1 numbers stay as they are,
  under their names (`V1_FRAME_COUNTS`, `V1_SPEEDS`): they are
  what the spec's v1 lines say. What came after v1 gets its own
  pair next to them, and the two table tests hold both together,
  with names that say so.
- The line that adds the run frames to `FRAMES` by hand goes:
  the table brings them now.
- Tried on a copy by the main agent right before it went out
  (the one line in the table, then put back): 3 tests fail, all
  in `tests/test_sprites.py`, and no other:
  `test_table_holds_exactly_the_v1_animations_with_the_frame_counts_from_the_spec`,
  `test_each_animation_plays_at_the_speed_chosen_for_it` and
  `test_the_run_is_not_in_the_table_yet`. No test of the cat,
  the loop, the player or a window moves.

Decided for LZP7 before it went out:
- Words only, in `deskcat/windows/dot.py`: the first lines say
  "Showing and hiding have nothing to do with that timer yet, and
  nothing makes a dot yet". True now: `app.py` makes one dot,
  starts it and then shows it while the cat chases, and hides it
  and then stops it after, and when the cat is sent away. The
  whole file is read for other words that are no longer true.
- No line of code changes and no test changes. The main agent
  checks that the file's code is what it was.

- [x] **LZA1b. Laser dot: "run" stands in the table** (done 2026-11-30, by agent `logic`; round 60; phase C; second part of LZA1; needs LZA1a)
  - Why: the six run frames are drawn and in no table, so nothing
    could play them.
  - Files: `deskcat/sprites.py`, `tests/test_sprites.py`.
  - Steps: the line in the table as decided above; the words
    above `RUN` and above the table say what is true.
  - Tests: the table holds the seven of v1 with their counts and
    speeds and "run" with six frames at ten a second; its frames
    are `RUN`; it loops; land is still the only one that plays
    once; every speed still divides ten; a player can play "run"
    through all six and round again. The three named tests
    change, the by-hand line of `FRAMES` goes, and no other test
    changes. A mutation check for each rule.
  - Done when: the full suite passes; only the two files
    changed.
  - Done: `"run": Animation(RUN, fps=10, loops=True)` right after
    "walk", with words above it (nothing plays it yet; ten a
    second is a guess); the words above `RUN` say it stands in
    the table. In `tests/test_sprites.py`: `LATER_FRAME_COUNTS`
    and `LATER_SPEEDS` next to the v1 pair, which is untouched;
    the by-hand line of `FRAMES` is gone; the three named tests
    changed (the two table tests hold v1 and later together and
    are named so; the third is turned over: the frames are
    `RUN`, it loops at ten, it comes right after "walk", its
    frames stand under no other name); 1 new test (a `Player`
    shows each of the six for one tick and goes round). 13
    mutation checks by the agent (not in the table; speed 5;
    speed 3; plays once; the walk's frames; five of six; after
    "sit"; at the end; another name; the run frames under "walk"
    too; a v1 speed, count and entry changed), each seen to fail
    and put back. Checked by the main agent: the change read,
    the suite run (1718), one mutation run again (speed 5: 3
    failed, put back).
  - For LZA2, from the agent: in `Cat._show` (`deskcat/cat.py`,
    about line 218) the branch for a chasing cat that ran plays
    "walk", and its words say "until the run has frames of its
    own". That one name is the change; tests that expect walk
    frames from a chasing cat will move.

- [x] **LZP7. Windows: the dot's own words made true** (done 2026-11-30, by agent `platform`; round 60; phase B; words only)
  - Why: the first lines of `windows/dot.py` say nothing makes a
    dot and that showing has nothing to do with the timer. Both
    were true when written and are not now.
  - Files: `deskcat/windows/dot.py`.
  - Steps: as decided above.
  - Tests: none new. The full suite passes as it is.
  - Done when: the full suite passes; only the one file changed,
    and in it only words.
  - Done: the file's first lines (showing and following are two
    things and neither does the other; `app.py` makes the one dot
    and does the two together, started then shown while the cat
    chases, hidden then stopped when the chase is over or the cat
    is sent away), and the words of `_step` ("the cat lives on"
    holds for a step the timer brought; the first step's error
    goes to whoever called `start()`, the app's tick, which ends
    the cat). Looked at and left as still true: the class's
    words, `show`, `hide`, `move_to`, `follow`, `start`, `stop`,
    the words at the constants. No test added. Checked by the
    main agent: the two changes read; the file's code without its
    docstrings has the checksum it had before the item went out;
    the suite run (1718).
  - Known and left, from the agent: an error out of a later step
    of the dot's timer goes into Tk, since that timer is not
    wrapped by the app's `own`. That the cat lives on after it is
    believed, not seen.

Round 60 ended 2026-11-30 with LZA1b and LZP7 done (1718 tests).
LZA1 is whole: "run" is in the table, six frames at ten a
second, and nothing plays it yet. The dot's file says what is
true.

Not sent yet (in order; each is written out to be done cold right
before it goes out):
- **LZA2.** A chasing cat that ran in a tick shows "run" and not
  "walk" (`logic`; `cat.py`, `tests/test_cat.py`; needs LZA1b). A
  try first: the tests that expect the walk's frames from a
  chasing cat move, maybe in `test_loop.py` and the app's tests
  too.
- **LZA3.** The pounce frames (the spec has Pounce with 5). For
  `platform`, which has nothing left of its own in the laser
  dot: the open work is spread over both. `sprites.py`,
  `tests/test_sprites.py`. To be cut first, as LZA1 was: drawn,
  then into the table.
- **LZA4.** The win plays the pounce (`logic`; `cat.py`).
- **LZD.** Phase D, the main agent, docs only: the lines for W3k
  (with S1n) and the spec's section 5 in full.
- Not an item yet: an error in a later step of the dot's timer
  goes into Tk.


### Round 61 (2026-11-30, chat `fun-shi-v2-next`): LZA2, LZA3a

Asked by the owner: "LZA 2 for logic and LZA 3 for platform". One
item each, two agents started once in this chat (`logic`,
`platform`), side by side: no file is shared (`cat.py` with
`tests/test_cat.py` and `tests/test_loop.py` for one;
`sprites.py` with `tests/test_sprites.py` for the other).

Both were looked at for their size first. LZA2 is one name in the
source and goes out whole. LZA3 is two things and is cut, as LZA1
was:
- LZA3a (goes out): the five pounce frames are drawn, as `POUNCE`
  in `sprites.py`. Nothing shows them and they are not in the
  table.
- LZA3b (not sent): "pounce" stands in `ANIMATIONS`, played once,
  with its speed. This is the part that moves tests that exist
  (`test_land_is_the_only_animation_that_plays_once` and the two
  table tests).

Decided for LZA2 before it went out:
- In `Cat._show` the branch for a chasing cat that ran in the
  tick gives "run" where it gave "walk". Nothing else changes: a
  chasing cat that stood shows idle, a wandering cat shows the
  walk, the run faces the way the cat ran (the mirror, as the walk
  does), and what is left of a run never shows after the chase
  has ended.
- The run plays at ten frames a second, as the walk does, and has
  six frames, as the walk has: a test that counts frames by ticks
  keeps its sums.
- The words in `cat.py` that say "the walk" for a chasing cat
  (the class's own, about line 21, and the ones in `_show`) say
  what is true after.
- Tried on a copy by the main agent right before it went out (the
  one name, then put back): 37 cases fail, in 12 test functions,
  and no other. In `tests/test_cat.py` (8; most through the
  helper `in_mid_run`, which waits for three ticks of "walk"):
  `test_a_chasing_cat_shows_the_walk_at_its_own_speed_on_a_tick_in_which_it_ran_facing_the_way_it_ran`,
  `test_what_a_chasing_cat_shows_is_what_it_did_on_that_very_tick`,
  `test_a_cat_stopped_in_mid_run_shows_idle_at_once_and_a_new_chase_begins_standing`,
  `test_a_cat_picked_up_in_mid_run_shows_dragged_then_falls_lands_and_stands_and_never_shows_the_walk`,
  `test_a_cat_picked_up_in_mid_run_and_put_down_on_the_ground_stands_at_once`,
  `test_the_minute_ending_right_after_a_tick_in_which_the_cat_ran_lands_it_and_sits_it_down`,
  `test_the_menus_sleep_in_mid_run_shows_sleep_at_once`,
  `test_after_a_chase_that_ended_in_mid_run_the_cat_shows_what_it_would_with_no_pointer`.
  In `tests/test_loop.py` (4):
  `test_the_pointer_is_called_once_in_each_tick_while_the_cat_chases_and_the_cat_runs_to_where_it_says`,
  `test_a_pointer_that_moves_is_followed_and_what_it_says_reaches_the_cat_as_it_is`,
  `test_an_answer_that_is_no_real_number_counts_as_none_and_the_next_tick_asks_again`,
  `test_an_answer_that_is_a_real_number_reaches_the_cat_as_it_is_and_the_cat_runs`.
  No test of the menu, the sprites, the player or a window moves
  (the two tests of LZP6 in the real app stay as they are).
- Left for a later item, since `sprites.py` is the other agent's
  file in this round: the words above "run" in the table there
  say "nothing plays it yet".

Decided for LZA3a before it went out:
- Five frames, as the spec's section 3 says for Pounce. Facing
  right, like all the art. No new colour: the palette's letters
  only.
- The cat pounces where it stands: the window does not move
  inside an animation, so the five are one leap up and down in
  the cat's own 32 pixels. Here the whole body moves, the head
  too (the run kept them still; a pounce that only moved the
  legs would be a hop).
- The five, in order: 0 wound up, crouched low, all feet down;
  1 the push, the hind feet still down and the front paws off
  the ground; 2 in the air, higher than the cat stands, no foot
  down; 3 down on the front paws, the hind feet still in the
  air; 4 the catch, crouched low over the front paws, all feet
  down.
- The eyes are open in all five (the land's first frame, which
  is also a crouch, has them shut): the cat looks at what it
  catches.
- `POUNCE` stands after `LAND`, since it may use `_crouched`; a
  small helper next to `_crouched` (for a cat moved up) is
  allowed. Words above it say what moves. It is not put into
  `ANIMATIONS` and nothing uses it.
- In `tests/test_sprites.py` the list `FRAMES`, which is made
  from the table, gets the five added by hand until they are in
  the table (as the run's six were in LZA1a), so the tests for
  every frame hold them too.
- For `platform`, outside its role: it has nothing left of its
  own in the laser dot, and the open work is spread over both.
- A new name in `sprites.py` moves no test (seen in LZA1a's try).

- [x] **LZA2. Laser dot: a chasing cat that ran shows the run** (done 2026-11-30, by agent `logic`; round 61; phase C; needs LZA1b)
  - Why: the six run frames stand in the table and nothing plays
    them; a chasing cat runs with the walk's frames, three times
    as fast.
  - Files: `deskcat/cat.py`, `tests/test_cat.py`,
    `tests/test_loop.py`.
  - Steps: the one name in `Cat._show`, as decided above; the
    words about it made true.
  - Tests: a chasing cat shows "run" on a tick in which it ran,
    each of the run's six frames in turn and round again, the
    mirror when it ran left; idle on a tick in which it stood; a
    chasing cat never shows "walk"; a wandering cat shows "walk"
    and never "run"; a cat stopped, picked up or put to sleep in
    mid-run shows no "run" after. The 12 named tests change
    (names that say "walk" for a chasing cat are set right), and
    no other test changes. A mutation check for each rule.
  - Done when: the full suite passes; only the three files
    changed.
  - Done: in `Cat._show` the chase's branch gives "run"; its
    words and the class's own say the run, "and never the walk".
    The agent ran the try again first: the same 37 cases in the
    same 12 functions. In `tests/test_cat.py`: the helper
    `in_mid_run` waits for three ticks of "run"; two names set
    right
    (`test_a_chasing_cat_shows_the_run_at_its_own_speed_on_a_tick_in_which_it_ran_facing_the_way_it_ran`,
    which now also holds that the run has six frames, and
    `test_a_cat_picked_up_in_mid_run_shows_dragged_then_falls_lands_and_stands_and_never_shows_the_run`);
    `test_after_a_chase_that_ended_in_mid_run_...` also holds
    that no "run" shows; 1 new test
    (`test_a_wandering_cat_shows_the_walk_and_never_the_run_also_after_a_chase_that_ended_in_mid_run`).
    In `tests/test_loop.py`: the four lines expect "run", no
    name changed. 8 mutation checks by the agent ("walk" back in
    the chase's branch; "run" for a wandering cat; `and
    self._ran` dropped; "run" for a chasing cat that stood; the
    look at CHASE dropped; `_ran` not cleared each tick; the run
    never mirrored; `chase()` keeps the old `_ran`), each seen to
    fail and put back. Checked by the main agent: the change
    read, the suite run (1745 with LZA3a), one mutation run again
    ("walk" back: 38 failed, put back).
  - Known and left, from the agent: the words above "run" in the
    table of `sprites.py` still say "nothing plays it yet" (the
    other agent's file in this round; LZA2w below).

- [x] **LZA3a. Laser dot: the five pounce frames are drawn** (done 2026-11-30, by agent `platform`; round 61; phase C; first part of LZA3)
  - Why: the win at the end of the chase's minute plays the
    land's two frames; the spec has Pounce with 5 frames, never
    drawn.
  - Files: `deskcat/sprites.py`, `tests/test_sprites.py`.
  - Steps: `POUNCE` as decided above. `FRAMES` in the tests gets
    its five frames.
  - Tests: five frames, each unlike the others and unlike every
    frame in the table; the first and the last have their top
    lower than the standing cat's, the third has it higher; the
    bottom row is clear in the third only; in the second the
    bottom row is clear from column 16 on (the front paws are
    up), in the fourth it is clear before column 16 (the hind
    feet are up); every frame has at least as many `e` as the
    standing cat (eyes open); `POUNCE` is not in the table yet;
    the tests for every frame hold the five too. No test that
    exists changes besides `FRAMES`. A mutation check for each
    rule.
  - Done when: the full suite passes; only the two files
    changed.
  - Done: `POUNCE` in `sprites.py` after `LAND`, five frames,
    with words above it, and a helper `_lifted(frame, lift)` next
    to `_crouched` (the frame moved up, the rows under it clear).
    The five: 0 `_crouched(_STAND, 3)` with the eyes open, its
    top in row 7; 1 the cat one row up (top in row 3), the hind
    legs stretched straight down to the ground, the front paws
    ending in row 29; 2 three rows up (top in row 1), the hind
    legs trailing back and the front ones reaching forward and
    down, rows 29 to 31 clear; 3 one row up again, the front legs
    stretched down to the ground a column ahead, the hind feet
    ending in row 29; 4 crouched two rows low (top in row 6) over
    the front paws where they came down, the hind feet under it.
    In `tests/test_sprites.py`: `FRAMES` gets "pounce 0" to
    "pounce 4" by hand (20 more cases of the tests for every
    frame), a helper `top`, and 6 new tests (five unlike frames,
    unlike every frame in the table; low, high, low; the ground;
    which feet are up in the push and in the coming down; the
    eyes; held by the tests for every frame and not in the
    table). No test that existed changed. 23 mutation checks by
    the agent (four frames; two alike; a land frame as the last
    and as the first; the first or the last at standing height;
    the air frame not lifted; a foot down in the air; a front paw
    down in the push; a hind foot down in the coming down; no
    foot down in 0, 1 or 3; eyes shut in 2 or 4; in the table as
    "pounce", under another name, one frame inside land; the five
    left out of `FRAMES`, only four of them; a new letter; a
    short row), each seen to fail and put back. Checked by the
    main agent: the change read, the five frames looked at as
    text (every leg closed and joined), the suite run (1745), one
    mutation run again (the last frame at standing height: 1
    failed, put back).
  - Known and left: no test holds that every leg is closed and
    joined to the body (the run has one); it was looked at by the
    agent and by the main agent.
  - For the owner's look (W3k): nobody has seen the pounce move.
    Whether a leap of three rows reads as a pounce at this size.

Round 61 ended 2026-11-30 with LZA2 and LZA3a done (1745 tests).
A chasing cat shows the run's six frames while it runs. The
pounce is drawn, in no table, and nothing plays it.

Not sent yet (in order; each is written out to be done cold right
before it goes out):
- **LZA3b.** "pounce" stands in `ANIMATIONS`, played once, with
  its speed (`sprites.py`, `tests/test_sprites.py`). A try first:
  `test_land_is_the_only_animation_that_plays_once`, the two
  table tests and the by-hand line of `FRAMES` move. To decide
  first: the speed (ten a second gives half a second).
- **LZA2w.** Words only: the lines above "run" in the table of
  `sprites.py` say "nothing plays it yet"; the chasing cat plays
  it. The same file as LZA3b, so not in one round with it for
  two agents.
- **LZA4.** The win plays the pounce and not the land (`logic`;
  `cat.py`, `tests/test_cat.py`; needs LZA3b). To be sized first:
  the win's land is a flag shared with a real landing.
- **LZD.** Phase D, the main agent, docs only: the lines for W3k
  (with S1n) and the spec's section 5 in full.
- Not an item yet: an error in a later step of the dot's timer
  goes into Tk; a test that every leg of the pounce is closed.

### Round 62 (2026-11-30, chat `fun-shi-v2-next`): LZA3b, LZA4a

Asked by the owner: "LZA3B for platform and LZA4 for logic". One
item each, the same two agents, side by side: no file is shared
(`sprites.py` with `tests/test_sprites.py` for one; only
`tests/test_cat.py` for the other).

Both were looked at for their size first, with a try on a copy by
the main agent (both changes made, the suite run, all put back).
LZA3b is one line in the table and moves 4 tests of its own file:
it goes out whole. LZA4 is one name in `Cat._show` (`"pounce" if
self._won else "land"`), but with it 21 test functions fail (16
in `tests/test_cat.py`, 4 in `tests/test_loop.py`, 1 in
`tests/test_menu.py`), and many of them count the land's two
ticks by hand: the pounce has five. That is too big for one item
and is cut:
- LZA4a (goes out): tests only, in `tests/test_cat.py`. The tests
  of the win take what a cat that won shows, and for how many
  ticks, from one place. Nothing in the source changes and the
  cat does what it did. It needs nothing of LZA3b.
- LZA4b (not sent): the one name in `Cat._show`, that one place
  in the tests turned to "pounce", the 4 tests of
  `tests/test_loop.py` and the 1 of `tests/test_menu.py`, and
  the words in `cat.py`. Needs LZA3b and LZA4a.

Decided for LZA3b before it went out:
- `"pounce": Animation(POUNCE, fps=10, loops=False)` at the end
  of `ANIMATIONS`, right after "land": the two that play once
  stand together.
- Ten frames a second, so the five take half a second. All that
  moves in the table goes at ten (walk, run, fall, land); the
  slower ones are poses. And the cat is busy for as long as its
  win shows (no click, no menu's switch reaches it), so the win
  stays short. A guess until it is seen on a PC.
- It plays once, like the land: the cat that won sits when it is
  over (LZA4b).
- In `tests/test_sprites.py`: "pounce" joins `LATER_FRAME_COUNTS`
  (5) and `LATER_SPEEDS` (10); the by-hand line of `FRAMES` goes,
  the table brings the five now; the v1 pair stays untouched.
- The words above `POUNCE` say it stands in the table and that
  nothing plays it yet. The words above "run" in the table are
  left as they are (LZA2w, its own item).
- Tried on a copy by the main agent right before it went out
  (the one line in the table, then put back): 4 tests fail, all
  in `tests/test_sprites.py`, and no other:
  `test_table_holds_exactly_the_v1_animations_and_the_later_run_with_the_frame_counts_from_the_spec`,
  `test_each_animation_of_v1_and_the_later_run_plays_at_the_speed_chosen_for_it`,
  `test_land_is_the_only_animation_that_plays_once`,
  `test_the_pounce_is_held_by_the_tests_for_every_frame_but_is_not_in_the_table_yet`.
  No test of the cat, the loop, the player, the menu or a window
  moves.

Decided for LZA4a before it went out:
- One place in `tests/test_cat.py`, above the helper `winner`:
  `WIN = "land"`, the name of what a cat that won shows before it
  sits, and from it the frames (`ANIMATIONS[WIN].frames`) and
  the number of ticks of a tenth of a second the win lasts (one
  for each frame: the land and the pounce both go at ten a
  second).
- Every test of the win that writes "land" for the win, or the
  land's two frames, or its two ticks or its fifth of a second by
  hand, takes them from that place, so that for LZA4b the one
  line is turned and these tests need nothing more, as far as
  that can be done. What cannot be done so is named in the
  report.
- The land of a real fall keeps its own name, written by hand: a
  test that drops a cat holds "land" as before.
- Names of tests and helpers that say "lands" or "the land" for
  the win are set right so that they are true for any `WIN` ("the
  win", "wins").
- That nothing was made weaker is checked by mutations of
  `cat.py`, each run before the tests are touched and again
  after: the same ones must fail (the win not begun; the cat not
  sat down after it; sat down on the first tick of it; a fall's
  land sitting a cat; the win begun by a chase stopped by hand;
  a click reaching a cat in its win).
- The other agent changes `sprites.py` at the same time; this
  item neither reads "pounce" from the table nor waits for it.

- [x] **LZA3b. Laser dot: "pounce" stands in the table** (done 2026-11-30, by agent `platform`; round 62; phase C; second part of LZA3; needs LZA3a)
  - Why: the five pounce frames are drawn and in no table, so
    nothing could play them.
  - Files: `deskcat/sprites.py`, `tests/test_sprites.py`.
  - Steps: the line in the table as decided above; the words
    above `POUNCE` and in the table say what is true.
  - Tests: the table holds the seven of v1 with their counts and
    speeds, "run" with six at ten and "pounce" with five at ten;
    its frames are `POUNCE`; it stands right after "land", at the
    end; land and pounce are the only two that play once; every
    speed still divides ten; a player shows each of the five for
    one tick, is then finished and stays on the last. The four
    named tests change, the by-hand line of `FRAMES` goes, and no
    other test changes. A mutation check for each rule.
  - Done when: the full suite passes; only the two files
    changed.
  - Done: `"pounce": Animation(POUNCE, fps=10, loops=False)` at
    the end of the table, after "land", with words above it
    (nothing plays it yet; once, like the land; ten a second and
    why; a guess); the words above `POUNCE` say it stands in the
    table. The agent ran the try again first: the same four
    tests. In `tests/test_sprites.py`: "pounce" in
    `LATER_FRAME_COUNTS` (5) and `LATER_SPEEDS` (10), the v1 pair
    untouched; the by-hand line of `FRAMES` is gone; two names
    set right with their bodies as they were
    (`test_table_holds_exactly_the_v1_animations_and_the_later_ones_with_the_frame_counts_from_the_spec`,
    `test_each_animation_of_v1_and_each_later_one_plays_at_the_speed_chosen_for_it`);
    one changed
    (`test_land_and_pounce_are_the_only_animations_that_play_once_and_every_other_one_loops`);
    one turned over
    (`test_the_pounce_stands_in_the_table_at_the_end_right_after_the_land_with_its_own_five_frames_and_plays_once`);
    1 new test
    (`test_a_player_shows_each_of_the_five_pounce_frames_for_one_tick_then_is_finished_and_stays_on_the_last`).
    20 mutation checks by the agent (not in the table; speed 5;
    loops; the land's frames; four of the five; a copy of the
    tuple; before "land"; first in the table; another name; a
    pounce frame also under land or fall; sit's or run's count or
    speed; sit plays once; land loops; pounce left out of the
    counts; 5 in the speeds; the by-hand line left in), each seen
    to fail and put back. Checked by the main agent: the change
    read, the suite run (1746), one mutation run again (speed 5:
    3 failed, put back).

- [x] **LZA4a. Laser dot: the tests of the win take what it shows from one place** (done 2026-11-30, by agent `logic`; round 62; phase C; first part of LZA4; tests only)
  - Why: the win is to play the pounce (five ticks) where it
    plays the land (two). 16 test functions of
    `tests/test_cat.py` write the land and its two ticks by hand;
    turned all at once with the source they are too much for one
    item.
  - Files: `tests/test_cat.py`.
  - Steps: as decided above.
  - Tests: none new is needed; the tests that exist hold what
    they held, by `WIN`. The full suite passes with no line of
    the source changed. The named mutations of `cat.py` fail
    before and after.
  - Done when: the full suite passes; only the one file changed.
  - Done: above `winner` in `tests/test_cat.py`: `WIN = "land"`,
    `WIN_FRAMES = ANIMATIONS[WIN].frames`, `WIN_TICKS =
    len(WIN_FRAMES)`. The tests of the win hold the name, each
    frame in turn and the ticks by these; a count over a longer
    run is written as `WIN_TICKS - 1` ticks of the win and then
    the sitting. A fall's land is still written "land" by hand;
    the test of "no win" holds that neither `WIN` nor "land"
    shows. 13 names set right (for one,
    `test_the_land_of_a_win_is_over_after_a_fifth_of_a_second_and_the_cat_then_sits`
    is now
    `test_the_win_is_over_after_a_tenth_of_a_second_for_each_of_its_frames_and_the_cat_then_sits`;
    the others say "wins", "its win", "the win" where they said
    "lands", "the land"). No test added or removed (201 in the
    file before and after), no line of the source changed. The
    agent's check that every count holds for another win: a
    made-up win of 5, of 3 and of 1 frame, played once, put in
    inside the test run only: 201 pass each time. The six named
    mutations of `cat.py` fail the same tests before and after
    (27, 20, 17, 10, 4 and 2 cases). Checked by the main agent:
    the change read, the suite run (1746), one mutation run again
    (the cat not sat down after its win: failed, put back), and
    the try for LZA4b below.
  - Known and left, from the agent: `tests/test_loop.py` writes
    the win's "land" by hand in five lines (LZA4b); older rounds
    of this checklist name the old names of the tests (left: they
    were the names then).

Round 62 ended 2026-11-30 with LZA3b and LZA4a done (1746 tests).
LZA3 is whole: "pounce" is in the table, five frames at ten a
second, played once, and nothing plays it yet. The tests of the
win in `tests/test_cat.py` are ready for another win.

Tried on a copy by the main agent at the end of the round (the
one name in `Cat._show` and `WIN = "pounce"`, then put back): 5
tests fail and no other, where 21 did before LZA4a. In
`tests/test_loop.py`:
`test_a_bad_answer_through_all_of_the_minute_raises_nothing_and_the_cat_wins_where_it_stood`,
`test_chase_on_for_a_cat_that_chases_does_not_begin_its_minute_again_and_shows_it_all_the_same`,
`test_chasing_is_the_cats_own_asked_each_time_and_false_before_start_and_after_quit`,
`test_the_pointer_is_asked_on_the_tick_the_minute_ends_and_not_after_it`.
In `tests/test_menu.py`:
`test_after_a_chase_that_ended_by_itself_a_choice_starts_a_new_one_once_the_cat_has_landed`.

Not sent yet (in order; each is written out to be done cold right
before it goes out):
- **LZA4b.** The win plays the pounce: in `Cat._show` `"pounce"
  if self._won else "land"`, `WIN = "pounce"` in
  `tests/test_cat.py`, the five tests named above, and the words
  in `cat.py` that say the cat lands when it has won (`logic`;
  needs LZA3b and LZA4a). The try again first. Also to look at:
  line 736 of `tests/test_loop.py` holds that the land's first
  frame is never drawn, which no longer says much.
- **LZA2w.** Words only, in `sprites.py`: above "run" in the
  table "nothing plays it yet" (the chasing cat plays it); after
  LZA4b the same words above "pounce" and above `POUNCE`
  (`platform`; best after LZA4b, so that it is one reading).
- **LZD.** Phase D, the main agent, docs only: the lines for W3k
  (with S1n) and the spec's section 5 in full.
- Not an item yet: an error in a later step of the dot's timer
  goes into Tk; a test that every leg of the pounce is closed.

### Round 63 (2026-11-30, chat `fun-shi-v2-next`): LZA4b

Asked by the owner: "LZA4B for logic and only one agent this
time". One item, for `logic` alone; `platform` gets nothing in
this round.

Looked at for its size first: one name in the source, one line
and its neighbours in `tests/test_cat.py`, five tests in two
other files and one more that would hold nothing after. One
thing; it goes out whole.

Decided for LZA4b before it went out:
- In `Cat._show` the branch for a landing cat gives "pounce" when
  the land is the one of a win (`self._won`) and "land"
  otherwise. Nothing else in the cat changes: the flags, what
  "busy" is, when the cat sits, what a hand or a click does.
- So the win lasts as long as the pounce plays: five frames at
  ten a second, half a second (it was a fifth). The cat is busy
  for that long and sits on the tick the pounce is over.
- The pounce faces the way the cat faces, as the land did.
- A real fall shows "land" as before, also for a cat that won
  earlier.
- `WIN = "pounce"` in `tests/test_cat.py`; the tests of the win
  there were made for it in LZA4a.
- The words in `cat.py` that say the cat lands when it has won
  say what is true after (the class's own, the ones at `_won`, in
  `tick`, in `_think`, in `pick_up`). The names of the flags stay
  (`_landing` is "busy after coming down or winning"); a comment
  says so where it is set for a win.
- Tried on a copy by the main agent right before it went out
  (the one name and `WIN = "pounce"`, then put back): 5 tests
  fail and no other. In `tests/test_loop.py`:
  `test_a_bad_answer_through_all_of_the_minute_raises_nothing_and_the_cat_wins_where_it_stood`,
  `test_chase_on_for_a_cat_that_chases_does_not_begin_its_minute_again_and_shows_it_all_the_same`,
  `test_chasing_is_the_cats_own_asked_each_time_and_false_before_start_and_after_quit`,
  `test_the_pointer_is_asked_on_the_tick_the_minute_ends_and_not_after_it`.
  In `tests/test_menu.py`:
  `test_after_a_chase_that_ended_by_itself_a_choice_starts_a_new_one_once_the_cat_has_landed`
  (it also waits two ticks for the land to be over; the pounce
  takes five).
- A sixth test passes and would hold nothing:
  `test_chase_off_stops_the_cat_and_shows_it_at_once` in
  `tests/test_loop.py` holds "no win" by the land's first frame
  never being drawn. It holds the pounce's first frame too after.
- Left for a later item, words only: `deskcat/menu.py` says "a
  cat that is held, falls or lands is not sent" (a cat in its win
  is not sent either), and `sprites.py` says "nothing plays it
  yet" above "run", above "pounce" and above `POUNCE` (LZAw).

- [x] **LZA4b. Laser dot: the win plays the pounce** (done 2026-11-30, by agent `logic`; round 63; phase C; second part of LZA4; needs LZA3b and LZA4a)
  - Why: "pounce" stands in the table and nothing plays it; a cat
    that has won the dot shows the land of a fall.
  - Files: `deskcat/cat.py`, `tests/test_cat.py`,
    `tests/test_loop.py`, `tests/test_menu.py`.
  - Steps: the one name in `Cat._show`, as decided above; the
    words; `WIN = "pounce"`.
  - Tests: on the tick its minute ends the cat shows "pounce",
    its first frame, then each of the five for one tick, facing
    the way it faces, and sits on the tick the pounce is over; it
    is busy for all of it (a click, the menu's Sleep and a new
    chase do nothing); a cat taken in it is put down standing; a
    chase ended by anything but its minute shows neither the
    pounce nor a land; a cat that falls shows "land" and never
    "pounce", also one that won before; no cat shows "land" for a
    win. The five named tests change (and the sixth holds both
    frames), names that say "landed" for the win are set right,
    and no other test changes. A mutation check for each rule.
  - Done when: the full suite passes; only the four files
    changed.
  - Done: in `Cat._show` a landing cat shows `"pounce" if
    self._won else "land"`; the words of the class, at the two
    flags, in `tick`, in `_think` and in `pick_up` say the pounce
    (and that `_landing` is the cat's "busy" for both). The agent
    ran the try again first: the same five tests. `WIN =
    "pounce"` in `tests/test_cat.py`, and nothing else there had
    to change. `tests/test_loop.py` and `tests/test_menu.py` take
    `WIN`, `WIN_FRAMES`, `WIN_TICKS` from `test_cat` and do not
    write the name by hand: the four tests of the loop expect
    `WIN` (one waits `WIN_TICKS`),
    `test_chase_off_stops_the_cat_and_shows_it_at_once` holds
    that neither the pounce's first frame nor the land's is
    drawn, and the menu's test is now
    `test_after_a_chase_that_ended_by_itself_a_choice_starts_a_new_one_once_the_win_is_over`
    and chooses on every tick of the win (a little more than
    asked: busy for all of it). No new test, none removed. 12
    mutation checks by the agent ("land" back for a win; "pounce"
    for every landing cat; the two the other way round; `_won`
    or `_landing` not cleared in `pick_up`; the pounce never
    mirrored; the win not begun; not sat down after it; a stopped
    chase is a win, at once or a tick later; a click reaching a
    cat in its win; a cat in its win not busy), each seen to fail
    and put back. Checked by the main agent: the change read, the
    suite run (1746), one mutation run again ("pounce" for every
    landing cat: 11 failed, put back).
  - Known and left, from the agent: `deskcat/menu.py` says "held,
    falling or landing" in two places (about lines 120 and 146),
    which leaves out the pounce (LZAw below).
  - For the owner's look (W3k): the win now takes half a second.
    Whether the pounce can be seen at all at ten frames a second,
    and whether the cat that sits right after reads as "caught
    it".

Round 63 ended 2026-11-30 with LZA4b done (1746 tests). LZA4 is
whole and so is phase C of the laser dot: the cat runs with the
run's frames and pounces when it has won. `platform` had no item
in this round, on the owner's word.

Not sent yet (in order; each is written out to be done cold right
before it goes out):
- **LZAw.** Words only, no code: in `deskcat/sprites.py` "nothing
  plays it yet" above "run", above "pounce" and above `POUNCE`;
  in `deskcat/menu.py` "held, falls or lands" and "held, falling
  or landing" (a cat in its win is busy too). To be sized first:
  two files; checked by a checksum of each file's code without
  its comments and docstrings.
- **LZD.** Phase D, the main agent, docs only: the lines for W3k
  (with S1n) and the spec's section 5 in full.
- Not an item yet: an error in a later step of the dot's timer
  goes into Tk; a test that every leg of the pounce is closed.
- After the laser dot, phase 2's order has furniture next; it
  needs its plan first, as the laser dot did.

### Round 64 (2026-11-30, chat `fun-shi-v2-next`): LZAw1, LZAw2

Asked by the owner: "work on that next one", which is LZAw, the
next in the list above. Looked at for its size first: words only,
but in two files, so it is two items, one file each, and each
file goes to the agent whose it is. Side by side, no file shared.
- LZAw1 (`platform`, which drew the pounce and put it in the
  table): `deskcat/sprites.py`.
- LZAw2 (`logic`): `deskcat/menu.py`.

Decided before they went out:
- Words only: comments and docstrings. No line of code changes,
  no test changes, none is added.
- `sprites.py`, three places that say "nothing plays it yet":
  the words above `POUNCE` (about line 410), above "run" in the
  table (about 454) and above "pounce" in the table (about 466).
  True now: the cat that chases the dot plays "run" on a tick in
  which it ran, and the cat that has won plays "pounce" once and
  then sits (`Cat._show` in `cat.py`). What they say of the
  speeds being a guess until seen on a PC stays.
- `menu.py`, two places: "a cat that is held, falls or lands is
  not sent" (about line 120) and "Ignored by the cat itself while
  it is held, falling or landing" (about 146). True now: a cat in
  the pounce of its win is busy too, as it is in the land of a
  fall (the words of `Cat` in `cat.py` say it).
- Each agent reads all of its file for other words that are no
  longer true and names what it finds; it mends them only if
  they are about the run, the pounce or the win.
- Checked by the main agent with a checksum of each file's code
  without its comments and docstrings, taken before the items
  went out: `sprites.py` c6bc5d416ad6f8ab, `menu.py`
  3a8e8b29a3019170. Each must be the same after.

- [x] **LZAw1. Laser dot: the words in `sprites.py` made true** (done 2026-11-30, by agent `platform`; round 64; phase C; words only)
  - Why: three places say nothing plays the run or the pounce.
    The chasing cat plays the one and the cat that has won the
    other.
  - Files: `deskcat/sprites.py`.
  - Steps: as decided above.
  - Tests: none new. The full suite passes as it is.
  - Done when: the full suite passes; only the one file changed,
    and in it only words.
  - Done: above `POUNCE`: "and a cat that has won the dot's chase
    plays it once"; above "run" in the table: the chasing cat
    "plays this on a tick in which it ran, and idle on one in
    which it stood"; above "pounce" in the table: "when the
    chase's minute is over it plays this where it stands, once,
    like the land, and then sits". The words about the speeds are
    as they were. No test touched. Checked by the main agent: the
    three places read; the checksum of the file's code is the one
    taken before (c6bc5d416ad6f8ab); the suite run (1746).
  - Known and left, from the agent: above "pounce" the words "as
    all that moves in this table goes" at ten are loose, since
    "dragged" swings at five (the main agent's own words from
    round 62); in `cat.py`, in `_think`, "nothing is drawn for
    it" means no number is drawn and now reads as if no frame
    were (LZAw3 below).

- [x] **LZAw2. Laser dot: the words in `menu.py` made true** (done 2026-11-30, by agent `logic`; round 64; phase C; words only)
  - Why: two places say what a cat ignores "while it is held,
    falling or landing". A cat in the pounce of its win ignores
    it too.
  - Files: `deskcat/menu.py`.
  - Steps: as decided above.
  - Tests: none new. The full suite passes as it is.
  - Done when: the full suite passes; only the one file changed,
    and in it only words.
  - Done: in the words of `choose`: "a cat that is held, falls,
    lands or is in the pounce of its win is not sent"; at the
    Sleep entry: "Ignored by the cat itself while it is held,
    falling, landing or in the pounce of its win." The agent read
    the rest of the file and found nothing else behind. No test
    touched. Checked by the main agent: the two places read; the
    checksum of the file's code is the one taken before
    (3a8e8b29a3019170); the suite run (1746).

Round 64 ended 2026-11-30 with LZAw1 and LZAw2 done (1746 tests).
The words of `sprites.py` and `menu.py` say what the chasing cat
and the cat that has won show. No code changed in this round.

Not sent yet (in order; each is written out to be done cold right
before it goes out):
- **LZAw3.** Words only, two small places found in round 64: in
  `sprites.py` above "pounce" in the table "as all that moves in
  this table goes" (dragged swings at five); in `cat.py`, in
  `_think`, "nothing is drawn for it" (no number is drawn; a
  frame is). One file each if it goes to two agents.
- **LZD.** Phase D, the main agent, docs only: the lines for W3k
  (with S1n) and the spec's section 5 in full.
- Not an item yet: an error in a later step of the dot's timer
  goes into Tk; a test that every leg of the pounce is closed.
- After the laser dot, phase 2's order has furniture next; it
  needs its plan first, as the laser dot did.

### Round 65 (2026-11-30, chat `fun-shi-v2-next`): LZAw3

Asked by the owner: "LZAW 32, and only one ... not two agents for
this turn" (dictated; read as LZAw3). One item, for `logic`
alone; `platform` gets nothing in this round.

Looked at for its size first: two sentences in comments, one in
each of two files. With one agent only and no file shared with
anybody, that is one small thing and goes out whole (in round 64
the two files went to two agents because two were at work, not
for their size).

Decided for LZAw3 before it went out:
- Words only: comments. No line of code changes, no test
  changes, none is added.
- `deskcat/sprites.py`, above "pounce" in the table: "Ten a
  second, as all that moves in this table goes" is loose, since
  "dragged" swings at five. It says: ten a second, as the walk,
  the run, the fall and the land go.
- `deskcat/cat.py`, in `_think`, at the win: "The cat pounces
  where it stands, and nothing is drawn for it" meant that no
  random number is drawn, and reads now as if no frame were. It
  says: no random number is drawn for it.
- The other place in `cat.py` that says "drawn" (in `pick_up`,
  "picked up with nothing drawn") is read too and set right the
  same way if it means a number.
- Names of tests that say "nothing_is_drawn" stay: a name is
  code, and in the tests the generator is right there.
- Checked by the main agent with the checksum of each file's
  code, taken before the item went out: `sprites.py`
  c6bc5d416ad6f8ab, `cat.py` 0ce3c439d2966ad0.

- [x] **LZAw3. Laser dot: two loose places in words** (done 2026-11-30, by agent `logic`; round 65; phase C; words only)
  - Why: found in round 64's reading: one comment says more than
    is so, one can be read two ways since the pounce is drawn.
  - Files: `deskcat/sprites.py`, `deskcat/cat.py`.
  - Steps: as decided above.
  - Tests: none new. The full suite passes as it is.
  - Done when: the full suite passes; only the two files
    changed, and in them only comments.
  - Done: in `sprites.py` above "pounce": "Ten a second, as the
    walk, the run, the fall and the land go"; in `cat.py`, in
    `_think`: "and no random number is drawn for it"; in
    `pick_up`: "picked up with no random number drawn" (it meant
    a number too). The two other "drawn" in comments, both in
    `sprites.py`, mean the art and stay. No test touched. Checked
    by the main agent: the three places read; each file's code
    has the checksum taken before (c6bc5d416ad6f8ab,
    0ce3c439d2966ad0); the suite run (1746).

Round 65 ended 2026-11-30 with LZAw3 done (1746 tests). No code
changed. `platform` had no item in this round, on the owner's
word. Nothing is known to be behind in the words of the laser
dot's source.

Not sent yet (in order; each is written out to be done cold right
before it goes out):
- **LZD.** Phase D, the main agent, docs only: the lines for W3k
  (with S1n) and the spec's section 5 in full. To be sized first:
  the lines for W3k are collected from "For the owner's look" in
  the S1 and LZ items, which is one thing; the spec's section is
  another.
- Not an item yet: an error in a later step of the dot's timer
  goes into Tk; a test that every leg of the pounce is closed.
- After the laser dot, phase 2's order has furniture next; it
  needs its plan first, as the laser dot did (a reading-only
  report by `logic`, then the picks by the main agent).

### Round 66 (2026-11-30, chat `fun-shi-v2-next`): LZD1

Asked by the owner: "LCD" (dictated; read as LZD, the next in the
list above). The main agent's own item, docs only; no agent got
anything in this round.

Looked at for its size first: LZD is three things, and is cut:
- LZD1 (done in this round): the lines for W3k about "Start at
  login". This is S1n, which has stood in the lists since round
  45.
- LZD2 (not done): the lines for W3k about the laser dot, from
  "For the owner's look" in LZP1 to LZP6, LZ7b, LZA1a, LZA3a and
  LZA4b.
- LZD3 (not done): the spec's section 5 on the laser dot, in
  full.

- [x] **LZD1. Start at login: the lines for the owner's look on a PC** (done 2026-11-30, by the main agent; round 66; docs only; this is S1n)
  - Why: eight items of "Start at login" each left a thing only a
    PC can show, under "For the owner's look", and none of it
    stood in W3k, the one list the owner goes through.
  - Files: `TODO_CHECKLIST.md` (the item W3k).
  - Steps: each "For the owner's look" of S1a, S1b, S1c, S1d,
    S1g, S1i, S1l and S1m read again, and written into W3k as
    lines that say what to do and what to look for.
  - Tests: none; no code. The numbers in the lines were tried
    with the code first.
  - Done when: every one of the eight is in a line of W3k, or it
    is said here why not.
  - Done: W3k has lines 34 to 41 (it had 33): the entry and its
    place for the tick (S1i, S1m); on and off against Task
    Manager (S1b, S1d, S1l, S1m); a login with the tick set
    (S1c, S1g); a cat switched off in Task Manager (S1a, S1b,
    S1d, S1l); a `%` in the folder's name (S1c); a mapped drive
    (S1c, S1g); a long path (S1b); a moved folder. The sum for
    line 40 was done with `login_command(folder)`: a folder path
    of 107 characters gives a command of 259 and is taken, 108
    gives none, so the entry is grey from 108 on. Line 41 is not
    from an item: `starts_at_login()` says of the value "What the
    text says is not looked at", so a moved cat shows a tick for
    a command that names the old place.
  - Left out, and why: "whether a greyed-out switch shows its
    tick" (S1i). With the real switch it cannot be seen: the
    entry is grey only when the cat does not start at login and
    has no good command, and then it has no tick.

Round 66 ended 2026-11-30 with LZD1 done (1746 tests, no code
changed). W3k has 41 lines.

Not done yet (in order):
- **LZD2.** The lines for W3k about the laser dot (the main
  agent, docs only). About 18 notes to read; to be looked at for
  its size again before it is begun.
- **LZD3.** The spec's section 5 on the laser dot, in full (the
  main agent, docs only).
- Not an item yet: an error in a later step of the dot's timer
  goes into Tk; a test that every leg of the pounce is closed; a
  moved cat shows a tick for the old place (W3k line 41).
- After the laser dot, phase 2's order has furniture next; it
  needs its plan first, as the laser dot did (a reading-only
  report by `logic`, then the picks by the main agent).

### Round 67 (2026-12-01, chat `fun-shi-v2-lab`): LZD2a, FU0

Asked by the owner: "LZD 2 and the furniture plan for Logic". LZD2
is the main agent's own item, docs only; the furniture's plan
goes to `logic`. `platform` got nothing in this round. Both were
looked at for their size first, and both are cut.

LZD2 is 18 notes "For the owner's look" in the laser dot's items,
too many for one go. Cut in three by what is looked at:
- LZD2a (done in this round): the dot by itself, from LZP1,
  LZP2a, LZP2b and LZP2c (4 notes).
- LZD2b (not done): the dot that follows and the cat that runs to
  it, from LZP3a, LZP3b, LZP3d, LZP4a, LZP5a and LZP5b (6 notes).
- LZD2c (not done): the menu's choice, the time away, and the run
  and the pounce as they look, from LZ7b, LZP5c, LZA1a, LZP6,
  LZA3a and LZA4b (6 notes; the two halves of LZP6's and LZA1a's
  may be one line each).

The furniture's plan is cut as the laser dot's was:
- FU0 (sent in this round): a reading-only report by `logic`.
- FU-plan (not done; the main agent, docs only): the picks made
  and the items written, after the report.

- [x] **LZD2a. Laser dot: the lines for the owner's look, the dot by itself** (done 2026-12-01, by the main agent; round 67; docs only; first part of LZD2)
  - Why: four items of the dot's window each left a thing only a
    PC can show, under "For the owner's look", and none of it
    stood in W3k, the one list the owner goes through.
  - Files: `TODO_CHECKLIST.md` (the item W3k).
  - Steps: each "For the owner's look" of LZP1, LZP2a, LZP2b and
    LZP2c read again, held against the code as it is now
    (`deskcat/windows/dot.py`, `pointer()` in
    `deskcat/windows/window.py`, `Cat._run_toward`), and written
    into W3k as lines that say what to do and what to look for.
  - Tests: none; no code.
  - Done when: every one of the four is in a line of W3k, or it
    is said here why not.
  - Done: W3k has lines 42 to 45 (it had 41): the disc's shape,
    rim, size and red (LZP2a); typing, in front of the cat or
    behind it, taskbar and Alt-Tab (LZP2b); the screen's top-left
    corner and a click at the tip (LZP2c); a second screen and a
    scaled display (LZP1). What the cat should do with the
    pointer on another screen is from the code: a place beyond an
    edge is chased to that edge (`_run_toward`), and a pointer
    that Tk calls "not on this screen" leaves the cat standing
    for that tick.
  - Left out, and why: "whether a place given while hidden is
    kept" (LZP2c). By itself it cannot be seen: the app starts
    the dot and then shows it, so what one would see is a flash
    at an old place as the dot comes out, which is LZP5b's note
    and goes into LZD2b's line.
  - Seen on the way, not changed: the words of `pointer()` and
    `pointer_x()` in `deskcat/windows/window.py` still say "Only
    pointer_x() calls it yet" and "Nothing calls it yet"; the app
    has handed `pointer_x` to the loop since LZP4b. Words only;
    listed below as LZPw.

- [x] **FU0. Furniture: what is there and what is missing** (done 2026-12-01, by agent `logic`; round 67; first part of the furniture's plan; reading only)
  - Why: the spec has three lines on it. Section 5: "a bed, a
    cardboard box and a scratching post, added from the menu and
    dragged to where they should stand. Each can be put away
    again." Section 4: the cat "sleeps in the bed, hides in the
    box and pops out, scratches the post after a nap". Section
    10: the save file holds "where the furniture stands". None
    of it is drawn or built. A plan needs the facts first, as the
    laser dot's did (LZ0).
  - Files: none changed. Read: `CAT_COMPANION.md`,
    `deskcat/sprites.py`, `animation.py`, `brain.py`, `cat.py`,
    `world.py`, `hand.py`, `menu.py`, `loop.py`, `driver.py`,
    `store.py`, and, for what a second thing on screen costs,
    `deskcat/windows/dot.py`, `window.py`, `menu.py`, `app.py`.
  - Steps: report what exists that furniture can stand on, what
    is missing (art, a thing in the world with a place, a window
    for each piece and its drag, menu entries, what is saved,
    what the cat does with each piece), the decisions to make
    with a pick for each, the smallest first slice that can be
    seen (one piece), and a list of small items in order, each
    with its files and tests, marked `logic` or `platform`.
    Windows only; nothing for macOS.
  - Tests: none; the suite is run once at the end and passes.
  - Done when: the report is in; no file changed; the suite still
    passes.
  - Done: the report is in, written down below as it came. No
    file changed by the agent (Git shows the same three files as
    before it began); the suite passes (1746).

What `logic` reported for the furniture (FU0, 2026-12-01). The
picks are the agent's proposals; they are made, or changed, when
the plan is written (FU-plan, the main agent, docs only). Which
existing tests an item moves is believed from reading; nothing
was tried.

There is:
- Art (`sprites.py`): 32x32 text grids shown at 2x (64 px), one
  palette `ORANGE_TABBY`, alpha 0 or 255 only. `ANIMATIONS` has 9
  entries; the sprite tests walk `ANIMATIONS` only and hold every
  letter to `ORANGE_TABBY`.
- World: `World(bounds, x, y)`; the ground is y = 0 and x is the
  left corner. It clamps, and has `move_to`, `set_bounds`, `fall`
  and `walk_toward`. Nothing in it is cat-only.
- Sleep: the brain draws idle, wander or sleep by weight. `nap()`
  is one `uniform(60, 300)` draw; the cat sleeps where it stands.
  `chase()` is the model of a state forced from outside. A nap
  that ends by itself goes to a draw by weight.
- Drag: `Hand` calls only `pick_up()`, `drag_to()`, `drop()`,
  `poke()`, `x` and `y`. Anything with those six can be dragged
  by it unchanged.
- Menu: five fixed entries. "Laser dot" (ticked, only when
  `loop.can_chase`) and "Start at login" are the pattern for a
  ticked entry that comes and goes.
- Ticks: 10 a second, 1 asleep; a hidden cat gets none. The loop
  pushes the frame and the place on every tick.
- Save: `load` reads each key alone. A missing or bad key falls
  back; an unknown key is ignored and is gone after the next
  save. `traits` is left out of the file when there is none.
- A second window (`dot.py`, `app.py`): a `Toplevel` on the cat's
  root, made hidden before the loop. The app shows and hides it
  on a change, and `watch()` hides it with the cat.
- To be used again in `window.py`: `_colour_rows`, `_is_clear`,
  `_pointer`, `_work_area`.

Missing:
- Art for the bed, the box and the post, and colours for them.
- Cat art for scratching (4 frames in the spec), for sitting in
  the box and for popping out.
- A piece in the logic: name, place, standing or put away.
- A way for the loop to tell the window layer about a piece.
- A window for each piece, and its mouse.
- Menu entries, and the key `furniture` in the save file.
- Brain states: walk to the bed, scratch, hide.
- Rules for a piece taken while the cat uses it, and for a
  screen that changes.
- Hiding the pieces with the cat.
- Which window is in front.

Proposed picks (16):
1. The bed first: it needs no new cat art (the sleep frames).
   Then the post; the box last (a new weight, joined art).
2. Pieces are plain data in the logic (name, x, standing); the
   window layer draws. The loop pushes a piece only when it
   changes, never on each tick, to keep the CPU down.
3. The ground only. A dragged piece follows the pointer; let go,
   it is on the ground at once, with no fall. The same 32x32
   grid, so the cat's bounds are its bounds.
4. Saved as `"furniture": {"bed": 412.0}`, left out when nothing
   stands, as `traits` is. `State.furniture` is the last field,
   with a default, so the test of the exact dict and the
   `State(...)` tests by position stand.
5. No random draw for adding or placing. A new piece stands one
   cat's width right of the cat, or left of it at the right
   edge. A cat without pieces draws exactly as today.
6. One of each, named `bed`, `box`, `post`.
7. One ticked menu entry for each piece, after "Laser dot", only
   for a loop that was handed `pieces`. No submenu: the Windows
   menu is flat.
8. A palette of its own for furniture, capital letters, in a
   table `PIECES` apart from `ANIMATIONS`, so no sprite test
   moves.
9. The cat's window is always in front. "In the bed" is the sleep
   frames at the bed's x; the bed has a high back rim that shows
   behind the cat.
10. A sleep drawn while a bed is out: walk to it (`TO_BED`, no
    draw), then `nap()`. Sleep from the menu stays at once, where
    the cat stands.
11. A piece picked up or put away under a cat that uses it or is
    on its way to it: the cat stands idle.
12. A held, falling, landing or chasing cat takes no notice of
    furniture. Pieces hide and come back with a hidden cat.
13. A click or a right click on a piece does nothing; putting
    away is in the cat's menu.
14. Three windows for pieces made at the start, hidden, with no
    timer, as the dot is.
15. Places are saved with the next save (the minute, or quit);
    no save of their own.
16. The post: after a nap that ended by itself, a fixed
    `SCRATCH_SECONDS = 4.0`. The box: a weight only while a box
    stands, times `0.5 + shy`.

The smallest slice that can be seen: "Bed" in the menu puts a bed
beside the cat, and choosing it again takes it away (FU1 to FU5
and FUP1 to FUP6 below). No drag, no save and no cat in it yet.

Proposed items, in order (each one source file and one test
file; moves no existing test unless said):
- A. A bed that is seen.
  - FU1 (`logic`): palette `FURNITURE`, `BED`, table `PIECES`
    (`sprites.py`, `test_sprites.py`). Needs nothing.
  - FU2 (`logic`): `Piece(name, bounds)` with `place(x)`,
    `put_away()`, `x`, `standing`, clamped (new `furniture.py`,
    new `test_furniture.py`). Needs nothing.
  - FU3 (`logic`): `Loop(..., pieces=None)`, `can_furnish`,
    `standing(name)` (`loop.py`, `test_loop.py`). Needs FU2.
  - FU4 (`logic`): `Loop.furnish(name, on)` places beside the cat
    or puts away, and tells `pieces.show(name, rgba, x)` or
    `pieces.hide(name)`. Needs FU1, FU3.
  - FU5 (`logic`): the entry "Bed" (`menu.py`, `test_menu.py`).
    Needs FU4.
  - FUP1 (`platform`): `PieceWindow(root)` as made, hidden (new
    `windows/piece.py`, new `test_windows_piece.py`). Needs
    nothing.
  - FUP2 (`platform`): its `show_frame`.
  - FUP3 (`platform`): its `move_to`.
  - FUP4 (`platform`): its `show` and `hide`.
  - FUP5 (`platform`): `Pieces(root)`, what the loop is handed.
    Needs FUP1 to FUP4.
  - FUP6 (`platform`): `app.py` makes it and hands it in. Needs
    FU5, FUP5. Expected to move in `test_windows_app.py`:
    `WITH_SWITCH` (with it the "seven entries" test and the "menu
    that cannot open" test), the "loop gets the window ..." test,
    and "the app makes one dot ...", which counts exactly one
    `Toplevel`. A try first.
- B. It stays.
  - FU6 (`logic`): `State.furniture` and `load` (`store.py`,
    `test_store.py`).
  - FU7 (`logic`): `save` writes the key.
  - FU8 (`logic`): `Loop.start` brings the pieces back and shows
    them. Needs FU4, FU6.
  - FU9 (`logic`): `Loop._save` takes the places. Needs FU7.
- C. Drag.
  - FU10 (`logic`): `Piece.pick_up`, `drag_to`, `drop`, `poke`,
    `y` (`furniture.py`).
  - FU11 (`logic`): `Loop.piece(name)` and the push of a moved
    piece.
  - FUP7 (`platform`): `PieceWindow.set_hand`, clear pixels left
    out.
  - FUP8 (`platform`): `app.py` joins a `Hand` for each piece,
    wrapped by `own`.
  - FU12 (`logic`): `screen_changed` brings pieces inside.
  - FUP9 (`platform`): `watch()` hides and shows pieces with the
    cat.
- D. The cat sleeps in it.
  - FU13 (`logic`): `Brain.TO_BED`, `tick(..., bed_x=None)`
    (`brain.py`).
  - FU14 (`logic`): the cat walks there and naps on arrival
    (`cat.py`).
  - FU15 (`logic`): a bed taken from under the cat stands it up.
  - FUP10 (`platform`): the cat's window in front.
  - The lines for W3k (the main agent).
- E. The post, F. the box: the same steps each (art, brain state,
  cat, scratch or box frames, menu entry), to be cut when
  reached. The box's joined frames need the palettes merged in
  `Loop.refresh`.

Risks the agent named: believed, from memory: which of two
topmost Tk windows is in front; that a `Toplevel` has no taskbar
button; that clicks pass through clear pixels. Only the eye can
tell: whether a cat over a bed reads as "in" it; the sizes and
the colours.

Round 67 ended 2026-12-01 with LZD2a and FU0 done (1746 tests, no
code changed). W3k has 45 lines. 157 boxes ticked, 8 open.

Not done yet (in order):
- **FU-plan.** The furniture's plan (the main agent, docs only):
  the 16 picks made or changed, and the first items written to
  be done cold. To be looked at for its size first (the picks are
  one thing, the items another). No FU or FUP item goes out
  before it.
- **LZD2b.** The lines for W3k about the dot that follows and
  the cat that runs to it, from LZP3a, LZP3b, LZP3d, LZP4a,
  LZP5a and LZP5b (the main agent, docs only). With it LZP2c's
  "a place given while hidden".
- **LZD2c.** The lines for W3k from LZ7b, LZP5c, LZA1a, LZP6,
  LZA3a and LZA4b (the main agent, docs only).
- **LZD3.** The spec's section 5 on the laser dot, in full (the
  main agent, docs only).
- **LZPw.** Words only, ready for `platform` now:
  `deskcat/windows/window.py`, the docstrings of `pointer()`
  ("Only pointer_x() calls it yet") and `pointer_x()` ("Nothing
  calls it yet") are behind the code since LZP4b. No code
  changes; checked by a checksum of the file without its words.
- **LZAt.** Tests only, ready for `logic` now: a test in
  `tests/test_sprites.py` that every leg of the pounce's five
  frames is closed (no gap in the outline), as is held for the
  run. To be looked at first for what "closed" is held by for the
  run.
- Not an item yet: an error in a later step of the dot's timer
  goes into Tk; a moved cat shows a tick for the old place (W3k
  line 41).

### Round 68 (2026-12-01, chat `fun-shi-v2-lab`): FU-plan, LZPw

Asked by the owner: "lodge furniture's plan pics with LZPW for
platform" (dictated; read as: the furniture's plan, its picks,
by the main agent, and LZPw to `platform`). `logic` got nothing
in this round.

FU-plan looked at for its size first: the picks are made here,
all at once (they hang on each other). The items are not written
out here: each is written to be done cold right before it goes
out, as the laser dot's were, so the plan is the picks and the
order of the phases.

- [x] **FU-plan. Furniture: the plan** (done 2026-12-01, by the main agent; round 68; docs only; second part of the furniture's plan)
  - Why: FU0 brought 16 proposed picks and a list of items; none
    of it holds until the picks are made. Design is the main
    agent's to decide (`../PREFERENCES.md` section 7).
  - Files: `TODO_CHECKLIST.md` (this round).
  - Steps: each pick of FU0 held against the code (`store.py`
    `State`, `Loop.__init__`, `Menu._without_switch`,
    `ORANGE_TABBY`, `Brain.nap`, the two `-topmost` windows) and
    taken, changed or put off, with its reason.
  - Tests: none; no code.
  - Done when: every pick is decided or put off with a reason,
    and the order of the phases is fixed.
  - Done: below.

The furniture's plan (2026-12-01). Windows only.

Picks, by FU0's numbers:
1. Taken: the bed first, then the post, the box last. The bed
   needs no new cat art.
2. Taken: a piece is plain data in the logic (name, x, standing);
   the window layer draws. The loop tells the window layer of a
   piece only when it changes, never on each tick.
3. Taken: the ground only. A piece that is let go stands on the
   ground at once, with no fall. A piece is drawn on the cat's
   own 32x32 grid, so the cat's bounds are a piece's bounds.
4. Changed in one point: saved as `"furniture": {"bed": 412.0}`,
   the key left out when nothing stands. `State.furniture` is
   the last field and is a dict that is empty by default (a
   fresh one for each State), not None: every reader then asks
   the same thing, and two States with nothing standing are
   equal, so the tests that compare a whole State stand.
5. Taken: no random number for adding or placing. A new piece
   stands one cat's width right of the cat, or left of it when
   that would be past the right edge. A cat with no piece out
   draws exactly as today; a test holds that.
6. Taken: one of each. Keys `bed`, `box`, `post`; titles "Bed",
   "Box", "Scratching post".
7. Taken: one ticked entry for each piece, after "Laser dot" and
   before "Name...", only for a loop that was handed pieces; no
   submenu. An entry is there for a piece only once that piece
   is in the table of pick 8, so the menu grows piece by piece.
8. Taken: a palette of its own, `FURNITURE`, with capital
   letters (the cat's `ORANGE_TABBY` has only small ones: k, o,
   d, w, e, p), and a table `PIECES` apart from `ANIMATIONS`, so
   no sprite test moves.
9. Taken, with its risk named: pieces stay on top of other
   windows as the cat does (a bed behind the browser would be
   lost), and the cat's window is to be in front of the pieces.
   Which of two topmost Tk windows is in front is from memory
   only, so the item that sets it (FUP10) brings a line for W3k.
   "In the bed" is the sleep frames at the bed's x, over a bed
   with a high back rim.
10. Taken: a sleep that is drawn while a bed stands is a walk to
    the bed first (`TO_BED`, no draw), and the nap, with its one
    draw, begins on arrival. Sleep from the menu stays at once,
    where the cat stands. With no bed standing the draw is made
    when it is made today.
11. Taken: a piece picked up or put away under a cat that uses
    it or is on its way to it leaves the cat standing idle.
12. Taken: a held, falling, landing or chasing cat takes no
    notice of furniture. Pieces go away and come back with a cat
    that is hidden (full screen, a locked screen).
13. Taken: a click or a right click on a piece does nothing;
    putting away is in the cat's menu.
14. Changed in its wording: one window for each piece in the
    table, made at the start, hidden, with no timer, as the dot
    is. With only the bed in the table that is one window.
15. Taken: a piece's place goes into the file with the next save
    (the minute, or quit); no save of its own.
16. Put off: the post's seconds and the box's weight are decided
    when the post and the box are reached. Nothing of the bed
    hangs on them.

Phases, in order (the items are FU0's, written to be done cold
right before each goes out, and cut again then if they are a
little too big):
- A. A bed that is seen: FU1 to FU5 (`logic`), FUP1 to FUP6
  (`platform`). FU1 names two things (the bed drawn, and the
  table) and is cut when it goes out, as the run's frames were.
  FUP6 gets a try first.
- B. It stays: FU6 to FU9 (`logic`).
- C. Drag: FU10 to FU12 (`logic`), FUP7 to FUP9 (`platform`).
- D. The cat sleeps in it: FU13 to FU15 (`logic`), FUP10
  (`platform`), the lines for W3k (the main agent), the spec's
  lines on furniture (the main agent).
- E. The post, F. the box: cut when reached.
The first items that need nothing before them: FU1 (its first
part, the bed drawn) and FU2 for `logic`, FUP1 for `platform`.

- [x] **LZPw. Windows: the words of `pointer_x()` made true** (done 2026-12-01, by agent `platform`; round 68; words only)
  - Why: the docstring of `pointer_x()` in
    `deskcat/windows/window.py` ends "Nothing calls it yet, and
    it has not run on a Windows PC." Since LZP4b the app,
    `deskcat/windows/app.py`, hands it to the loop
    (`functools.partial(pointer_x, window)`), and the loop asks
    it on each tick of a chase. Words that are behind the code
    mislead the next reader.
  - Files: `deskcat/windows/window.py` (that docstring only).
  - Steps: say who calls it now, in the file's own plain way of
    writing; keep "it has not run on a Windows PC". The docstring
    of `pointer()` just above ("Only pointer_x() calls it yet")
    is read too: it is still so (round 67's note called it stale,
    which was wrong), and it changes only if "yet" misleads.
    No code changes and no test.
  - Tests: none new; the full suite still passes (1746).
  - Done when: the words are true; the file's code is the same
    (the main agent's checksum of the file without its
    docstrings, taken before: a7f320d90a73b3d1).
  - Done: the one sentence now reads "The app hands it to the
    loop, which calls it once on each tick of a cat that chases,
    and it has not run on a Windows PC." `pointer()`'s words
    were left: `pointer_x()` is still its only caller. Checked
    by the main agent: the diff is that sentence alone, the
    file's code has the checksum taken before
    (a7f320d90a73b3d1), the suite run (1746). The agent found no
    other words behind the code in the heads of `window.py`,
    `app.py` and `dot.py`.

Round 68 ended 2026-12-01 with FU-plan and LZPw done (1746 tests,
no code changed). The furniture's plan stands: 15 picks decided,
one put off, phases A to D in order. 159 boxes ticked, 8 open.
The agent `platform` was started in this chat in this round.

Not done yet (in order; each FU and FUP item is written out to be
done cold right before it goes out):
- **FU1.** The bed drawn (`logic`; `sprites.py`,
  `test_sprites.py`; needs nothing). Two things, to be cut when
  it goes out: FU1a the palette `FURNITURE` and the grid `BED`,
  FU1b the table `PIECES`.
- **FUP1.** `PieceWindow(root)` as made, hidden (`platform`; new
  `deskcat/windows/piece.py`, new `tests/test_windows_piece.py`;
  needs nothing). To be looked at for its size first; the dot's
  `__init__` and its test of the order of calls are the model.
- **FU2.** `Piece(name, bounds)` (`logic`; new
  `deskcat/furniture.py`, new `tests/test_furniture.py`; needs
  nothing). Names four things; to be cut.
- **LZAt.** Tests only, `logic`: every leg of the pounce's five
  frames is closed, as
  `test_every_leg_of_the_run_is_closed_by_its_outline_and_joins_the_belly`
  holds for the run.
- **LZD2b**, **LZD2c**, **LZD3.** The main agent, docs only (see
  round 67).
- Not an item yet: an error in a later step of the dot's timer
  goes into Tk; a moved cat shows a tick for the old place (W3k
  line 41).

### Round 69 (2026-12-01, chat `fun-shi-v2-lab`): FU1a, FUP1

Asked by the owner: "FU1 for Logic and FUP1 for Platform". One
item each, side by side: they share no file. Both were looked at
for their size first.
- FU1 names two things and is cut: FU1a (sent in this round) the
  palette and the bed drawn; FU1b (not sent) the table `PIECES`.
- FUP1 goes out whole: one `__init__` and a new test file, the
  size LZP2a had.

Decided before they went out (the main agent):
- The bed on the cat's 32x32 grid, held against the sleep frames:
  a sleeping cat fills columns 1 to 28 and rows 18 to 31, down to
  the bottom row. With the cat's window in front (pick 9), a bed
  on the same grid shows only where the cat is clear. So the bed
  is as wide as the grid, low at the front, and has a back rim
  that rises above the sleeping cat's back and ears. The grid
  stays 32x32 (pick 3): one size for every window is worth more
  than a wider bed. Whether it reads as "in the bed" only the
  eye can tell; a line for W3k when the cat sleeps in it.
- The bed looks the same from both sides (it is its own mirror):
  a piece has no way it faces.
- No colour of the furniture is one of the cat's: the cat is to
  stand out against it. None is (255, 0, 255), which the Windows
  window takes as see-through and refuses.
- A piece's window is as large as the cat's (`SIZE * SCALE`,
  taken from `deskcat/windows/window.py` as the dot takes the
  key colour), stays on top, and holds a `Label` as the cat's
  window does, since a piece is a picture as the cat is (the
  dot's `Canvas` is for a drawn circle). `PieceWindow(root)`
  takes the root and nothing else.

- [x] **FU1a. Furniture: the palette and the bed drawn** (done 2026-12-01, by agent `logic`; round 69; phase A; first part of FU1)
  - Why: the first piece of furniture is the bed (the plan's
    pick 1), and nothing of it is drawn. Furniture gets a palette
    of its own with capital letters (pick 8), so that no test of
    the cat's art moves.
  - Files: `deskcat/sprites.py`, `tests/test_sprites.py`.
  - Steps: `FURNITURE`, a palette as `ORANGE_TABBY` is one:
    `CLEAR` clear, every other key one capital letter, three to
    five solid colours (an outline and at least two fills),
    alpha 0 or 255 only. `BED`, one grid of 32 rows of 32
    characters, after the cat's art and before `Animation`: on
    the bottom row, its top 12 rows clear, its own mirror, and
    drawn so that it shows round a sleeping cat laid over it
    (above the cat's back and at both edges of the grid). In no
    table, used by nothing; `ANIMATIONS` is not touched.
  - Tests (new, in `tests/test_sprites.py`; no existing test is
    expected to move): the palette's shape; no letter shared
    with `ORANGE_TABBY` but `CLEAR`; no solid colour shared with
    the cat's, and none (255, 0, 255); the bed is 32 by 32 and
    every character is in `FURNITURE`; `to_rgba(BED, FURNITURE)`
    is 4096 bytes; bottom row touched, top 12 rows clear;
    `mirror(BED) == BED`; under each of the four `SLEEP` frames
    at least 40 pixels of the bed are not covered, some of them
    above row 18 and some in column 0 and in column 31; the
    table `ANIMATIONS` holds no frame with a capital letter.
    Each new test is seen to fail once with its rule broken.
  - Done when: the suite passes with the new tests; nothing but
    the two files changed.
  - Done: `FURNITURE` has four solid colours, a blue-grey bed
    against the orange cat: `K` outline (38, 48, 82), `B` rim
    (92, 122, 172), `S` the rim's shaded band (62, 88, 138),
    `C` cushion (204, 218, 238). `BED` stands after `POUNCE`:
    rows 12 to 31, as wide as the grid; a back rim (rows 12 to
    17), a cushion (rows 19 to 24), a front rim (rows 25 to
    31). Under the four sleep frames 257 to 281 of its pixels
    show. 8 new test functions (11 cases); no existing test
    moved; `FRAMES` and `ANIMATIONS` untouched. The agent broke
    each rule once (17 breaks) and saw its test fail. Checked
    by the main agent: the diff read; one break of its own (a
    lopsided row fails the mirror test); the suite (1770).
  - For the owner's look (W3k, when the bed can be seen): the
    bed is 20 rows high beside a cat of 28; whether its size,
    its blue and its shape read as a bed, and whether the
    sleep's "zzz" in the stripe colour shows on the rim.

- [x] **FUP1. Windows: a piece's window is made** (done 2026-12-01, by agent `platform`; round 69; phase A; never run on Windows)
  - Why: a piece of furniture is seen in a small window of its
    own, as the laser dot is (the plan's picks 2, 9 and 14).
    Nothing of that window exists.
  - Files: new `deskcat/windows/piece.py`, new
    `tests/test_windows_piece.py`.
  - Steps: class `PieceWindow(root)`. `__init__` only, in this
    order: `tkinter.Toplevel(root)`; `withdraw()` first of all;
    `overrideredirect(True)`; `attributes("-topmost", True)`;
    `attributes("-transparentcolor", KEY_COLOUR)`;
    `configure(bg=KEY_COLOUR)`; `geometry("64x64")` (the side is
    `SIZE * SCALE`, both taken from `deskcat.windows.window`);
    a `tkinter.Label` in that window with `bg=KEY_COLOUR, bd=0,
    highlightthickness=0, padx=0, pady=0`; `pack(fill="both",
    expand=True)`. Nothing is bound, no picture, no place, no
    timer, nothing shown; the root is asked nothing. The app
    does not make one yet.
  - Tests (new file, on the model of `tests/test_windows_dot.py`:
    `loaded_window()` with `add_dot_fakes` for the fake
    `Toplevel`): no other test sees the fake; the window hangs
    on the very root handed in and no second Tk is made;
    `withdraw` is the first thing asked; borderless, on top,
    see-through in the cat's key colour; as large as the cat's
    window; the label is in the piece's window, fills it, has no
    border; the order of all the calls; nothing shown, bound or
    timed, no main loop; the root asked nothing; the exact list
    of Tk's names against the real tkinter. Each new test is
    seen to fail once with its rule broken.
  - Done when: the suite passes with the new tests; nothing but
    the two new files changed.
  - Done: `PieceWindow(root)` makes its window with the nine
    calls in that order and keeps `_window` and `_label`. 11
    new test functions (13 cases) in the new test file, with
    `loaded_piece(**changed)` on the model of `loaded_dot()`;
    the side is held to follow `SIZE * SCALE`. No existing
    file changed. The agent broke each rule once (27 breaks)
    and saw its test fail. Checked by the main agent: both
    files read; one break of its own (no `-topmost` fails two
    tests); the suite (1770).
  - For the owner's look (W3k, when the app makes one): whether
    a label with no picture, all key colour, is seen through.

Round 69 ended 2026-12-01 with FU1a and FUP1 done (1770 tests).
The bed is drawn and a piece's window can be made; nothing uses
either. 161 boxes ticked, 8 open.

Not sent yet (in order; each is written out to be done cold right
before it goes out):
- **FU1b.** The table `PIECES` in `sprites.py`: `"bed"` to its
  grid, apart from `ANIMATIONS` (`logic`; `sprites.py`,
  `test_sprites.py`; needs FU1a). To decide first: what the
  table holds for a piece (the grid alone, or the grid with its
  palette).
- **FUP2.** `PieceWindow.show_frame(rgba)`: the picture into the
  label, as the cat's window does it (`platform`; `piece.py`,
  `test_windows_piece.py`; needs FUP1). To be looked at for its
  size first: `_colour_rows` of `window.py` is used again, and
  the Tk-names test gets `PhotoImage`, `put`, `zoom`.
- **FU2.** `Piece(name, bounds)` (`logic`; new
  `deskcat/furniture.py`, new `tests/test_furniture.py`). Names
  four things; to be cut.
- **FUP3**, **FUP4**, then the rest of phase A (see round 68).
- **LZAt**, **LZD2b**, **LZD2c**, **LZD3** (see round 68).
- Not an item yet: an error in a later step of the dot's timer
  goes into Tk; a moved cat shows a tick for the old place (W3k
  line 41).

### Round 70 (2026-12-01, chat `fun-shi-v2-lab`): FU1b

Asked by the owner: "FU1B pieces table for logic and just do one,
this one". One agent only in this round: `logic`; `platform` got
nothing. Looked at for its size: one name and its tests; it goes
out whole.

Decided before it went out (the main agent): the table holds the
grid alone, `PIECES = {"bed": BED}`. Every piece is drawn in the
one palette `FURNITURE` (the plan's pick 8), so a palette beside
each grid would say the same thing three times; the picture of a
piece is `to_rgba(PIECES[name], FURNITURE)`. The keys are the
plan's names (pick 6), and a piece stands in the table only once
it is drawn, so the table grows piece by piece and the menu with
it (pick 7). If the box's joined frames need more than one grid,
that is decided when the box is reached.

- [x] **FU1b. Furniture: the bed stands in the table of pieces** (done 2026-12-01, by agent `logic`; round 70; phase A; second part of FU1)
  - Why: the loop and the menu are to learn which pieces there
    are, and what each looks like, from one place, as the
    animations are learnt from `ANIMATIONS`. The bed is drawn
    (FU1a) and stands in no table.
  - Files: `deskcat/sprites.py`, `tests/test_sprites.py`.
  - Steps: `PIECES = {"bed": BED}` right after `BED`, apart from
    `ANIMATIONS`, which is not touched. The words above
    `FURNITURE` and `BED` that say nothing uses them are made
    true. Nothing reads the table yet.
  - Tests (new, in `tests/test_sprites.py`; no existing test is
    expected to move): the table holds exactly "bed", and its
    grid is `BED` itself; for every piece in the table: a name
    of small letters only, 32 by 32, every character in
    `FURNITURE`, `to_rgba` gives 4096 bytes, something on the
    bottom row (it stands on the ground); no name of a piece is
    the name of an animation. Each new test is seen to fail once
    with its rule broken.
  - Done when: the suite passes with the new tests; nothing but
    the two files changed.
  - Done: `PIECES = {"bed": BED}` stands right after `BED`, with
    its words; the words above `FURNITURE` and `BED` name the
    table. Three new test functions; no existing test moved; the
    grid, the palette and `ANIMATIONS` are as they were. The
    agent broke each rule once (ten breaks) and saw its test
    fail. Checked by the main agent: the lines read; one break
    of its own (a second piece called "walk" fails the table's
    test and the names' test); the suite (1773).

Round 70 ended 2026-12-01 with FU1b done (1773 tests). FU1 is
whole: the bed is drawn and stands in the table of pieces.
Nothing reads the table. 162 boxes ticked, 8 open.

Not sent yet (in order; each is written out to be done cold right
before it goes out):
- **FUP2.** `PieceWindow.show_frame(rgba)`: the picture into the
  label, as the cat's window does it (`platform`; `piece.py`,
  `test_windows_piece.py`; needs FUP1). To be looked at for its
  size first: `_colour_rows` of `window.py` is used again, and
  the Tk-names test gets `PhotoImage`, `put`, `zoom`.
- **FU2.** `Piece(name, bounds)` (`logic`; new
  `deskcat/furniture.py`, new `tests/test_furniture.py`; needs
  nothing). Names four things (`place(x)`, `put_away()`, `x`,
  `standing`); to be cut, the first part being a piece that is
  made put away and can be placed.
- **FUP3**, **FUP4**, then the rest of phase A (see round 68).
- **LZAt**, **LZD2b**, **LZD2c**, **LZD3** (see round 68).
- Not an item yet: an error in a later step of the dot's timer
  goes into Tk; a moved cat shows a tick for the old place (W3k
  line 41).

### Round 71 (2026-12-01, chat `fun-shi-v2-lab`): FU2a

Asked by the owner: "a few two-pieces in the logic for Logic 1 and
... just do one agent again" (dictated; read as FU2, a piece in
the logic, for `logic`, and one agent only). `platform` got
nothing in this round.

FU2 names four things and is cut:
- FU2a (sent in this round): a piece is made put away and can be
  placed (`name`, `standing`, `x`, `place(x)`).
- FU2b (not sent): `put_away()`.
- FU2c (not sent): a name that is no piece in `PIECES` is
  refused.

Decided before it went out (the main agent):
- `Piece(name, x_range)` and not `Piece(name, bounds)`: a piece
  stands on the ground only (the plan's pick 3), so the top of
  the bounds is nothing to it. `x_range` is `(left, right)`,
  what `World.x_range` gives: a piece is drawn on the cat's grid
  and may stand where the cat may stand.
- A piece that is put away has no place: `x` is None, and
  `standing` is False. Placing it gives it one. Nothing is
  remembered of where it stood before (a piece taken out again
  stands beside the cat, pick 5, which is the loop's to say).
- A place outside the range is the nearest edge, as a cat's is;
  a place that is no finite number is refused and leaves the
  piece as it was. The rule for a number is the world's, written
  again in `furniture.py`: the world's is a private name.
- No random number, no clock, no window: plain data.

- [x] **FU2a. Furniture: a piece that is put away and can be placed** (done 2026-12-01, by agent `logic`; round 71; phase A; first part of FU2)
  - Why: the logic is to know each piece as plain data (the
    plan's pick 2): a name, a place on the ground, standing or
    put away. Nothing of that exists.
  - Files: new `deskcat/furniture.py`, new
    `tests/test_furniture.py`.
  - Steps: class `Piece(name, x_range)`. The name is kept as it
    is given. `x_range` is `(left, right)`, two finite numbers
    with left <= right, else ValueError. Read-only `name`,
    `standing` (False when made), `x` (None when made).
    `place(x)`: a finite number, else ValueError and nothing
    changes; brought inside the range; the piece stands and `x`
    is that place as a float. Placing a standing piece moves it.
    Nothing calls any of it yet.
  - Tests (new file; no existing test is expected to move): a
    new piece is put away, with no place and its name; a placed
    piece stands at the place, a float; a place outside the
    range is the nearest edge, on both sides; a range one point
    wide is fine; placing again moves it; a place that is no
    finite number (nan, both infinities, a text, None, True) is
    refused and the piece is as it was, put away or standing; a
    range that makes no sense is refused (left above right, a
    nan, one number, three, a text); `name`, `standing` and `x`
    cannot be set from outside. Each new test is seen to fail
    once with its rule broken.
  - Done when: the suite passes with the new tests; nothing but
    the two new files changed.
  - Done: `Piece(name, x_range)` in the new
    `deskcat/furniture.py`, with read-only `name`, `standing`
    and `x`, and `place(x)`. 8 new test functions (48 cases) in
    the new `tests/test_furniture.py`. No existing file changed.
    The agent broke each rule once (18 breaks) and saw its test
    fail. Checked by the main agent: the file read; one break of
    its own (the right edge one point too far fails five cases);
    the suite (1821).
  - Decided by the agent, and taken: `standing` is not kept but
    worked out from `x` ("x is not None"), so the two cannot
    disagree; `x_range` may be anything that unpacks to two, and
    is kept as floats; a whole number too large for a float is
    refused as a place.

Round 71 ended 2026-12-01 with FU2a done (1821 tests). The logic
has a piece that can be placed; nothing uses it. 163 boxes
ticked, 8 open.

Not sent yet (in order; each is written out to be done cold right
before it goes out):
- **FU2b.** `Piece.put_away()`: the piece has no place again
  (`logic`; `furniture.py`, `test_furniture.py`; needs FU2a).
- **FU2c.** A name that is no piece in `PIECES` is refused
  (`logic`; the same two files; `furniture.py` then imports
  `sprites`).
- **FUP2.** `PieceWindow.show_frame(rgba)` (`platform`;
  `piece.py`, `test_windows_piece.py`; needs FUP1). To be looked
  at for its size first.
- **FU3** (the loop takes pieces), **FUP3**, **FUP4**, then the
  rest of phase A (see round 68).
- **LZAt**, **LZD2b**, **LZD2c**, **LZD3** (see round 68).
- Not an item yet: an error in a later step of the dot's timer
  goes into Tk; a moved cat shows a tick for the old place (W3k
  line 41).

### Round 72 (2026-12-01, chat `fun-shi-v2-lab`): FU2b

Asked by the owner: "FU 2B for logic 1 and you can just do it
yourself. Again just one agent" (dictated; read as FU2b for
`logic`, one agent only, the brief and the checks left to the
main agent). `platform` got nothing in this round. Looked at for
its size: one method and its tests; it goes out whole.

Decided before it went out (the main agent): putting away takes
the place with it (`x` is None again, so `standing` is False);
a piece that is put away already is left as it is, without an
error, as hiding a hidden window is; nothing is remembered, so
a piece placed afterwards stands where it is placed.

- [x] **FU2b. Furniture: a piece can be put away** (done 2026-12-01, by agent `logic`; round 72; phase A; second part of FU2)
  - Why: the spec says of each piece "Each can be put away
    again" (section 5). A piece can be placed (FU2a) and cannot
    be taken back.
  - Files: `deskcat/furniture.py`, `tests/test_furniture.py`.
  - Steps: `Piece.put_away()`: the piece has no place again and
    does not stand; one that is put away already stays so, with
    no error; gives nothing back. The words of the class say it.
    Nothing calls it yet.
  - Tests (new, in `tests/test_furniture.py`; no existing test
    is expected to move): a standing piece that is put away has
    no place and does not stand, and keeps its name; putting
    away twice, or a piece that never stood, changes nothing and
    raises nothing; it gives nothing back; a piece placed after
    it stands at the new place, with nothing of the old one; the
    range is kept through it (a place outside is still the
    nearest edge). Each new test is seen to fail once with its
    rule broken.
  - Done when: the suite passes with the new tests; nothing but
    the two files changed.
  - Done: `put_away()` takes the place (`x` is None) and gives
    nothing back; the class's words name it. 5 new test
    functions (8 cases); no existing test moved. The agent broke
    each rule once (8 breaks). One break got through at first (a
    second call that stands the piece again: the test looked
    only after two calls); the test now looks after each of
    three calls, and the break fails it. Checked by the main
    agent: the method read; one break of its own (a
    `put_away()` that does nothing fails two tests); the suite
    (1829).

Round 72 ended 2026-12-01 with FU2b done (1829 tests). A piece
can be placed and put away; nothing uses it. 164 boxes ticked, 8
open.

Not sent yet (in order; each is written out to be done cold right
before it goes out):
- **FU2c.** A name that is no piece in `PIECES` is refused
  (`logic`; `furniture.py`, `test_furniture.py`; `furniture.py`
  then imports `sprites`). To try first: the tests of FU2a and
  FU2b make pieces by name, and any name not in the table would
  move.
- **FUP2.** `PieceWindow.show_frame(rgba)` (`platform`;
  `piece.py`, `test_windows_piece.py`; needs FUP1). To be looked
  at for its size first.
- **FU3** (the loop takes pieces), **FUP3**, **FUP4**, then the
  rest of phase A (see round 68).
- **LZAt**, **LZD2b**, **LZD2c**, **LZD3** (see round 68).
- Not an item yet: an error in a later step of the dot's timer
  goes into Tk; a moved cat shows a tick for the old place (W3k
  line 41).

### Round 73 (2026-12-01, chat `fun-shi-v2-base`): FU2c, FUP2a

Asked by the owner: "FU 2C for logic and FUP 2 for platform".
Both were looked at for their size first. FU2c is one check and
its tests and goes out whole (tried on a copy: one existing test
moves, the "post" half of
`test_a_new_piece_is_put_away_with_no_place_and_keeps_the_name_it_was_given`).
FUP2 names four things (the picture into the label; a frame of
the wrong length; the same frame again; a bad colour) and is cut
into FUP2a, FUP2b and FUP2c; only FUP2a goes out.

Decided before they went out (the main agent):
- FU2c: the name is looked at first, before the range. A name
  that is not a text, or is no key of `PIECES` exactly as written
  ("Bed", " bed" and "" are none), is refused with a ValueError
  that says the name; nothing else is raised (a list as a name
  is a ValueError too, not a TypeError). The table is asked when
  the piece is made, so a piece drawn later needs no change
  here. The moved test keeps its meaning by putting "post" into
  the table for the length of the test.
- FUP2a: `show_frame(rgba)` does what the cat's window does and
  no more: `_colour_rows` of `window.py` is used, not written
  again (one place knows what `put()` takes); a picture of `SIZE`
  by `SIZE`, enlarged by `SCALE`, into the label, and kept on
  the piece, since Tk drops a picture nobody holds. It shows
  nothing: the window stays hidden.

- [x] **FU2c. Furniture: a name that is no piece is refused** (done 2026-12-01, by agent `logic`; round 73; phase A; third and last part of FU2)
  - Why: a piece is drawn by its name from the table `PIECES`
    (FU1b). A piece with a name the table lacks could be placed
    and saved and never drawn; it is to fail where it is made.
  - Files: `deskcat/furniture.py`, `tests/test_furniture.py`.
  - Steps: `furniture.py` imports `PIECES` from `deskcat.sprites`.
    In `Piece.__init__`, before the range is looked at: a name
    that is not a `str` or is not in `PIECES` raises
    `ValueError` naming it. The words of the class say it.
  - Tests: new, in `tests/test_furniture.py`: names refused
    ("post", "box", "Bed", " bed", "", None, 3, a list); the
    error says the name; the name is refused before a bad range
    is; "bed" is still taken; a name put into the table for the
    test is taken (`monkeypatch.setitem`). The one existing test
    that moves is changed in its "post" half only, the same way.
    Each new test is seen to fail once with its rule broken.
  - Done when: the suite passes; nothing but the two files
    changed.
  - Done: the check stands first in `Piece.__init__`; the error
    names the keys of the table and the bad name. 4 new test
    functions (34 cases); the one moved test puts "post" into
    the table. The agent broke the rule 8 ways. Checked by the
    main agent: the diff read; one break of its own (the check
    switched off fails 21 tests); one docstring line rewrapped
    (words only); the suite (1868).

- [x] **FUP2a. Windows: a piece's picture goes into its label** (done 2026-12-01, by agent `platform`; round 73; phase A; first part of FUP2; needs FUP1)
  - Why: a piece's window is made with an empty label (FUP1);
    the bed's picture has nowhere to go.
  - Files: `deskcat/windows/piece.py`,
    `tests/test_windows_piece.py`.
  - Steps: `piece.py` imports `_colour_rows` from
    `deskcat.windows.window` with the three names it takes
    already. `PieceWindow.show_frame(rgba)`: the rows from
    `_colour_rows(rgba, SIZE)`, a `tkinter.PhotoImage` of `SIZE`
    by `SIZE`, `put(rows)`, `zoom(SCALE)`, the label's
    `configure(image=...)`, the enlarged picture kept on the
    piece. `__init__` gets no new call to Tk. The words of the
    module and class say what is true now. Not in this item: a
    frame of the wrong length, the same frame again (FUP2b,
    FUP2c).
  - Tests: new, in `tests/test_windows_piece.py`: the calls and
    their order for the bed's frame
    (`to_rgba(PIECES["bed"], FURNITURE)`); the label gets the
    enlarged picture and the piece keeps that very one; a larger
    `SCALE` is followed; a second frame takes the first one's
    place; the window is not shown and the root is asked
    nothing. The Tk-names test gets `PhotoImage`, `put`, `zoom`.
    No other existing test is expected to move. Each new test is
    seen to fail once with its rule broken.
  - Done when: the suite passes; nothing but the two files
    changed.
  - Done: `show_frame(rgba)` as written above, and `_image` is
    None until then. 5 new test functions; the Tk-names test got
    the three names; no other test moved. The agent broke the
    rule 14 ways. The fake tkinter writes down no `put`, no
    `zoom` and not the picture handed to `configure`, so the
    order is read from the two `PhotoImage` entries, the
    `Label.configure` entry and the enlarged picture's rows.
    Checked by the main agent: the diff read; one break of its
    own (the picture not kept fails 4 tests); the suite (1868).

- **FUP2b.** Windows: a piece's frame of the wrong length is refused (`platform`; not sent; second part of FUP2; needs FUP2a)
  - As the cat's window: `SIZE * SIZE * 4` bytes or a
    `ValueError`, and a bad colour is refused, both before
    anything of the piece changes. Written out in full before it
    goes out.

- **FUP2c.** Windows: a piece's same frame again costs nothing (`platform`; not sent; third part of FUP2; needs FUP2b)
  - As the cat's window: the frame shown is remembered, and the
    same one again asks nothing of Tk. Written out in full before
    it goes out.

Round 73 ended 2026-12-01 with FU2c and FUP2a done (1868 tests).
FU2 is whole: a piece has a name the table knows, can be placed
and put away. A piece's window can take a picture; it is still
hidden and nothing hands it one. 166 boxes ticked, 8 open.

Not sent yet (in order; each is written out to be done cold right
before it goes out):
- **FU3** (the loop takes pieces; `logic`; to be looked at for
  its size first).
- **FUP2b** (`platform`; above), then **FUP2c**, **FUP3**,
  **FUP4** and the rest of phase A (see round 68).
- **LZAt**, **LZD2b**, **LZD2c**, **LZD3** (see round 68).
- Not an item yet: an error in a later step of the dot's timer
  goes into Tk; a moved cat shows a tick for the old place (W3k
  line 41).

### Round 74 (2026-12-01, chat `fun-shi-v2-base`): FU3a, FUP2b

Asked by the owner: "FU3 for logic and FUP2B for platform". FU3
was looked at for its size: it names three things (the loop takes
pieces; `can_furnish`; `standing(name)`) and is cut into FU3a
(the first two, which are one thing as `pointer` and `can_chase`
are) and FU3b (`standing(name)`); only FU3a goes out. FUP2b is
one check and its tests; the bad colour, which is refused already
by the order of the lines, is cut off as FUP2d (a test only).

Decided before they went out (the main agent):
- FU3a: `pieces` is the fifth thing a loop is handed, None by
  default, as `pointer` is the fourth. It is anything with
  `show(name, rgba, x)` and `hide(name)` (round 68, FU4); one
  that lacks either, or has them and they cannot be called, is
  refused where it is handed in, as a bad pointer is. The loop
  asks nothing of it yet. A loop without pieces is the loop of
  today.
- FUP2b: as the cat's window, and before anything else: a frame
  that is not `SIZE * SIZE * 4` bytes is a `ValueError` with
  both numbers, and no picture is made, the label is not asked
  and the picture kept stays.

- [x] **FU3a. Furniture: the loop can be handed pieces** (done 2026-12-01, by agent `logic`; round 74; phase A; first part of FU3; needs FU2)
  - Why: the loop is to place a bed and tell the screen (FU4);
    it has nothing to tell yet. The menu is to ask whether there
    is furniture at all (FU5), as it asks `can_chase`.
  - Files: `deskcat/loop.py`, `tests/test_loop.py`.
  - Steps: `Loop(window, path, rng, pointer=None, pieces=None)`;
    kept as `_pieces`. Not None and without a `show` and a `hide`
    that can be called: `ValueError`, in `__init__`. Read-only
    `can_furnish`: whether pieces were handed in, also before
    `start()` and after `quit()`. Nothing is asked of the pieces.
    The words of the class say it.
  - Tests: new, in `tests/test_loop.py`, with the tests of
    `can_chase` and of the bad pointer as the model: `can_furnish`
    with and without pieces, before the start, running and after
    the quit, and it cannot be set; bad pieces refused (no
    `show`, no `hide`, one that is no function, a number, a
    text); pieces are asked nothing through a start, ticks and a
    quit; a loop with pieces and one without do the same. No
    existing test is expected to move. Each new test is seen to
    fail once with its rule broken.
  - Done when: the suite passes; nothing but the two files
    changed.
  - Done: as written above. 4 new test functions (19 cases); no
    existing test moved. The agent broke the rule 19 ways.
    Checked by the main agent: the diff read; one break of its
    own (`can_furnish` true only while running fails 6 tests);
    the suite (1897).

- **FU3b.** Furniture: the loop says whether a piece stands,
  `standing(name)` (`logic`; not sent; second part of FU3; needs
  FU3a). Written out in full before it goes out.

- [x] **FUP2b. Windows: a piece's frame of the wrong length is refused** (done 2026-12-01, by agent `platform`; round 74; phase A; second part of FUP2; needs FUP2a)
  - Why: `show_frame` (FUP2a) takes any bytes; a frame of
    another size would be drawn as a skewed or cut picture.
  - Files: `deskcat/windows/piece.py`,
    `tests/test_windows_piece.py`.
  - Steps: first in `show_frame`: `len(rgba)` other than
    `SIZE * SIZE * 4` raises `ValueError` with both numbers, as
    `CatWindow.show_frame` does. The words of the method say it.
  - Tests: new, in `tests/test_windows_piece.py`: frames too
    short, too long and empty are refused; the error says both
    numbers; nothing is asked of Tk by a refused frame; after a
    good frame a refused one leaves the kept picture as it was.
    No existing test is expected to move. Each new test is seen
    to fail once with its rule broken.
  - Done when: the suite passes; nothing but the two files
    changed.
  - Done: the check is the first thing in `show_frame`, in the
    cat's words. 4 new test functions (10 cases); no existing
    test moved. The agent broke the rule 11 ways. Checked by the
    main agent: the method read; one break of its own (only a
    shorter frame refused fails 4 tests); the suite (1897).

- **FUP2d.** Windows: a piece's frame with a bad colour changes
  nothing (`platform`; not sent; a test only, the lines do it
  already; fourth part of FUP2).

Round 74 ended 2026-12-01 with FU3a and FUP2b done (1897 tests).
A loop can be handed pieces and says so; it asks nothing of them.
A piece's window refuses a frame of the wrong length. 168 boxes
ticked, 8 open.

Not sent yet (in order; each is written out to be done cold right
before it goes out):
- **FU3b** (`logic`; `standing(name)`; above). When the menu asks
  `can_furnish` (FU5), `FakeLoop` in `tests/test_windows_app.py`
  and `NoLoop` in `tests/test_windows_startup.py` need it as a
  plain False.
- **FUP2c** (`platform`; the same frame again), then **FUP2d**,
  **FUP3**, **FUP4** and the rest of phase A (see round 68).
- **LZAt**, **LZD2b**, **LZD2c**, **LZD3** (see round 68).
- Not an item yet: an error in a later step of the dot's timer
  goes into Tk; a moved cat shows a tick for the old place (W3k
  line 41).

### Round 75 (2026-12-01, chat `fun-shi-v2-base`): FU3b, FUP2c

Asked by the owner: "FU3B for logic and FU P2C for platform".
Both were looked at for their size and go out whole: FU3b is one
question with the pieces it reads from; FUP2c is one rule.

Decided before they went out (the main agent):
- FU3b: an answer that is always False would be a method no
  test can tell from the real one, so the item brings what the
  answer is read from: at `start()` a loop that was handed pieces
  makes one put-away `Piece` for each name in `PIECES`, over the
  world's `x_range`, kept in `_furniture` (an empty dict until
  then, and always for a loop without pieces). `standing(name)`
  looks at the name first (a text that is a key of `PIECES`, or
  a `ValueError` that says it, in every state), and is then
  False before the start, after the quit and without pieces, and
  the piece's own `standing` otherwise. Nothing can place a
  piece yet (FU4), so the tests put a stand-in for `Piece` into
  `deskcat.loop`. The screen's pieces are still asked nothing.
- FUP2c: as the cat's window: the frame shown is kept as bytes
  of its own (`_rgba`, None at first), and the same frame again
  returns after the length is checked, before Tk is asked. It is
  remembered last, so a frame that was refused is not.

- [x] **FU3b. Furniture: the loop says whether a piece stands** (done 2026-12-01, by agent `logic`; round 75; phase A; second and last part of FU3; needs FU3a, FU2)
  - Why: the menu's entry "Bed" is to be ticked while the bed
    stands (FU5); it asks the loop, as it asks `chasing`.
  - Files: `deskcat/loop.py`, `tests/test_loop.py`.
  - Steps: `loop.py` imports `Piece` and `PIECES`. `__init__`:
    `self._furniture = {}`. `start()`, for a loop with pieces,
    after the world is made: `{name: Piece(name, world.x_range)}`
    for each name of `PIECES`. `standing(name)` as decided
    above. The words of the class say it.
  - Tests: new, in `tests/test_loop.py`: "bed" does not stand
    before the start, running, after the quit, with pieces and
    without; names that are no piece are refused in each of
    those states; with a stand-in for `Piece`: one is made for
    each name of the table with the world's range, at the start
    and not before, none for a loop without pieces, none again
    by a second `start()`; `standing` gives what the stand-in
    says while the loop runs and False after the quit; the
    screen's pieces are asked nothing. No existing test is
    expected to move. Each new test is seen to fail once with
    its rule broken.
  - Done when: the suite passes; nothing but the two files
    changed.
  - Done: as written above; `start()` names its world to read
    the range. 6 new test functions (19 cases), one beyond the
    item (a start that cannot read the screen makes no piece,
    and the next one makes them once); no existing test moved.
    The agent broke the rule 21 ways. Checked by the main agent:
    the diff read; one break of its own (a wrong range fails 3
    tests); the suite (1923).

- [x] **FUP2c. Windows: a piece's same frame again costs nothing** (done 2026-12-01, by agent `platform`; round 75; phase A; third part of FUP2; needs FUP2b)
  - Why: the loop will hand a piece its picture whenever it is
    shown; the same picture made again is work and a flicker
    for nothing.
  - Files: `deskcat/windows/piece.py`,
    `tests/test_windows_piece.py`.
  - Steps: `__init__`: `self._rgba = None` (no new call to Tk).
    `show_frame`: after the length check,
    `if rgba == self._rgba: return`; last of all
    `self._rgba = bytes(rgba)`. The words of the method say it.
  - Tests: new, in `tests/test_windows_piece.py`: the same frame
    twice asks Tk once and the kept picture is the very one; a
    second frame and then the first again are each drawn; a
    `bytearray` changed in place after it was shown is drawn
    again; a frame of the wrong length between two same frames
    changes nothing. No existing test is expected to move. Each
    new test is seen to fail once with its rule broken.
  - Done when: the suite passes; nothing but the two files
    changed.
  - Done: as written above. 5 new test functions (7 cases); no
    existing test moved. The agent broke the rule 10 ways.
    Checked by the main agent: the method read; one break of its
    own (the frame kept without a copy fails 1 test); the suite
    (1923).

Round 75 ended 2026-12-01 with FU3b and FUP2c done (1923 tests).
FU3 is whole: a loop with pieces makes its furniture at the
start and says whether a piece stands; nothing can place one
yet. A piece's window skips a frame it shows already. 170 boxes
ticked, 8 open.

Not sent yet (in order; each is written out to be done cold right
before it goes out):
- **FU4** (`logic`; `Loop.furnish(name, on)`: places beside the
  cat or puts away, and tells the screen's pieces; names several
  things, to be cut first).
- **FUP2d** (`platform`; a test only: a bad colour changes
  nothing and is not remembered), then **FUP3** (`move_to`),
  **FUP4** and the rest of phase A (see round 68).
- **LZAt**, **LZD2b**, **LZD2c**, **LZD3** (see round 68).
- Not an item yet: an error in a later step of the dot's timer
  goes into Tk; a moved cat shows a tick for the old place (W3k
  line 41).

### Round 76 (2026-12-01, chat `fun-shi-v2-base`): FU4a, FUP2d

Asked by the owner: "FU4 for logic and FUP2D for platform". FU4
was looked at for its size: it names four things and is cut into
FU4a (where a new piece stands), FU4b (`Loop.furnish(name, True)`
places it), FU4c (`furnish(name, False)` puts it away) and FU4d
(the screen's pieces are told: `show`, `hide`). Only FU4a goes
out. FUP2d is tests only and goes out whole.

Decided before they went out (the main agent):
- FU4a: "one cat's width" (pick 5 of round 68) needs a number,
  and the logic has none: the cat's width is the window's
  (`SIZE * SCALE`). It becomes a distance of the logic,
  `furniture.BESIDE = 64.0`, as `CHASE_REACH` is one: the logic
  stays free of the window layer, and a cat drawn at another
  scale gets a bed a little nearer or further, nothing worse.
  The rule is the piece's own, `Piece.place_beside(x)`, since
  the piece knows its range and clamps: right of the cat when
  that is inside the range (the edge itself counts as inside),
  left of it otherwise, and what is still outside is the
  nearest edge, as `place` has it.
- FUP2d: no source line is expected to change: `_colour_rows`
  stands before the picture is made and `_rgba` is set last. The
  tests hold both.

- [x] **FU4a. Furniture: a piece is placed beside the cat** (done 2026-12-01, by agent `logic`; round 76; phase A; first part of FU4; needs FU2)
  - Why: a bed chosen in the menu comes out next to the cat
    (round 68, pick 5), with no random number. Where that is, is
    a rule of its own, apart from the loop.
  - Files: `deskcat/furniture.py`, `tests/test_furniture.py`.
  - Steps: `BESIDE = 64.0` with its reason in a comment.
    `Piece.place_beside(x)`: `x` is the cat's; the piece is
    placed at `x + BESIDE`, or at `x - BESIDE` when `x + BESIDE`
    is right of the range; through `place`, so it is clamped and
    a number that is not finite is refused with the piece left
    as it was. Gives nothing back. Nothing calls it yet.
  - Tests: new, in `tests/test_furniture.py`: right of the cat by
    `BESIDE`; exactly at the right edge is still right; one past
    it is left; a range too narrow for either gives the nearest
    edge; a standing piece is moved; a bad number is refused and
    the piece is as it was (put away, or standing where it
    stood); nothing is given back; `BESIDE` is 64.0. No existing
    test is expected to move. Each new test is seen to fail once
    with its rule broken.
  - Done when: the suite passes; nothing but the two files
    changed.
  - Done: as written above; the number is looked at before the
    sum (True + 64.0 would be a fine number). 7 new test
    functions (44 cases); no existing test moved. The agent
    broke the rule 15 ways. Checked by the main agent: the lines
    read; one break of its own (the edge counted as past fails
    the edge's test); the suite (1977).

- **FU4b.** `Loop.furnish(name, True)` places the piece beside
  the cat (`logic`; not sent; needs FU4a, FU3b).
- **FU4c.** `Loop.furnish(name, False)` puts it away (`logic`;
  not sent; needs FU4b).
- **FU4d.** The screen's pieces are told: `show(name, rgba, x)`
  and `hide(name)` (`logic`; not sent; needs FU4c).

- [x] **FUP2d. Windows: a piece's frame with a bad colour changes nothing** (done 2026-12-01, by agent `platform`; round 76; phase A; tests only; fourth and last part of FUP2)
  - Why: a pixel that is half clear, or drawn in the key colour,
    is refused by `_colour_rows` (it would be a hole or a wrong
    colour). Nothing holds that a piece's window is as it was
    after that.
  - Files: `tests/test_windows_piece.py` only.
  - Steps: none in the source. Should a test show a fault in
    `piece.py`, it is reported and not mended.
  - Tests: a frame of the right length with one half-clear pixel,
    and one with a pixel in the key colour, are each a
    `ValueError`; Tk is asked nothing; after a good frame the
    kept picture is the very one it was; the bad frame is not
    remembered (shown again it is refused again) and the good
    one still is (shown again it costs nothing). Each new test
    is seen to fail once with the source broken (the rows made
    after the picture; the frame remembered first), the source
    put back after.
  - Done when: the suite passes; nothing but the one file
    changed.
  - Done: 5 new test functions (10 cases); no fault found, and
    `piece.py` is as it was. The agent broke the source 4 ways.
    Checked by the main agent: one break of its own (the frame
    remembered first fails 4 tests); the suite (1977).

Round 76 ended 2026-12-01 with FU4a and FUP2d done (1977 tests).
A piece can be placed beside the cat (`place_beside`, `BESIDE`);
the loop does not do it yet. FUP2 is whole: a piece's window
takes a picture, refuses a bad one and skips the one it shows.
172 boxes ticked, 8 open.

Not sent yet (in order; each is written out to be done cold right
before it goes out):
- **FU4b** (`logic`; `Loop.furnish(name, True)` places the piece
  beside the cat), then **FU4c**, **FU4d**, **FU5**.
- **FUP3** (`platform`; `PieceWindow.move_to`; to be looked at
  for its size first), then **FUP4** and the rest of phase A
  (see round 68).
- **LZAt**, **LZD2b**, **LZD2c**, **LZD3** (see round 68).
- Not an item yet: a test on the Windows side that holds
  `BESIDE` to `SIZE * SCALE`; an error in a later step of the
  dot's timer goes into Tk; a moved cat shows a tick for the old
  place (W3k line 41).

### Round 77 (2026-12-01, chat `fun-shi-v2-base`): FU4b, FUP3

Asked by the owner: "FU4B for logic and FUP3 for platform". Both
were looked at for their size and go out whole: each is one
method and its tests.

Decided before they went out (the main agent):
- FU4b: `Loop.furnish(name, on)`. The name is looked at first,
  as `standing` does. A loop that is not running or has no
  pieces does nothing. With `on` true a piece that is put away
  is placed beside the cat (`place_beside(cat.x)`), wherever the
  cat is and whatever it does (held, asleep, chasing: a piece
  stands on the ground and the cat takes no notice yet); one
  that stands already stays where it is. No random number is
  drawn, the cat is not touched, the window and the screen's
  pieces are asked nothing (FU4d), nothing is saved. `on` false
  is FU4c: no test of this item says what it does.
- FUP3: `PieceWindow.move_to(x)`, with no height: a piece
  stands on the ground only (round 68, pick 3). The ground is
  the bottom of the work area, read on each call as the cat's
  window reads it (`_work_area` of `window.py`, borrowed as
  `_colour_rows` is); a Windows that gives none is the same
  `OSError`, and the window is not moved. The window stays
  hidden.

- [x] **FU4b. Furniture: the loop places a piece beside the cat** (done 2026-12-01, by agent `logic`; round 77; phase A; second part of FU4; needs FU4a, FU3b)
  - Why: choosing "Bed" in the menu is to put a bed out (FU5);
    the loop has the cat's place and the pieces, and nothing
    joins them.
  - Files: `deskcat/loop.py`, `tests/test_loop.py`.
  - Steps: `Loop.furnish(name, on)` as decided above. The words
    of the class say it.
  - Tests: new, in `tests/test_loop.py`, with the real `Piece`:
    after `furnish("bed", True)` the bed stands; (with a
    stand-in for `Piece`, as FU3b's tests have one) it was
    placed beside the cat's x of that moment; a second time
    moves nothing; before the start, after the quit and without
    pieces nothing happens and nothing is raised; a bad name is
    refused in each state; the window, the screen's pieces and
    the random numbers are as without it (two loops of one seed,
    one furnished, have the same cat after the same ticks); the
    save file is not written by it. No existing test is expected
    to move. Each new test is seen to fail once with its rule
    broken.
  - Done when: the suite passes; nothing but the two files
    changed.
  - Done: as written above; the name's check is one helper,
    `_piece(name)`, that `standing` uses too. Beyond the item: a
    name the table got after the start has no piece, and
    `furnish` does nothing for it (no `KeyError`); a test holds
    it. 9 new test functions (25 cases); no existing test moved.
    The agent broke the rule 25 ways. Checked by the main agent:
    the lines read; one break of its own (a standing piece
    placed again fails 1 test); the suite (2008).

- [x] **FUP3. Windows: a piece's window is put at its place on the ground** (done 2026-12-01, by agent `platform`; round 77; phase A; needs FUP1)
  - Why: a piece's window is made at no place; the loop will say
    where the bed stands, as an x on the ground.
  - Files: `deskcat/windows/piece.py`,
    `tests/test_windows_piece.py`.
  - Steps: `piece.py` imports `_work_area` from
    `deskcat.windows.window`. `PieceWindow.move_to(x)`: the
    window's `geometry(f"+{round(x)}+{round(work.bottom - side)}")`,
    `side` being `SIZE * SCALE`. Nothing else is asked of Tk. The
    words of the module and class say what is true now.
  - Tests: new, in `tests/test_windows_piece.py`, with the cat's
    `test_move_to_counts_height_up_from_the_taskbar` as the
    model: the place for an x and a work area; x rounded; a
    work area that changed between two calls is followed; a
    larger scale lifts the window by its larger side; no work
    area is an `OSError` and no `geometry` is asked; the window
    is not shown and the root is asked nothing. The Tk-names
    test changes only if `_work_area` makes it. Each new test is
    seen to fail once with its rule broken.
  - Done when: the suite passes; nothing but the two files
    changed.
  - Done: as written above; the side is kept as `_side`. 6 new
    test functions; no existing test moved, the Tk-names test
    included. The agent broke the rule 14 ways. Checked by the
    main agent: the lines read; one break of its own (the foot
    not lifted fails 5 tests); the suite (2008).

Round 77 ended 2026-12-01 with FU4b and FUP3 done (2008 tests).
The loop can stand a piece beside the cat; it cannot take it
away and tells no screen. A piece's window can be put at its
place; nothing shows it. 174 boxes ticked, 8 open.

Not sent yet (in order; each is written out to be done cold right
before it goes out):
- **FU4c** (`logic`; `Loop.furnish(name, False)` puts the piece
  away), then **FU4d**, **FU5**.
- **FUP4** (`platform`; `PieceWindow.show` and `hide`; names two
  things, to be looked at for its size first), then **FUP5**,
  **FUP6** (see round 68).
- **LZAt**, **LZD2b**, **LZD2c**, **LZD3** (see round 68).
- Not an item yet: a test on the Windows side that holds
  `BESIDE` to `SIZE * SCALE`; an error in a later step of the
  dot's timer goes into Tk; a moved cat shows a tick for the old
  place (W3k line 41).

### Round 78 (2026-12-01, chat `fun-shi-v2-base`): FU4c, FUP4a

Asked by the owner: "FU4C for logic and FUP4 for platform". FU4c
is one branch and its tests and goes out whole. FUP4 names two
things and is cut into FUP4a (`show`) and FUP4b (`hide`); only
FUP4a goes out.

Decided before they went out (the main agent):
- FU4c: `furnish(name, False)` puts a standing piece away
  (`put_away()`); one that is put away already is not asked
  again, as a standing one is not placed again. Everything else
  of `furnish` stays: the name first, nothing for a loop that
  does not run or has no pieces, nothing else touched. Put out
  again afterwards, the piece comes beside the cat where the cat
  is then.
- FUP4a: `PieceWindow.show()` as the dot's: the piece's own
  window is asked `deiconify()` and nothing else; never the
  root, which is the cat's window and may be hidden behind a
  full-screen app; nothing is remembered, so showing a shown
  one asks Tk again and changes nothing. The picture and the
  place are as they were set.

- [x] **FU4c. Furniture: the loop puts a piece away** (done 2026-12-01, by agent `logic`; round 78; phase A; third part of FU4; needs FU4b)
  - Why: choosing "Bed" again in the menu is to take the bed
    away (the spec, section 5: "Each can be put away again").
    `furnish(name, False)` does nothing yet.
  - Files: `deskcat/loop.py`, `tests/test_loop.py`.
  - Steps: in `Loop.furnish`: `on` false and the piece standing:
    `put_away()`. The words of the method say it.
  - Tests: new, in `tests/test_loop.py`: a furnished bed taken
    away does not stand; with the stand-in for `Piece`,
    `put_away` is asked once, and not for a piece that does not
    stand; put out again it is placed beside the cat's x of
    then; before the start, after the quit and without pieces
    nothing happens; a bad name is refused; the cat, the window,
    the screen's pieces, the save file and the random numbers
    are as without it. No existing test is expected to move.
    Each new test is seen to fail once with its rule broken.
  - Done when: the suite passes; nothing but the two files
    changed.
  - Done: as written above. 9 new test functions (25 cases), one
    beyond the item (put away whatever the cat does, the cat not
    touched); no existing test moved. The agent broke the rule
    21 ways. Checked by the main agent: the lines read; one
    break of its own (no putting away fails 10 tests); the suite
    (2038).

- [x] **FUP4a. Windows: a piece's window is shown** (done 2026-12-01, by agent `platform`; round 78; phase A; first part of FUP4; needs FUP1)
  - Why: a piece's window is made hidden and nothing can bring
    it on screen.
  - Files: `deskcat/windows/piece.py`,
    `tests/test_windows_piece.py`.
  - Steps: `PieceWindow.show()`: `self._window.deiconify()`.
    The words of the module and class say what is true now.
  - Tests: new, in `tests/test_windows_piece.py`, with the dot's
    tests of `show` as the model: `deiconify` is asked of the
    piece's window and nothing else of Tk; the root is asked
    nothing; a second `show` asks again and raises nothing; a
    picture and a place set before are not asked again; it gives
    nothing back. The Tk-names test gets `deiconify`. The
    existing tests that say "does not show the window" stand.
    Each new test is seen to fail once with its rule broken.
  - Done when: the suite passes; nothing but the two files
    changed.
  - Done: as written above. 5 new test functions; the Tk-names
    test got `deiconify`; no other test moved. The agent broke
    the rule 12 ways. Checked by the main agent: the lines read;
    one break of its own (the root shown instead fails 5 tests);
    the suite (2038).

- **FUP4b.** `PieceWindow.hide()` (`platform`; not sent; second
  part of FUP4).

Round 78 ended 2026-12-01 with FU4c and FUP4a done (2038 tests).
The loop can stand a piece and take it away; it tells no screen
yet. A piece's window can be shown; it cannot be hidden again.
176 boxes ticked, 8 open.

Not sent yet (in order; each is written out to be done cold right
before it goes out):
- **FU4d** (`logic`; the screen's pieces are told:
  `show(name, rgba, x)` and `hide(name)`; to be looked at for
  its size first), then **FU5**.
- **FUP4b** (`platform`; `PieceWindow.hide()`), then **FUP5**,
  **FUP6** (see round 68).
- **LZAt**, **LZD2b**, **LZD2c**, **LZD3** (see round 68).
- Not an item yet: a test on the Windows side that holds
  `BESIDE` to `SIZE * SCALE`; an error in a later step of the
  dot's timer goes into Tk; a moved cat shows a tick for the old
  place (W3k line 41).
