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

- [ ] **11a. The loop, in plain Python** (agent `logic`)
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
  - Done when: tests pass.

- [ ] **11b. macOS app and the real start** (agent `platform`; needs 11a)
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
  - Tests: with a fake `AppKit`: the app is an accessory app; one timer
    tick reaches the loop; the timer changes rate when the loop asks; quit
    saves; `__main__` picks the macOS layer on macOS and prints the plain
    message elsewhere.
  - Done when: tests pass. Nothing is opened by a test.

- [ ] **11c. Launcher without a Terminal window** (agent `platform`; needs 11b)
  - Why: a double-click should show the cat and nothing else.
  - Files: `run_cat.command`, `tests/test_launcher.py`.
  - Steps: make `run_cat.command` start the cat without a Terminal window
    staying open and without the closing "press any key" (detach, or a
    small `.app` wrapper); errors during setup must still be readable.
  - Tests: text checks, and the fake-`python3` run still passes.
  - Done when: tests pass.

- [ ] **11d. First look on a real screen** (the owner, by hand)
  - Why: nothing so far has opened a real window; every claim about how
    macOS behaves is unchecked until this.
  - Steps: run `python -m deskcat` (or double-click `run_cat.command`) and
    look for: the cat wandering and napping; clicks passing through the
    transparent parts; clicking the cat not taking typing away from the app
    in front; the cat staying on every Space; a restart bringing the cat
    back where it was.
  - Done when: the owner has seen it, and anything that looked wrong is
    written here as a new item.

- [ ] **12. Drag, drop and click**
  - Why: spec section 5, v1 part.
  - Files: `deskcat/macos/window.py`, `tests/test_macos_window.py`.
  - Steps: mouse down on the cat starts a drag after a small movement, the
    window follows the pointer, mouse up drops; a click without movement pokes.
  - Notes from items 8 and 10: call `Cat.drag_to(x, y)` on every mouse
    move while held, so the loop keeps pushing the cat's position to the
    window as on any tick; `drag_to` and `drop` take the logic's
    coordinates (bottom-left corner, y above the ground). Anything added to
    `DeskcatView` must be a real Objective-C method that AppKit calls:
    PyObjC reads every method name there as an Objective-C one.
  - Tests: fake mouse events call `pick_up`, `drop` and `poke` as expected.
  - Done when: tests pass and it works by hand.

- [ ] **13. Right-click menu and menu bar item**
  - Why: Sleep, Settings (name only in v1) and Quit; Feed and Play show as
    disabled until they exist.
  - Files: `deskcat/macos/menu.py`, `tests/test_macos_menu.py`.
  - Steps: one menu builder used for both the right click and a menu bar
    item; Sleep calls `Cat.nap()`; Settings asks for the name and saves it;
    Quit saves then stops the app.
  - Tests: menu holds the expected items in order with Feed and Play disabled;
    Sleep calls `nap()`; Quit saves then stops the app.
  - Done when: tests pass and it works by hand.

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

- [ ] **W2. Windows app loop**
  - Why: makes the cat move on Windows.
  - Files: `deskcat/windows/app.py`, `deskcat/__main__.py`, `tests/test_windows_app.py`.
  - Steps: drive `deskcat/loop.py` with `root.after`; read the work area (the
    screen minus the taskbar) through `ctypes` for the world bounds;
    `__main__` starts this layer on Windows; make `run_cat.bat` start the cat
    with `pythonw` so no console window stays open, and drop its closing pause.
  - Tests: with fakes, one timer tick moves the window and updates the frame;
    the sleep rate is used while asleep; the bounds come from the work area;
    quit saves.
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
    with the same items as item 13. No tray icon in v1 (tkinter has none);
    the right-click menu is the way in. Check whether clicking the cat takes
    typing away from the app in front; if it does, set the no-activate window
    style through `ctypes`.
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
