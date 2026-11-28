# TODO checklist: desktop cat companion

Spec: `CAT_COMPANION.md`. The owner's rules: `PREFERENCES.md`. One item per turn, in order. Each item is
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

- [ ] **5c. Launcher fixes from the review**
  - Why: three findings from 5b that are about the launchers, kept apart
    because the `.bat` cannot be run here and each change needs care.
  - Files: `run_cat.command`, `run_cat.bat`, `tests/test_launcher.py`.
  - Steps: (1) both launchers take "the `.venv` Python exists" to mean
    "setup finished", so a failed install is never retried: write a marker
    file inside `.venv` only after the install succeeds, and run the setup
    whenever the marker is missing. (2) Both say "3.11 or newer" and check
    nothing: check the version before making `.venv` and say so plainly.
    (3) `run_cat.bat` uses `if errorlevel 1`, which is false for a negative
    exit code, so a hard crash is reported as success: compare
    `%errorlevel%` with 0 instead. (4) `test_launcher_can_be_double_clicked`
    needs `bash`: skip it where there is none.
  - Tests: text checks for each of the four; `bash -n` still passes.
  - Done when: tests pass. The `.bat` stays unchecked on a real Windows PC
    until the owner runs it.

- [ ] **6. Brain: idle, wander, sleep**
  - Why: decides what the cat does next.
  - Files: `deskcat/brain.py`, `tests/test_brain.py`.
  - Steps: states `idle`, `wander`, `sleep`; each has a duration; when it ends
    the next is picked by weighted random choice. Hard rules so the edges do
    not depend on luck: energy below 20 always picks sleep; energy above 80 in
    daytime (07:00 to 21:00) gives sleep a weight of exactly zero; in between,
    the sleep weight grows as energy drops and is doubled at night. Wander
    picks a target x inside given bounds; `wake()` ends sleep at once; `nap()`
    starts sleep at once (used by the menu).
  - Tests: over 200 seeds, energy 10 always sleeps and energy 90 at noon never
    sleeps; wander targets stay inside bounds; sleep lasts 1 to 5 minutes;
    `wake()` and `nap()` work.
  - Done when: tests pass.

- [ ] **7. World: ground, walking, falling**
  - Why: keeps the cat on screen and standing above the Dock or taskbar.
  - Files: `deskcat/world.py`, `tests/test_world.py`.
  - Steps: one coordinate rule for the logic: x grows to the right, y is the
    height above the ground. Each window layer converts to its own screen
    coordinates (macOS counts up from the bottom, Windows down from the top).
    `World(bounds)` with the usable screen rectangle; position; `walk_toward(x, seconds)`
    at a fixed speed with facing; `fall(seconds)` with gravity until the ground;
    clamp to bounds; `set_bounds` re-clamps when the screen changes.
  - Tests: walking reaches and stops at the target; never leaves bounds; a drop
    from height lands exactly on the ground and reports landing once.
  - Done when: tests pass.

- [ ] **8. Cat: tie brain, world, energy and animation together**
  - Why: one `Cat.tick(seconds, now)` that the app can call.
  - Files: `deskcat/cat.py`, `tests/test_cat.py`.
  - Steps: map state to animation (idle or sit, walk, sleep, dragged, fall,
    land): play `fall` while the cat is above the ground, `land` once when
    the world reports the landing, and go to idle when the player says
    `land` has finished;
    sleep is always shown facing right, because its "zzz" reads backwards
    when mirrored;
    `pick_up()`, `drop(x, y)`, `nap()`, `poke()` (wakes a sleeping cat;
    otherwise switches between sitting and standing, which is the v1 click
    reaction and needs no new art).
  - Tests: a simulated hour never leaves the screen; picking up shows dragged;
    dropping falls then lands then goes idle; poke wakes a sleeping cat and
    toggles sit and stand on an awake one; `nap()` puts it to sleep.
  - Done when: tests pass.

- [ ] **9. Save and restore**
  - Why: the same cat comes back after a restart (spec section 10).
  - Files: `deskcat/store.py`, `tests/test_store.py`.
  - Steps: one JSON file (name, energy, position, first-run date, saved-at
    time, version); written to a temp file then renamed; a missing or broken
    file gives defaults. Name is the only setting in v1. Location:
    `data/state.json` in the repo for now (git-ignored).
  - Tests (pytest `tmp_path`): round trip; broken JSON gives defaults; wrong
    types are ignored; write is atomic (no partial file on failure).
  - Done when: tests pass.

- [ ] **10. macOS window**
  - Why: the first thing visible on screen.
  - Files: `deskcat/macos/__init__.py`, `deskcat/macos/window.py`, `tests/test_macos_window.py`.
  - Steps: borderless, clear, non-opaque, floating-level `NSPanel` with the
    non-activating style (a plain `NSWindow` may bring the app to the front
    when clicked, which would take keyboard focus), on all Spaces, no shadow;
    a view that draws one RGBA frame scaled 2x without smoothing;
    `show_frame(rgba)`, `move_to(x, y)`.
  - Tests: with a fake `AppKit` module in `sys.modules`, the panel is created
    with the right style, level and flags, and `move_to` sets the frame origin.
  - Done when: tests pass. Nothing can be launched yet; the first look on a
    real screen is in item 11.

- [ ] **11. App loop**
  - Why: makes the cat move.
  - Files: `deskcat/loop.py`, `deskcat/macos/app.py`, `deskcat/__main__.py`,
    `tests/test_loop.py`, `tests/test_macos_app.py`.
  - Steps: put everything that is not macOS-specific into `deskcat/loop.py`
    (plain Python: restore, tick, push frame and position to "a window", pick
    the timer rate, save), so item W2 reuses it. `deskcat/__main__.py` picks
    the layer from `sys.platform` and says so plainly on a system with no
    layer yet; until W2 that is the message Windows gets. Replace the
    placeholder in `deskcat/__main__.py` (it only prints a
    message, and `tests/test_launcher.py` checks that message) with the real
    start; make `run_cat.command` start the cat without a Terminal window
    staying open and without the closing "press any key" (detach, or a small
    `.app` wrapper). Accessory app (no Dock icon); at start, load the saved state and
    call `catch_up` with the time since it was saved; a timer at 10 fps (the
    animation speeds in `deskcat/sprites.py` are chosen to divide 10, and a
    test holds them to it; change both together) calls
    `Cat.tick`, pushes the frame and position to the window, drops to 1 fps
    while asleep; reads the visible screen frame for the world bounds; saves
    on quit and every minute.
  - Tests: with fakes, start restores the saved cat and applies the time away;
    one timer tick moves the window and updates the frame; the sleep rate is
    used while asleep; quit saves.
  - Done when: tests pass and, by hand, `python -m deskcat` shows the cat
    wandering and napping, clicks pass through the transparent parts, clicking
    the cat does not take typing away from the app in front, and a restart
    brings the cat back where it was.

- [ ] **12. Drag, drop and click**
  - Why: spec section 5, v1 part.
  - Files: `deskcat/macos/window.py`, `tests/test_macos_window.py`.
  - Steps: mouse down on the cat starts a drag after a small movement, the
    window follows the pointer, mouse up drops; a click without movement pokes.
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

- [ ] **W1. Windows window**
  - Why: the same cat on a Windows desktop.
  - Files: `deskcat/windows/__init__.py`, `deskcat/windows/window.py`,
    `tests/test_windows_window.py`.
  - Steps: a `tkinter` window with no border (`overrideredirect`), always on
    top (`-topmost`), and one key colour made see-through
    (`-transparentcolor`), which is expected to let clicks through the clear
    parts; draw the frame into a `PhotoImage` scaled 2x; the same
    `show_frame(rgba)` and `move_to(x, y)` as the macOS window, converting y
    from "height above the ground" to Windows screen coordinates. The key
    colour must be one no palette uses.
  - Tests: with a fake `tkinter` in `sys.modules`, the window gets the three
    settings above; `show_frame` paints clear pixels in the key colour;
    `move_to` sets the expected geometry; a palette containing the key colour
    is refused.
  - Done when: tests pass. First look on a real screen is in W2.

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
