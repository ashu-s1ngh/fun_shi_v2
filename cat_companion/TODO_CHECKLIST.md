# TODO checklist: desktop cat companion

Spec: `CAT_COMPANION.md`. The owner's rules: `../PREFERENCES.md` (one level up; it holds for every project in the repo).
This project lives in `cat_companion/`; run every command from inside it. One item per turn, in order. Each item is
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

- [ ] **11d. First look on a real screen** (the owner, by hand)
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

- [ ] **W2. Windows app loop** (needs W2a)
  - Why: makes the cat move on Windows.
  - Files: `deskcat/windows/app.py`, `deskcat/__main__.py`, `tests/test_windows_app.py`.
  - Steps: drive `deskcat/loop.py` with `root.after`; read the work area (the
    screen minus the taskbar) through `ctypes` for the world bounds;
    `__main__` starts this layer on Windows; make `run_cat.bat` start the cat
    with `pythonw` so no console window stays open, and drop its closing pause.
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
  - Note from item 11c: `pythonw` has no console, so the Windows launcher
    needs the same log file, process-number file and "is it really a
    cat" check as `run_cat.command`, with Windows tools.
  - Done when: tests pass and, on a Windows PC, double-clicking `run_cat.bat`
    shows the cat wandering and napping above the taskbar, clicks pass through
    the clear parts, there is no taskbar button, and a restart brings the cat
    back where it was.

- [ ] **W3. Windows drag, click and menu**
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
  - Tests: fake events call `pick_up`, `drop` and `poke`; the menu holds the
    expected items in order with Feed and Play disabled; Quit saves then stops.
  - Done when: tests pass and it works by hand on a Windows PC.

- [ ] **14. v1 check against the spec**
  - Why: confirm every **[v1]** line in `CAT_COMPANION.md` is met, on macOS
    here and on Windows by the owner.
  - Files: docs only (`CAT_COMPANION.md` section 14, journal, walkthrough).
  - Steps: run it for 30 minutes, measure CPU and memory against spec section
    11 (loading AppKit alone already takes about 54 MB of the 100 MB goal),
    tick the spec's section 14, write findings into the journal.
  - Tests: none new; this is a check by hand plus the full suite.
  - Done when: every v1 line is ticked or has an open item here.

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

Suggested order when phase 1 is done, cheapest and most visible first:
personality (no new art), laser dot (reuses run and pounce), furniture, bond,
diary, then the rest. Split into items then.
