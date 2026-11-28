# TODO checklist: desktop cat companion

Spec: `CAT_COMPANION.md`. One item per turn, in order. Each item is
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

- [ ] **2. Sprite format and the idle animation**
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

- [ ] **3. Remaining v1 sprites**
  - Why: v1 needs walk, sit, sleep, dragged, fall and land.
  - Files: `deskcat/sprites.py`, `tests/test_sprites.py`.
  - Steps: add walk (6), sit (2), sleep (4), dragged (2), fall and land (4) and
    an `ANIMATIONS` table: name, frames, frames per second, loops or not.
  - Tests: the table holds exactly the six v1 names with the frame counts from
    spec section 3; the format checks from item 2 run over all of them.
  - Done when: tests pass.

- [ ] **4. Animation player**
  - Why: turns elapsed time into "which frame is showing".
  - Files: `deskcat/animation.py`, `tests/test_animation.py`.
  - Steps: `Player.play(name)`, `Player.advance(seconds)`, `Player.frame`,
    `Player.finished` (one-shots stop on the last frame), `facing` left or right.
  - Tests: looping wraps; a one-shot stops and reports finished; a large time
    step skips frames correctly; playing the current animation does not restart it.
  - Done when: tests pass.

- [ ] **5. Energy need**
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
  - Steps: map state to animation (idle or sit, walk, sleep, dragged, fall);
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
    call `catch_up` with the time since it was saved; a timer at 10 fps calls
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
