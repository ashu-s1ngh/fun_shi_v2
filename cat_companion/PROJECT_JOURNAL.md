# Project journal

Append only. Newest entry at the bottom.

## 2026-11-28: idea and spec

- Picked a cat as the desktop companion (over slime, ghost, robot, original
  creature): it feels alive with few animations and its idle behaviour reads
  as natural.
- Wrote `CAT_COMPANION.md`: everything the cat should have, with a v1 subset.

## 2026-11-28: item 1, project setup

- Chose the stack: Python 3.15 with PyObjC (AppKit). Reasons and the options
  turned down are in `PROJECT_WALKTHROUGH_AND_LESSONS.md` section 2.
- Checked the one real risk first: PyObjC 13.1 installs on Python 3.15.2 and
  `AppKit` imports with the window, status bar and bitmap classes present.
- Created `.venv` (inside the repo), `requirements.txt`, `requirements-dev.txt`,
  `pytest.ini`, `.gitignore`, the empty package `deskcat/` and two tests.
- Wrote `TODO_CHECKLIST.md` with 14 v1 items.
- Tests: 2 passed.
- Not done: no window, no art, nothing visible yet. Nothing committed.

## 2026-11-28: item 1b, independent review and fixes

- A separate agent with no background on the project reviewed every file
  (read only). 13 findings plus a few minor ones. Each was re-run here before
  being accepted; all held.
- Code and config fixes: temp folder really inside the repo during tests;
  the boundary test now imports every logic module and has a test proving it
  can fail; it no longer depends on the working directory; `/data/` anchored;
  PyObjC marked macOS-only.
- Check of the new guard: a scratch `deskcat/_mutant.py` with `import AppKit`
  made the suite fail (1 failed, 3 passed); removed afterwards.
- Plan and spec fixes: listed in `TODO_CHECKLIST.md` item 1b; causes and
  lessons in the walkthrough, section 6.
- Correction to the entry above: `deskcat/` is not empty, it holds `__version__`.
- Tests: 4 passed, with the `TMPDIR` prefix, without it, and with `PYTHONSAFEPATH=1`.
- Not checked: whether a non-activating panel keeps keyboard focus in the app
  in front, whether Do Not Disturb can be read, and which permission window
  perching needs. None can be checked before there is a window.
- Nothing committed. The review agent is idle and nothing is running.

## 2026-11-28: more features written into the spec

- Added five groups to `CAT_COMPANION.md`, all marked later, none in v1:
  home (furniture, hide and peek, paw prints), a cat of its own (personality,
  growth, bond), hunting (laser dot, butterfly), reacting to the day
  (greeting, bedtime, quiet in calls, tap along, sway), keepsakes (diary,
  photo, achievements).
- Folded them into the existing sections (3, 4, 5, 6, 7, 9, 10, 13) so the
  section numbers the checklist refers to did not move.
- Decisions: bond never goes down; personality is rolled once and saved;
  tap along and sway must work without seeing what is typed or heard, or they
  are dropped; bedtime and greeting use poses only.
- Cost noted: growth needs a second, kitten-sized set of the six core
  animations (22 frames), the largest art item added.
- Not checked: what macOS allows for camera or microphone in use, key-press
  counting and music playing. Written as unchecked in the spec.
- Docs only; no code changed. Tests: 4 passed.

## 2026-11-28: item 1c, one-click launcher

- Asked for "a bat file or something". This machine is a Mac, where the
  double-click equivalent is a `.command` file: `run_cat.command`.
- It changes to its own folder, keeps temp files in `.venv/tmp`, creates
  `.venv` and installs `requirements.txt` if `.venv` is missing, then runs
  `python -m deskcat`.
- There is nothing to show yet, so `deskcat/__main__.py` is a placeholder
  that prints "the cat has no window yet" and exits 0. Item 11 replaces it.
- The launcher waits for a key before closing, on success and on error, so
  the message can be read whatever Terminal's close setting is. Item 11 is to
  remove that and the Terminal window once there is a real cat.
- Checked: run from a different folder (prints the message, exit 0); a fake
  failing Python gives the error text and exit 1; syntax check; executable bit.
- Not checked: the double-click in Finder and the first-run setup (needs
  internet and a folder without `.venv`).
- Note: the cat is Mac-only as designed (PyObjC), so a Windows `.bat` would
  have nothing to run.
- Tests: 7 passed. Nothing committed.

## 2026-11-28: item 1d, Windows launcher and Windows in the plan

- Asked for a launcher for Windows too. A `.bat` alone would start a cat that
  can never show a window there, so the target changed: macOS and Windows.
- Interrupted once: the Mac went offline before the first file was written;
  nothing had changed, and the work was redone when it came back.
- `run_cat.bat`: own folder, temp files in `.venv\tmp`, first-run setup with
  `py -3` or else `python`, run, wait for a key on success and on error.
  Written with labels and `goto` instead of nested brackets, which are easy
  to get wrong in batch files.
- `.gitattributes`: `.bat` always CRLF, `.command` always LF.
- `requirements.txt` already marked PyObjC as macOS-only (from the review),
  so the install step works on Windows and installs nothing extra.
- Boundary test: also bans tkinter and ctypes in the logic, skips
  `deskcat/windows/`; renamed `test_logic_modules_load_no_window_libraries`.
- Plan: items W1 to W3 (Windows window, loop, drag and menu) added before
  item 14; item 11 now puts the shared loop in `deskcat/loop.py`; item 2
  limits colours to fully opaque or fully clear; item 7 fixes one coordinate
  rule. Windows layer: tkinter, reasons in the walkthrough section 2.
- Checks: scratch logic modules importing tkinter, ctypes and AppKit each
  failed the suite; a `.bat` with Unix line endings and one with a label
  removed each failed the suite.
- Not checked: the `.bat` has never been run, and every statement about how
  tkinter behaves on Windows is from memory. Needs a Windows PC.
- Tests: 11 passed. Nothing committed.

## 2026-11-28: background check

- Asked to stop anything running in the background. Checked: no background
  commands or monitors, no routines in this chat, the review agent finished
  long ago and is not running, and no process from this repo exists apart
  from the Ink session itself. Nothing needed stopping.

## 2026-11-28: promise check

- Asked to fulfil any open promises. One was made in this project (add
  `run_cat.bat`, its tests and the Windows steps once the Mac was back
  online) and it was kept in item 1d. None is open. The unticked items in
  `TODO_CHECKLIST.md` are the plan, not promises; none was started.

## 2026-11-28: item 2, sprite format and idle frames

- Done in a second copy of the repo (`fun-shi-alt`), which had no `.venv`;
  set it up with the commands in the walkthrough section 4.
- Before any change the suite showed 1 failure: `run_cat.command` was not
  marked as runnable in this copy (the sync commit stored it as a plain
  file). Set the mark again with `chmod +x`; 11 passed.
- `deskcat/sprites.py`: a frame is a tuple of 32 strings of 32 characters;
  `ORANGE_TABBY` has clear plus 6 opaque colours; `mirror`, `to_rgba`; the
  standing cat faces right with its face to the viewer, tail up at the left.
- `IDLE`: standing, tail tip right, eyes shut, tail tip left. The three
  variants are the standing frame with 2 to 4 rows replaced, so the cat is
  drawn once.
- Looked at it: drew the 4 frames and a mirrored one to a picture inside
  `.venv/tmp` (deleted afterwards). They read as a cat.
- Checks: a half-clear colour, a short row, an unknown character and a
  `mirror` that flips top to bottom each failed the suite.
- Tests: 31 passed, with and without the `TMPDIR` prefix. Nothing committed.

## 2026-11-28: item 3a, walk frames and the animation table

- Item 3 was 18 frames in five poses. Split into 3a (walk and the table),
  3b (sit, sleep) and 3c (dragged, fall and land); only 3a done this turn.
- `WALK`: 6 frames. Only rows 28 to 31 (the lower legs) differ from the
  standing frame. The two outer legs move together and the two inner legs
  move together, half a cycle apart: three frames on the ground sliding
  back, three lifted one pixel and swinging forward. A near leg is drawn
  over a far one where they cross.
- `Animation(frames, fps, loops)` and `ANIMATIONS`: `idle` at 2 frames a
  second, `walk` at 8, both looping.
- Tests now take their frames from the table, so every animation added to
  it gets the format checks. New: frame counts match spec section 3, frames
  within one animation differ, idle and walk stand on the bottom row, walk
  changes only the lower legs.
- Looked at it: drew the 6 frames to a picture inside `.venv/tmp` (deleted
  afterwards). It reads as walking.
- Checks: a short walk row, an unknown character in a walk frame and a walk
  with 5 frames each failed the suite.
- Tests: 57 passed, with and without the `TMPDIR` prefix. Nothing committed.

## 2026-11-28: item 3b, sit and sleep frames

- `SIT`: 2 frames. A new pose: head as in standing, back sloping down to
  the left, a thigh, two front legs, tail lying on the ground. The second
  frame lifts the tail tip (4 rows differ).
- `SLEEP`: 4 frames. A new pose: lying down, head on the front paws, eyes
  shut, tail along the front. The back rises one pixel on frames 2 and 4
  (a breath every two frames); a "zzz" grows: none, small, small and
  medium, all three.
- The first small "z" was 3 pixels wide and read as an "I"; the letters are
  now 4, 5 and 6 pixels wide.
- The letters were first drawn in the outline colour and almost vanished on
  a dark background; they now use the stripe colour, which shows on dark
  and on light.
- Both added to `ANIMATIONS` at 1 frame a second, looping (the app loop
  drops to 1 tick a second while the cat sleeps, so more would not show).
- Mirroring a sleep frame turns the letters backwards. Item 8 now says
  sleep is shown facing right only.
- Tests: the table checks picked up the 6 new frames by themselves. New:
  idle, walk, sit and sleep touch the bottom row; sit changes only the
  tail and has open eyes; sleep has no eye colour, the back is up on
  frames 2 and 4 only, and the letters grow every frame.
- Checks: sleeping with open eyes, a "zzz" that stops growing, a short sit
  row and a sit with 4 frames each failed the suite.
- Tests: 83 passed, with and without the `TMPDIR` prefix. Nothing committed.

## 2026-11-28: item 3c, dragged, fall and land frames

- Decision: a fall lasts as long as the drop is high, so one 4-frame
  animation cannot fit it. "Fall and land" is now two entries in the table:
  `fall` (2 frames, loops) and `land` (2 frames, plays once). The player in
  item 4 needs nothing new for this. The table has seven names; the spec
  row still adds up to 4 frames. Items 4 and 8 and the spec table say so.
- `DRAGGED`: 2 frames. A new pose seen from the front: head on top, cream
  belly, front legs hanging at the sides, hind legs and tail hanging down.
  The lower hind legs and the tail swing one pixel left, then right.
- `FALL`: 2 frames made from the standing frame: eyes one row taller, legs
  thrown out to the sides (wide, then half as wide), tail middle then left,
  nothing on the bottom row.
- `LAND`: 2 frames made from the standing frame by a small helper,
  `_crouched`, that moves the cat down and shortens the legs: down 3 rows
  with eyes shut, then down 1 row.
- Speeds: dragged 4 frames a second, fall and land 8.
- Looked at it: all six frames on a light and a dark background (pictures
  inside `.venv/tmp`, deleted afterwards).
- Checks: a looping land, dragged missing from the table, a falling cat
  with feet on the bottom row, a falling cat with normal eyes, a land that
  does not rise and a short dragged row each failed the suite.
- A false alarm on the way: after the last check the suite still showed 1
  failure although the file was back to normal. Python had kept its saved
  copy of the changed file, because the change and the undo had the same
  size and happened within one second. Deleting that saved copy fixed it.
- Tests: 110 passed, with and without the `TMPDIR` prefix. Nothing
  committed. All v1 art is drawn: 22 frames in 7 animations.

## 2026-11-28: item 4, animation player, and the preferences file

- `PREFERENCES.md`: asked for one file with every rule and preference given
  so far. Written at the repo root in 11 short sections (replies, size of a
  turn, tests, where things live, living docs, history, decisions, agents,
  background work, online lookups, this project). Updated whenever a rule
  is added or changed. The checklist header points to it.
- `deskcat/animation.py`: `Player` keeps the name of the animation and the
  time spent in it; the frame is worked out from that time when asked.
  Looping animations wrap; a play-once animation stays on its last frame
  and reports `finished` once that frame has had its full time.
- `play` with the name already playing does nothing; another name starts
  at its first frame; an unknown name raises `KeyError` and leaves the
  player as it was.
- `facing` is `LEFT` or `RIGHT`; `frame` is mirrored when facing left; any
  other side raises `ValueError`.
- Found while writing the tests: ten steps of 0.1 second add up to a hair
  under 1 second, so a frame change due at exactly 1 second came one tick
  late. A tiny allowance in the step count fixes it; a test covers it.
- Tests use a made-up table of one-row frames, so they do not depend on
  the art; one more test plays every real animation to its end.
- Checks: no allowance, `play` always restarting, a play-once that wraps,
  left not mirrored, time allowed to go backwards, `finished` one frame
  early and an unknown name half-applied each failed the suite (run with
  `-B`, as learned in item 3c).
- Tests: 124 passed, with and without the `TMPDIR` prefix. Nothing committed.

## 2026-11-28: item 5, energy need

- `deskcat/needs.py`: `Energy`, a value from 0 to 100. `tick(seconds,
  asleep)` lowers it by 2 a minute awake and raises it by 10 a minute
  asleep; `catch_up(seconds_away)` counts time with the app closed as
  sleep. Time that is zero, negative or not a number changes nothing.
- The two rates are guesses: about 40 minutes awake from full to the
  "always sleeps" line at 20, and a 3-minute nap gives back 30.
- Checks: no clamp, time allowed to go backwards, absence draining energy,
  a rate per second, a not-a-number value accepted and not-a-number seconds
  accepted each failed the suite.
- Tests: 137 passed at this point.

## 2026-11-28: item 5b, blind review and its fixes

- Asked for an agent that knows nothing about the project to check for
  errors and bugs. Started one (`reviewer`), with the folder, the test
  command and the hard rules only. It changed nothing and has finished.
- 12 findings. Each was run again here first; all 12 were real. The table
  is in the walkthrough section 10.
- Player: an endless or huge time step raised an error and left the player
  broken; ten-per-second ticking went one tick late after 13,425 ticks at
  8 frames a second. Both fixed by keeping the clock within one run of the
  animation. Afterwards: 0 late frames in 2,000,000 ticks for every
  looping animation. `Player(None)` and an animation with no frames or no
  speed are now refused.
- Energy: `value` is checked every time it is set, not only at the start.
- Sprites: a row number outside the frame is refused. Walk, fall and land
  now 10 frames a second, dragged 5: at 8, every fifth tick showed the same
  frame twice.
- Tests: content checks for idle and dragged; the boundary check also reads
  the source for imports inside functions; 50,000-tick run for the player.
- pytest: its default output capture opened two temp files before
  `tests/conftest.py` loaded, so in the system temp folder. That means the
  earlier runs "without the `TMPDIR` prefix" each opened two short-lived
  temp files outside the repo. `pytest.ini` now sets `--capture=sys`;
  counted 2 such files before and 0 after. Those runs are no longer needed
  and no longer done.
- Walkthrough corrected: macOS and Windows; `needs.py` listed; the cause of
  the lost "can be run" mark; speeds.
- Not fixed in this item: the launcher findings (a failed install is never
  retried, no Python version check, the `.bat` misses negative exit codes).
  They are item 5c.
- Open for the owner: `run_cat.command` is stored in the last commit
  without its "can be run" mark; the fix lasts only once committed.
- Checks: clock not wrapped, huge time not capped, a broken animation
  accepted, any energy value accepted, a huge tick not capped, an unknown
  row ignored, walk at 8 a second and a window library imported inside a
  function each failed the suite. One check ("endless time accepted")
  passed, which showed the rule itself was not needed: endless time is now
  treated like any very long time.
- Tests: 156 passed. Nothing committed.

## 2026-11-28: background and promise check (second)

- Asked whether any automation or background task is running or exists,
  and to remove any; and to finish any promise left open.
- Checked: no background commands or monitors in this chat, no routines on
  the account, no process from this repo apart from the Ink session
  itself, no stash, no extra worktree, nothing in `.venv/tmp` but pytest's
  own cache. Nothing needed removing.
- The review agent (`reviewer`, item 5b) finished long ago and is not
  running. It remains as a finished record, kept so the same agent can be
  reused under the two-agent rule.
- Promises made in this chat: end every reply with a "Next" section (kept
  since it was asked); keep `PREFERENCES.md` current (no rule has been
  added or changed since it was written); check every review finding
  before fixing (done in 5b); decide the fall and land split and write it
  into items 4 and 8 (done in 3c). None is open.
- The unticked items in `TODO_CHECKLIST.md`, including 5c, are the plan,
  not promises; none was started.

## 2026-11-28: new checkout, two agents, items 5c and 6

- New checkout `fun-shi-dev`. Read `PREFERENCES.md` and followed it. Set up
  `.venv` inside the repo; one launcher test failed until `run_cat.command`
  got its "can be run" mark back (`chmod +x`, an uncommitted mode change, as
  in the other checkout). 156 tests passed.
- Asked to start the agents and give them tasks. Two were started, the only
  two there will be: `platform` (launchers and, later, the two window
  layers) and `logic` (the plain-Python cat logic). Each got one item and
  its own files, so they never edit the same file; the docs stay with the
  main chat. Both finished; neither is running.
- Item 5c, by `platform`: marker file `.venv/setup_done` written only after
  a successful install; Python 3.11 check before `.venv` is made; every
  check in the `.bat` compares `%errorlevel%` with 0; the bash syntax test
  skips without a Unix bash. 8 new tests, two of which run a copy of the
  bash launcher against a fake `python3` in a temp folder.
- Item 6, by `logic`: `deskcat/brain.py` with idle, wander and sleep, the
  hard rules for tired and rested cats, `wake()`, `nap()` and `arrived()`.
  60 new tests.
- Checked by the main chat, not taken on trust: read both changes, ran the
  suite, and broke four things on purpose (tired threshold, night doubling,
  marker written before the install, `.bat` back to `if errorlevel 1`);
  each failed the suite (6, 5, 2 and 1 tests) and was put back.
- Found by `platform`, not fixed: the `.bat` message for a failed `.venv`
  still advises installing Python 3.11. Added as item 5d.
- Not checked: the `.bat` on real Windows; either launcher with the real
  installer.
- Tests: 224 passed. Nothing committed.

## 2026-11-28: items 5d and 7, second round for the two agents

- Asked for `platform` on 5d and `logic` on 7. The same two agents were
  sent the work; no new one was started. Both finished; neither is running.
- Item 5d, by `platform`: both launchers now say "Could not create .venv in
  this folder. Check that the folder is not read-only, then start this
  again." The item first named only the `.bat`; the bash launcher got the
  same sentence because its old message gave no hint at all. 3 new tests,
  one of which runs the bash launcher with a fake `python3` whose `-m venv`
  fails.
- Item 7, by `logic`: `deskcat/world.py` with the coordinate rule (x to the
  right, y the height above the ground), `walk_toward`, `fall`, `move_to`
  and `set_bounds`. 50 new tests. Walk speed (60 points a second) and
  gravity (1500) are guesses until the cat is on screen; the tests read the
  speed from the constant and do not fix its value.
- Checked by the main chat: read both changes, ran the suite, and broke
  five things on purpose (walking past the target, the landing never
  reported, a cat in the air allowed to walk, `move_to` keeping the fall
  speed, the `.bat` message back to "Install Python 3.11"); each failed
  the suite (14, 7, 1, 1 and 1 tests) and was put back. A first try at the
  fall-speed break failed 13 tests for the wrong reason (it also broke
  making a world at all), so it was done again more narrowly.
- Not checked: the `.bat` on real Windows; a real read-only folder.
- Tests: 277 passed. Nothing committed.

## 2026-11-28: items 8 and 10, third round for the two agents

- Asked to continue with items 8 and 10 and to finish any promise left
  hanging. Promises: went back through the chat; none was open. What was
  said each round (check the agents' work, run the suite, update the docs)
  had been done, and the "Next" lists are information, not promises.
- The same two agents were sent the work; no new one was started. Both
  finished; neither is running.
- Item 8, by `logic`: `deskcat/cat.py`, one `Cat.tick(seconds, now)` over
  brain, world, energy and player, with `pick_up`, `drag_to`, `drop`,
  `nap`, `poke`, `catch_up` and `set_bounds`. 32 new tests. `drag_to` and
  the one-in-three sit after a walk were added by the main chat's brief,
  not by the checklist text; reasons in walkthrough section 15.
- Item 10, by `platform`: `deskcat/macos/window.py`, `CatWindow` with
  `show`, `show_frame`, `move_to` and `bounds`. 11 new tests against a
  fake `AppKit`. It chose the screen with the menu bar over the "main"
  screen (which is the one being typed on, so the cat would jump between
  monitors) and wipes the view before each draw; both accepted.
- Checked by the main chat: read both changes, ran the suite, imported
  `window.py` once under the real PyObjC in a child process (it loads; no
  window was made), and broke nine things on purpose: sleep mirrored, no
  landing, nap while busy, energy never rising in sleep, dragging a cat
  that is not held, hide-on-deactivate left on, the Dock height left out
  of `move_to`, a misspelt AppKit name, the non-activating style dropped.
  Each failed the suite (1, 6, 1, 1, 1, 1, 2, 2 and 1 tests) and was put
  back.
- Not checked: anything on a real screen. No window has been opened yet.
- Notes for items 11, 12 and W1 were added under those items.
- Tests: 320 passed. Nothing committed.

## 2026-11-28: the cat moves into its own folder

- The owner wants several companions and other small projects in this
  repo, one folder each, and asked for this whole project to be moved into
  a folder of its own.
- Moved everything of the cat's into `cat_companion/` (code, tests,
  launchers, `pytest.ini`, requirements, spec, checklist, walkthrough and
  this journal). `PREFERENCES.md`, `.gitattributes` and a shared
  `.gitignore` stay at the top; `/data/` is now ignored by
  `cat_companion/.gitignore`. Earlier entries in this journal name paths
  as they were then, at the top of the repo; they are left as written.
- Plain move, nothing staged or committed. The old `.venv` was deleted and
  a new one made inside `cat_companion/`. `REPO_ROOT` in the tests was
  renamed `PROJECT_ROOT`.
- `PREFERENCES.md` gained the rule (one folder per project, each with its
  own `.venv` and living docs); the checklist and walkthrough now point to
  `../PREFERENCES.md`. Reasons in walkthrough section 17.
- Tests: 320 passed from inside `cat_companion/`. Nothing committed.

## 2026-11-28: items 9 and W1, fourth round for the two agents

- Asked to continue. The same two agents were sent the work, with the new
  folder; no new one was started. Both finished; neither is running.
- Item 9, by `logic`: `deskcat/store.py` with `State`, `load`, `save` and
  `seconds_away`. 73 new tests. Its own additions, accepted: the first-run
  date is filled in when missing, `save` leaves the state it is given
  alone, energy is checked by the `Energy` class, the file is plain ASCII.
- Item W1, by `platform`: `deskcat/windows/window.py`, the Windows twin of
  the macOS window, against a fake `tkinter` and a fake Windows call. 18
  new tests. This Mac's Python has no working `tkinter`, so the guard
  against misspelt names reads tkinter's own source file (in the Python
  install, outside the project folder, read only) instead of importing it.
  Nothing in this item has run on Windows.
- Checked by the main chat: read both changes, ran the suite, and broke
  nine things on purpose: the temp file left behind, `NaN` let through, a
  negative time away, writing straight onto the real file, the Windows y
  conversion, the see-through setting dropped, a hole-coloured pixel
  allowed, the wrong work-area constant, a misspelt `tkinter` method. Each
  failed the suite (2, 4, 1, 7, 2, 1, 2, 1 and 2 tests) and was put back.
- Item 11 was split into 11a (the loop, plain Python), 11b (macOS app and
  the real start), 11c (launcher without a Terminal window) and 11d (the
  owner's first look on a real screen): as one item it was too much for a
  turn and mixed both agents' files.
- Not checked: anything on Windows; anything on a real screen.
- Tests: 411 passed from inside `cat_companion/`. Nothing committed.

## 2026-11-28: background check (third)

- Asked to close and delete any stray background task or automation.
- Checked: no background command or monitor in this chat; no routine on
  the account; no stash and no extra worktree; no process started from
  this repo apart from the Ink session itself; nothing in `.venv/tmp` but
  pytest's own cache; no `data/` folder and no temp file left by a test.
- The two agents (`logic`, `platform`) are finished and not running. They
  remain as finished records so the same two can be reused.
- One test run was going on the machine at the time; it belongs to
  another project (`alfred-core`) and another chat, so it was left alone.
- Nothing needed removing.

## 2026-11-28: closing this chat

- Asked whether any promise was left hanging (none) and then to start
  finishing up the chat. No new checklist item was started.
- State at the close: 411 tests pass from inside `cat_companion/`. Done:
  items 1 to 10 and W1 (with 1b to 1d, 3a to 3c, 5b to 5d). Open, in
  order: 11a (the loop), 11b (macOS app and the real start), 11c (launcher
  without a Terminal window), 11d (the owner's first look on a real
  screen), 12, 13, W2, W3, 14.
- Next in line: `logic` on 11a and `platform` on 12, which does not need
  11a. Neither was sent.
- Nothing is committed. Against the last commit, git shows 21 old paths
  as deleted, `cat_companion/` as new, and `.gitignore` and
  `PREFERENCES.md` as changed. Once the owner commits, `run_cat.command`
  is stored with its "can be run" mark, which settles the open point from
  item 5b.
- Still unchecked, all waiting for the owner: anything on a real screen
  (no window has been opened; item 11d), anything on Windows, and either
  launcher with a real install.
- The two agents (`logic`, `platform`) are finished and not running. They
  live in this chat only: another chat cannot reach them.
- `PREFERENCES.md` gained three lines the owner's standing rules already
  held but the file did not say: the "Next" section is information, not a
  promise; each round names which task goes to which agent; and the two
  agents' names and roles here.
- Nothing is running: no background command, monitor or routine.

## 2026-11-28: new checkout `fun-shi-main`, a round stopped by a full disk

- `PREFERENCES.md` read and followed here; nothing in it was changed.
- Setup: `cat_companion/.venv` made in this checkout, 411 tests pass. The
  only change in the tree is the "can be run" mark on `run_cat.command`.
- Asked for the next round: `logic` on 11a (the loop) and `platform` on
  item 12 (drag, drop and click). Both agents were started in this chat
  (the two from the earlier chat cannot be reached from here).
- Neither item was done. The Mac's disk filled up while the agents were
  still reading; every command failed with "No space left on device" in
  Ink's own folder, which is outside the repo and was left alone. Checked
  afterwards: no file was written or cut short.
- Designs agreed for the retry, nothing built yet. 11a: `Loop(window,
  path, rng)` with `start`, `tick`, `quit`, `screen_changed`, `rate`,
  `cat`, `refresh`; a gap of more than 2 seconds between ticks counts as
  rest. 12: the drag-or-click rules go into a plain `deskcat/hand.py`
  (`Hand(cat)` with `press`, `move`, `release`) so W3 reuses them, and the
  macOS window gets `set_hand(hand)`.
- The disk had about 1.8 GB free when this was written. Nothing is
  running; nothing is committed.

## 2026-11-28: items 11a and 12, fifth round for the two agents

- The round that the full disk stopped was run again, with the same two
  agents and the designs they had already settled on.
- 11a by `logic`: `deskcat/loop.py` and `tests/test_loop.py` (30 tests).
  `Loop(window, path, rng)` restores the cat, ticks it by the clock values
  it is handed, pushes frame and position to the window, says which rate
  the timer should run at, saves once a minute and on quit, and keeps the
  cat running through a failed save or an unreadable screen.
- 12 by `platform`: `deskcat/hand.py` and `tests/test_hand.py` (11 tests),
  the mouse methods and `set_hand` in `deskcat/macos/window.py` (6 new
  tests), and the twin test in `tests/test_windows_window.py`, which now
  allows `set_hand` on macOS only until W3.
- Checked by me after reading both diffs: the full suite, 458 pass (411
  before). Five deliberate breaks, each caught and undone. The view class
  loads under the real PyObjC and answers to the four mouse methods (no
  window, no app). A run of loop and hand together with a fake window:
  picked up, carried, dropped in the air, fell, landed, saved.
- Found on the way: with no screen attached, `NSScreen.screens()[0]` ends
  the whole process. It is older than this round (item 10). Written up as
  the new item 10b.
- Item 12's "works by hand" could not be done (there is no app yet); its
  list of things to look at is now in 11d.
- Docs: checklist (11a and 12 ticked, 10b added, notes under 11b, 11d,
  13, W2, W3), walkthrough sections 3, 20 and 21.
- Nothing is running. Nothing is committed.

## 2026-11-28: items 10b and 11b, sixth round

- Asked for the first two open items. Both are window-layer work, so
  `platform` did them one after the other; `logic` had nothing this round.
- 10b: with no screen attached the macOS window now raises `OSError`
  instead of ending the process (`deskcat/macos/window.py`, 4 new tests,
  one of them against the real AppKit in a child process). 462 passed.
- 11b: `deskcat/macos/app.py` (the app, the timer, the driver that the
  mouse and the notifications call) and the real `deskcat/__main__.py`,
  which starts the cat on macOS. 21 tests in `tests/test_macos_app.py`,
  one changed in `tests/test_launcher.py`. 483 pass.
- Checked by me after reading both diffs: the full suite; six deliberate
  breaks, each caught and undone; and one real start with no screen
  attached, in a child process with a time limit: the real app and panel
  were made, it printed "The cat could not start: no screen is attached,
  so there is nowhere to put the cat." and ended with code 1. No save file
  was written, nothing stayed running.
- Not checked: anything with a screen. That is 11d, the owner's first
  look, and its list grew by the points from 11b.
- Side effect outside the repo: the no-screen crash was produced on
  purpose four times in child processes (see walkthrough section 22);
  macOS may have written a crash report for each.
- Docs: checklist (10b and 11b ticked, notes under 11c, 11d, 13, W2),
  walkthrough sections 3, 4, 22 and 23.
- Nothing is running. Nothing is committed.

## 2026-11-28: items 11c and 13a, seventh round

- Asked to do the open items before any review. Item 13 was split into
  13a (what the menu holds and does, and the cat's name, in plain Python)
  and 13b (the macOS menu itself), so that both systems share one list.
- 11c by `platform`: `run_cat.command` starts the cat on its own (own
  session, output to `data/cat.log`, process number in `data/cat.pid`),
  ends without a key press when the cat lives, shows the log when it ends
  at once, starts no second cat, and offers to put a running cat away.
  9 new tests in `tests/test_launcher.py`.
- 13a by `logic`: `deskcat/menu.py` (`Entry`, `ENTRIES`, `Menu`),
  `Loop.name` and `Loop.rename`, and one rule for a name in
  `store.clean_name`. 18 tests in `tests/test_menu.py`, 12 new in
  `tests/test_loop.py`, 34 new in `tests/test_store.py`.
- Checked by me after reading both diffs: six deliberate breaks. Five
  were caught. One was not: with the "not enabled" check removed every
  test still passed. I added a test for it (three cases); it now fails
  with the check removed. Full suite: 555 pass.
- Real check, with no screen attached: the whole launcher was run once.
  Setup found everything installed and wrote `.venv/setup_done`; the cat
  ended at once; the launcher showed the reason from the log and ended
  with code 1. `data/` was deleted afterwards; no process stayed.
- Not checked: anything with a screen (11d, whose list grew again).
- Docs: checklist (11c and 13a ticked, 13 split, notes under 11d, 13b,
  W3), walkthrough sections 3, 4, 24 and 25.
- Nothing is running. Nothing is committed.

## 2026-11-29: items W2a and 13b, eighth round

- Asked for 13b and the shared driver. They were done one after the
  other, because 13b builds on the driver.
- W2a by `logic` (split off W2): `deskcat/driver.py`, the part of the
  macOS app that is not tied to macOS, plus the menu choice. 30 tests in
  `tests/test_driver.py`. `Menu.choose` now takes the clock, so a rename
  is stamped with the time it was typed. 586 passed.
- 13b by `platform`: `deskcat/macos/menu.py` (the menu at the right click
  and in the menu bar, the name window), `set_menu` on the macOS window,
  `deskcat/macos/app.py` switched to the shared driver, and the
  launcher's last line naming Quit. 17 tests added, 6 app tests dropped
  as now held by `tests/test_driver.py`. 597 pass.
- Checked by me after reading both diffs: the full suite; six deliberate
  breaks, each caught and undone; the real start with no screen (plain
  sentence, code 1); and a real `NSMenu` built by `CatMenu` in a child
  process: Feed and Play greyed out, choosing Sleep reaches the driver,
  a greyed-out item does nothing. No window, no menu bar item and no
  name window were made.
- Item 13 is ticked with 13b; its "works by hand" is in 11d's list.
- Docs: checklist (W2a, 13b and 13 ticked, notes under 11d, W2, W3),
  walkthrough sections 3, 26 and 27.
- Nothing is running. Nothing is committed.

## 2026-11-29: background check (fourth)

- Asked to close or delete anything in the background, scheduled tasks
  included. Looked at routines for the whole account, at this chat's
  background commands and monitors, at the two agents and at processes.
- Found nothing of this project: no routine anywhere, no background
  command, no monitor, no cat or launcher process, no `data/` folder. The
  two agents (`logic`, `platform`) are finished and not running.
- One test run was going on the machine; it belongs to another project
  (`alfred-try`) and another chat, so it was left alone.
- Nothing needed removing.

## 2026-11-29: closing this chat (`fun-shi-main`)

- Asked to start wrapping up. No new checklist item was started.
- State at the close: 597 tests pass from inside `cat_companion/`. Done
  in this chat: 10b, 11a, 11b, 11c, 12, 13 (13a and 13b) and W2a. With
  that the macOS cat is complete in code: it starts from
  `run_cat.command` or `python -m deskcat`, wanders and naps, can be
  dragged and clicked, has its menu at a right click and in the menu
  bar, can be renamed, and saves.
- Open, in order: 11d (the owner's first look on a real screen; its list
  in the checklist holds every claim about a real screen made from 11a
  to 13b), W2 (Windows app), W3 (Windows mouse and menu), 14 (v1 check
  against the spec). Item 11 is ticked with 11d.
- Next in line: `platform` on W2. No plain-Python item is left for
  `logic`; a read-only review of items 12, 11b, 11c and 13b by `logic`
  was named as its next task. Neither was sent.
- Nothing is committed. Against the last commit (c72bd7c), git shows 11
  files changed and 12 new ones, all inside `cat_companion/`:
  `deskcat/driver.py`, `hand.py`, `loop.py`, `menu.py`,
  `deskcat/macos/app.py`, `deskcat/macos/menu.py` and their six test
  files are new. `run_cat.command` also carries its "can be run" mark,
  which only a commit by the owner keeps.
- Still unchecked: anything with a screen attached (this session has
  none), anything on Windows, and a first-run setup over the internet.
- The two agents (`logic`, `platform`) are finished and not running. The
  ones used here were started in this chat; another chat cannot reach
  them.
- `PREFERENCES.md` was read and followed; no rule was added or changed
  in this chat, so the file is as it was.
- Nothing is running: no background command, monitor or routine. No
  `data/` folder is left from the real launcher checks.

## 2026-11-29: checkout `fun-shi-work`: setup, then W2 and 11e

- Read `PREFERENCES.md` (11 sections); nothing new, file not changed.
- Setup: `.venv` made inside `cat_companion/`, 597 tests passed (after
  `chmod +x run_cat.command`, which shows as a mode change). One real run
  of `run_cat.command` wrote `.venv/setup_done`; with no screen it said
  so and ended, and the `data/` folder it made was deleted.
- The owner asked for 11d and W2, side by side, by two agents, never
  more than two. Started `logic` and `platform` in this chat (the earlier
  ones live in another chat and cannot be reached); they are the only
  two and are reused from here on.
- 11d needs eyes on a screen and this session has none, so the look
  stays with the owner. What can be done without a screen was split off
  as 11e and given to `logic`. The launcher part of W2 was split off as
  W2b.
- W2, by `platform`: `deskcat/windows/app.py` (the Tk main loop, the
  timer for the driver, a look at the work area once a second, one way
  out with one save), `tk_root` in the Windows window module, a `win32`
  branch in `python -m deskcat`. 24 new tests. Never run on Windows.
  Decisions in walkthrough section 28.
- 11e, by `logic`, read only: 11d's list is 43 claims; 34 backed, 3 not
  as the list said (put right in 11d and 11c), 6 need a screen. Table in
  walkthrough section 29.
- Checked by the main chat: read the whole diff; the suite; six things
  switched off in the Windows app, `__main__` and `tk_root`, all caught
  by tests and undone; each of `logic`'s findings run again and found
  true.
- New open items from 11e: 10c, 11f, 13c, 13d. Notes added under 11d,
  W2b and W3.
- Tests: 621 passed.
- Open, in order: 11d (the owner), 10c, 11f, 13c, 13d, W2b, W3, 14.
- Nothing is committed. Nothing is running; no temp files are left.

## 2026-11-29: items 13c and W2c; a rule made stricter

- The owner asked for 13c by `platform` and a read-only review of W2 by
  `logic`, and for an edit to the preferences: a task that gets even a
  little too big is split into small ones, one at a time, never
  everything in one run. Written into `../PREFERENCES.md` section 2.
- The review was written into the checklist as item W2c before it went
  out. Both went to the same two agents (reused, not started again).
- 13c, by `platform`: one test in `tests/test_macos_menu.py`. With the
  guard removed it is the one test that fails; the code is unchanged.
- W2c, by `logic`, read only: 9 findings. The timer and save logic held
  in every order that could be run. Two test gaps and one way for an
  error to get out and skip the save became items W2d and W2e. Closing
  the console window most likely does not save (from memory): decided
  to write no code for it, reason in walkthrough section 30; the claim
  under W2 is put right and nine lines were added to its by-hand list.
- Noticed by `platform` on the way: no test makes the name window fail.
  Checked by the main chat and written as item 13e.
- Checked by the main chat: the new test fails with the guard removed;
  both W2c gaps (two lines swapped, 23 tests still pass) seen again;
  every file put back and its hash compared.
- Tests: 622 passed.
- Open, in order: 11d (the owner), 10c, 11f, 13d, 13e, W2d, W2e, W2b,
  W3, 14.
- Nothing is committed. Nothing is running; no temp files are left.

## 2026-11-29: items W2e and 13e

- The owner asked for W2e by `platform` and 13e by `logic`, with a
  reminder of what to do with a longer task. W2e was cut in two before
  it went out: W2e (an error while an error is shown) and the new W2f
  (a main loop that fails must still save), which was not started.
- W2e, by `platform`: in `own` of `deskcat/windows/app.py` the error is
  now shown inside a guard, after quit is asked. One new test holds the
  guard and the order.
- 13e, by `logic`: one test in `tests/test_macos_menu.py`: a name window
  that fails lets the error out, gives the keyboard back and can be
  asked again. The code is unchanged.
- Checked by the main chat: both diffs read; each new test fails with
  its defence switched off (showing unguarded; show first, then quit;
  the `finally` skipping errors); every file put back and compared.
- Tests: 624 passed.
- Open, in order: 11d (the owner), 10c, 11f, 13d, W2d, W2f, W2b, W3, 14.
- Nothing is committed. Nothing is running; no temp files are left.

## 2026-11-29: items W2f and 11f

- The owner said to carry on with the round that was named. 11f was cut
  in two before it went out: 11f (a test for "the cat did not go away")
  and the new 11g (the launcher with `PYTHONSAFEPATH=1`), not started.
  What W2f does with the main loop's error was decided and written into
  the item first.
- W2f, by `platform`: at the end of `run()` in `deskcat/windows/app.py`
  the save is in a `finally` after the main loop; the main loop's error
  goes on up. Two new tests.
- 11f, by `logic`: one test in `tests/test_launcher.py` with a fake cat
  that ignores the plain `kill`; the launcher is unchanged.
- Checked by the main chat: both diffs read; the new tests fail with
  their defences switched off (the `finally`, the guarded destroy, the
  error swallowed, the launcher's check); every file put back and
  compared; no process left.
- Tests: 627 passed.
- Open, in order: 11d (the owner), 10c, 11g, 13d, W2d, W2b, W3, 14.
- Nothing is committed. Nothing is running; no temp files are left.

## 2026-11-29: items 10c and W2d

- The owner asked for 10c by `platform` and W2d by `logic`. Both were
  small as written, so neither was split.
- 10c, by `platform`: `panel.setCanHide_(False)` in the macOS window;
  three existing tests widened. The real panel made with no screen now
  answers False to `canHide()`. Whether "Hide Others" then leaves the
  cat alone is still unseen (11d, step 9).
- W2d, by `logic`: one test in `tests/test_windows_app.py`: a taskbar
  that moves while the cat starts is seen a second later. The code is
  unchanged.
- Checked by the main chat: both diffs read; the tests fail with the
  line taken out and with the two lines swapped; the real panel asked
  again; every file put back and compared.
- Tests: 628 passed.
- Open, in order: 11d (the owner), 11g, 13d, W2b, W3, 14.
- Nothing is committed. Nothing is running; no temp files are left.

## 2026-11-29: items 11g and W2g; W2b cut into nine

- The owner said to start the next round. `logic`'s read-only look at
  the Windows launcher was written into the checklist as item W2g
  before it went out.
- 11g, by `platform`: `run_cat.command` puts its folder first on the
  cat's `PYTHONPATH` and keeps what was there. One new test with three
  cases. A real run here with `PYTHONSAFEPATH=1` now reaches "no screen
  is attached"; the `data/` folder it made was deleted.
- W2g, by `logic`, read only: `run_cat.bat` does three of the macOS
  launcher's twelve steps. All Windows facts in the list are from
  memory.
- Decided from the list (walkthrough section 34): on Windows no process
  number and no `taskkill`; the cat keeps a file open to say it is
  there, goes when it finds a stop file, and writes its own log when it
  has no console. W2b was cut into W2h to W2p; none of them is started.
- Checked by the main chat: the 11g diff read; its test fails with the
  line taken out; the real run done again; the file put back and
  compared.
- Tests: 631 passed.
- Open, in order: 11d (the owner), 13d, W2h, W2i, W2j, W2k, W2l, W2m,
  W2n, W2o, W2p, W3, 14.
- Nothing is committed. Nothing is running; no temp files are left.

## 2026-11-29: background check (`fun-shi-work`)

- Asked to close and delete anything running in the background. Looked
  at this chat's background commands and monitors, at routines for the
  whole account, at the two agents and at processes.
- Found nothing: no background command, no monitor, no routine anywhere,
  no cat, launcher or test process, no `data/` folder. The two agents
  (`logic`, `platform`) are finished and not running.
- Nothing needed removing.

## 2026-11-29: closing this chat (`fun-shi-work`)

- Asked to start wrapping up and to finish any promise left open. None
  was open: the "Next" lists in the replies are information only. No new
  checklist item was started.
- State at the close: 631 tests pass from inside `cat_companion/` (597
  when this chat began).
- Done in this chat, in order: setup; W2 (the Windows app loop) and 11e
  (11d's list checked without a screen); 13c and W2c (review of W2);
  W2e and 13e; W2f and 11f; 10c and W2d; 11g and W2g (what the Windows
  launcher still needs). Walkthrough sections 28 to 34.
- With that the Windows cat starts and moves in code
  (`python -m deskcat` on Windows), never run on a PC; and seven gaps
  that the reviews found on macOS and Windows are closed.
- Open, in order: 11d (the owner's first look on a real screen; its
  item holds a 10-step list of what to look at first), 13d (paste in
  the name window), W2h to W2p (the Windows launcher in nine small
  parts; W2b is ticked with the last), W3 (Windows mouse and menu; big,
  to be cut up before any of it goes out), 14 (v1 check against the
  spec). Item 11 is ticked with 11d.
- Next in line, named and not sent: `platform` on W2k, `logic` on W2i.
- Nothing is committed. Against the last commit (0b5bac6), git shows 12
  files changed and 2 new ones: `deskcat/windows/app.py` and
  `tests/test_windows_app.py` are new; changed are `PREFERENCES.md` (one
  level up), the three docs, `deskcat/__main__.py`,
  `deskcat/macos/window.py`, `deskcat/windows/window.py`,
  `run_cat.command` (one line, and its "can be run" mark, which only a
  commit by the owner keeps) and four test files.
- Still unchecked: anything with a screen attached (this session has
  none), anything on Windows.
- `PREFERENCES.md` gained one rule in this chat (section 2: a task that
  is even a little too big is split and one part is done at a time).
- The two agents (`logic`, `platform`) are finished and not running.
  They were started in this chat; another chat cannot reach them and
  starts its own two once.
- Nothing is running: no background command, monitor or routine. No
  `data/` folder and no temp files are left.

## 2026-11-29: environment set up in checkout `fun-shi-lab`

- New checkout at commit 8b0c59b (the state after round 14). Made
  `.venv` inside `cat_companion/` (Python 3.15.2, pytest 9.2.0, PyObjC
  13.1), with the temp folder at `.venv/tmp`. No source code edited.
- First test run: 630 passed, 1 failed (`run_cat.command` had lost its
  "can be run" mark in the commit). After `chmod +x run_cat.command`:
  631 passed. That mark is the only change git shows; only a commit by
  the owner keeps it.
- Ran `./run_cat.command` once with no keyboard attached: it finished
  the setup (`.venv/setup_done` written) and then said "no screen is
  attached", as expected in this session. `data/` removed afterwards.
- This checkout does not hold the work of rounds 15 and 16 from the
  chat before (W2h, W2i, W2j, W2k, W2l, W2m, the W2k/W2l review and the
  W3 list): it was never committed there. Those items are open here.
  `PREFERENCES.md` here says one task per agent.
- No agents exist in this chat yet. Nothing is running.
- Next in line, named and not sent: `logic` on W2i, `platform` on W2k.

## 2026-11-29: round 15, items W2i, W2j, W2k and W2l

- New rule from the owner: two tasks for each agent per round, to speed
  things up (one before). Written into `../PREFERENCES.md` sections 2
  and 8 and the top of the checklist. Each agent does its two one after
  the other, with the tests passing in between.
- The two agents were started in this chat (`logic`, `platform`); they
  are the only two and are used again for later rounds.
- Before the round: the four decisions were written into the four
  items, and one test in `tests/test_windows_app.py` that held the
  `win32` branch of `main()` to exactly two lines was loosened to what
  it is for (the Windows layer is loaded in that branch and nowhere
  else), so that W2j fits. Checked by breaking: with the layer loaded
  in a second place the test fails.
- `logic`, W2i: a cat with no console (`pythonw`) opens `cat.log` next
  to the save file itself, first thing in `main()`.
- `logic`, W2j: a Python without tkinter gets one plain sentence and
  code 1 on Windows instead of a traceback.
- `platform`, W2k: the Windows cat keeps `cat.lock` open from before
  the window until after the save, on every way out.
- `platform`, W2l: the Windows cat ends, with a save, when it finds
  `cat.stop`; one left from before is deleted at the start.
- Checked by the main agent: both diffs read, the full suite run, ten
  breaks run again in a scratch copy under `.venv/tmp` (deleted): each
  failed a test.
- Tests: 656 passed (631 before; 13 new in `tests/test_main.py`, 12 new
  in `tests/test_windows_app.py`).
- New open item from the round: W2q (a second cat started by hand
  deletes a stop file meant for the first).
- Not checked: anything on Windows. That Windows refuses to delete the
  open lock file is still only believed.
- Nothing is committed and nothing is running. No `data/` folder and no
  scratch files are left.
- Next in line, named and not sent: `platform` on W2h then W2m; `logic`
  on a read-only review of W2k and W2l, then a read-only list of what
  W3 needs.

## 2026-11-29: round 16, items W2h, W2m, W2r and W3a

- The owner assigned the round: `platform` W2h then W2m; `logic` a
  read-only review of W2k and W2l (W2r), then a read-only list of what
  W3 needs (W3a). The two review items and the decisions for W2h and
  W2m were written into the checklist before the round went out.
- `platform`, W2h: `run_cat.bat` puts its folder first on the cat's
  `PYTHONPATH` and keeps what was there.
- `platform`, W2m: `run_cat.bat` starts the cat with `pythonw.exe` on
  its own, says so, waits about five seconds and closes. The old
  "stopped with an error" check and its label are gone (`start` gives
  no exit code); until W2n a cat that cannot start leaves its reason
  only in `data\cat.log`.
- `logic`, W2r: no fault in the code of the lock and the stop file.
  Four gaps in the tests, one comment that says too much, one silent
  case. New items W2s to W2x.
- `logic`, W3a: the macOS side step by step with the Windows way of
  each. From it W3 was cut into W3b to W3k; W3i and W3j are parked
  until the owner has looked on a PC.
- Checked by the main agent: the `.bat` diff read, six breaks of the
  `.bat` run again in a scratch copy (each failed a test); the four
  test gaps of the review run again (each break passes all 39 tests of
  the file, so each gap is real); the fifth finding checked by reading
  `Driver._fail`. `logic` changed no file.
- Tests: 658 passed (656 before; 2 new in `tests/test_launcher.py`).
- Not checked: anything on Windows; every Windows and tkinter fact in
  the W3 list is from memory.
- Nothing is committed and nothing is running. No `data/` folder and no
  scratch files are left.
- Next in line, named and not sent: `platform` on W3b then W3c; `logic`
  on W3d then W3e.

## 2026-11-29: round 17, items W3b and W3d

- The owner assigned one task each: W3b to `platform`, W3d to `logic`,
  with the rule that a task that is too big is cut and the parts go on
  the list. Both were cut in two in the checklist before they went out:
  W3b kept the clear-pixel sum and W3l is the pointer sum; W3d kept
  building and filling the menu and W3m is showing it.
- `platform`, W3b: `_is_clear(rgba, size, scale, x, y)` in
  `deskcat/windows/window.py`. Nothing calls it yet.
- `logic`, W3d: the new `deskcat/windows/menu.py` with
  `CatMenu(driver, root)` and `fill()`, and the new
  `tests/test_windows_menu.py`. Nothing shows the menu yet.
- Checked by the main agent: both diffs read, the full suite run, seven
  breaks run again in a scratch copy under `.venv/tmp` (deleted): each
  failed a test.
- Tests: 666 passed (658 before; 2 new in
  `tests/test_windows_window.py`, 6 in `tests/test_windows_menu.py`).
- Not checked: anything on Windows.
- Nothing is committed and nothing is running. No `data/` folder and no
  scratch files are left.
- Next in line, named and not sent: `platform` on W3l; `logic` on W3m.

## 2026-11-29: final check of this chat (`fun-shi-lab`)

- Full suite run once more: 666 passed.
- Looked for anything left running or scheduled: no background
  commands or monitors, no routines (this chat and the whole account),
  and both agents (`logic`, `platform`) are finished, not running. One
  pytest process seen on the Mac belongs to another project's folder
  and was left alone. Nothing had to be stopped or deleted.
- Nothing is committed. Against the last commit (8b0c59b) git shows 12
  files changed and 3 new: `deskcat/windows/menu.py`,
  `tests/test_main.py` and `tests/test_windows_menu.py` are new;
  changed are `PREFERENCES.md` (one level up), the three docs,
  `deskcat/__main__.py`, `deskcat/windows/app.py`,
  `deskcat/windows/window.py`, `run_cat.bat`, `run_cat.command` (its
  "can be run" mark only) and three test files.
- Done in this chat: rounds 15 to 17 (W2h, W2i, W2j, W2k, W2l, W2m,
  the review W2r, the list W3a, W3b, W3d). 50 boxes are ticked.
- Next in line, named and not sent: `platform` on W3l; `logic` on W3m.
  Waiting for the owner: 11d, the first look on a real screen.
- The two agents live only in this chat; another chat starts its own
  two once.

## 2026-11-29: chat `fun-shi-lab` wrapped up

- Asked by the owner to wrap up and to do any promise left open: none
  was open, and nothing new was started. The "Next" lists are
  information only.
- Full suite once more: 666 passed. Docs checked against the code:
  every name the checklist and the walkthrough (sections 35 to 37)
  give exists in the files; 50 boxes ticked, 26 open;
  `../PREFERENCES.md` holds the two-tasks rule.
- The state is as in the entry above: nothing committed (12 files
  changed, 3 new, against 8b0c59b), nothing running, no `data/` folder,
  no scratch files.
- For whoever goes on: next in line are `platform` on W3l and `logic`
  on W3m, only on the owner's word. Item W2n still holds two things
  (ask the lock file, show the end of the log): cut it in two before
  it goes out. Waiting for the owner: 11d, the first look on a real
  screen, and every check that needs a Windows PC.

## 2026-11-29: round 18, items W3l, W3c, W3m and W3e (chat `fun-shi-base`)

- New checkout at commit 0c94905, which holds rounds 15 to 17. The
  project's `.venv` was made again inside `cat_companion/`; 666 tests
  passed before anything was changed. `run_cat.command` has its "can be
  run" mark set again (one launcher test needs it).
- The owner asked for the two agents to be started with W3l and W3c
  for `platform`, W3m and W3e for `logic`: two items each, one after
  the other. Two new agents with the old names were started once in
  this chat.
- Cut before they went out, each holding two things: W3c kept the
  left press, move and release became W3n; W3e kept the asking, "one
  name window at a time" became W3o. The decisions were written into
  the items first.
- W3l (`platform`): `_pointer(event)` in `deskcat/windows/window.py`,
  `move_to` backwards, None with no work area.
- W3c (`platform`): `CatWindow.set_hand(hand)` and `_press(event)`;
  the label is bound once in `__init__`; a press on a solid pixel
  reaches the hand in the logic's coordinates. `WAITING_FOR_W3` now
  lists `set_menu` only.
- W3m (`logic`): `CatMenu.popup(x, y)` in `deskcat/windows/menu.py`:
  the entries read again, `tk_popup`, the grab let go in a `finally`.
  Entries that cannot be read are shown as an error and the menu
  opens as it was.
- W3e (`logic`): `ask_name(root, current)` in the same file, Tk's own
  small window; a refused name gets a bell and the window again with
  the text kept.
- Checked by the main agent: both diffs read, the full suite run (683
  passed: 7 new tests in `tests/test_windows_window.py`, 10 in
  `tests/test_windows_menu.py`), seven breaks run again in a scratch
  copy, each failed a test. The agents report 91 breaks of their own,
  none passing.
- Not checked: anything on Windows. Line 16 was added to W3k's list
  (Esc and X in the name window).
- Nothing is committed and nothing is running. No `data/` folder and no
  scratch files are left. 54 boxes are ticked, 24 open.
- Next in line, named and not sent: `platform` on W3n, then W3f;
  `logic` on W3o, then W2s.

## 2026-11-29: round 19, items W3n and W3o (chat `fun-shi-base`)

- The owner named one item each for this round: W3n to `platform`,
  W3o to `logic`. Both were small as written, nothing was cut. The
  same two agents were used again.
- W3n (`platform`): `<B1-Motion>` and `<ButtonRelease-1>` bound on the
  label in `__init__`; `_move(event)` and `_release(event)` in
  `deskcat/windows/window.py` pass the pointer to the hand anywhere,
  clear pixel or not. With the press of W3c, the real `Hand` now
  drags, drops and pokes a fake cat through the window's callbacks.
- W3o (`logic`): the flag `_asking` in `deskcat/windows/menu.py`: a
  second `ask_name` while the window is open gives None and opens
  nothing; the flag comes down in a `finally`.
- Checked by the main agent: both diffs read, the full suite run (689
  passed: 3 new tests in each of the two test files), four breaks run
  again in a scratch copy, each failed a test. The agents report 62
  breaks of their own; the one that passed was in a test helper and
  shows no missing defence (see the item).
- Not checked: anything on Windows. Nothing in the app uses the mouse
  or the menu yet (W3g, W3h).
- Nothing is committed and nothing is running. No `data/` folder and no
  scratch files are left. 56 boxes are ticked, 22 open.
- Next in line, named and not sent: `platform` on W3f; `logic` on W2s.

## 2026-11-29: round 20, items W3f and W2s (chat `fun-shi-base`)

- The owner named one item each: W3f to `platform`, W2s to `logic`
  (dictated as "to launch it"; read as `logic` and said so). The
  decisions for W3f were written into the item first; W2s was small
  as written.
- W3f (`platform`): `CatWindow.set_menu(menu)` and
  `_right_click(event)` in `deskcat/windows/window.py`; `<Button-3>`
  on the label, bound once. A right click on a solid pixel calls
  `menu.popup` with the screen's coordinates. The Windows window now
  has the same public methods as the macOS one; `WAITING_FOR_W3` is
  gone from the tests.
- W2s (`logic`, test file only): the `locks` fixture of
  `tests/test_windows_app.py` notes whether a lock was closed when
  its file was to be deleted. Swapping the two steps of `_leave` now
  fails 8 tests; before, it failed none.
- Checked by the main agent: both diffs read, the full suite run (693
  passed: 4 new tests in `tests/test_windows_window.py`), four breaks
  run again in a scratch copy, each failed a test. One break of the
  agent's passed at first (an error of the menu swallowed by the
  window); a test was added for it in the same item.
- Not checked: anything on Windows. Nothing in the app uses the mouse
  or the menu yet (W3g, W3h).
- Nothing is committed and nothing is running. No `data/` folder and no
  scratch files are left. 58 boxes are ticked, 20 open.
- Next in line, named and not sent: `logic` on W2t; `platform` on W2o.
  W3g waits one round: it shares the app's test file with W2t.

## 2026-11-29: round 21, items W2t and W2o (chat `fun-shi-base`)

- The owner named one item each: W2t to `logic`, W2o to `platform`.
  The decisions for W2o were written into the item first; W2t was
  small as written.
- W2o (`platform`): `run_cat.bat` asks right before the start whether
  a cat is there: it tries to delete `data\cat.lock` and, if the file
  is still there, goes to the new label `:already` ("The cat is
  already on the desktop.", a key, code 0). Two older pins in
  `tests/test_launcher.py` were widened on purpose.
- W2t (`logic`, test file only): the "main loop failed" lock test of
  `tests/test_windows_app.py` now runs for a `KeyboardInterrupt` and
  a `SystemExit` too.
- Checked by the main agent: both diffs read, the full suite run (697
  passed: 2 new tests in `tests/test_launcher.py`, 2 new cases in
  `tests/test_windows_app.py`), four breaks run again in a scratch
  copy, each failed a test. `run_cat.bat` has CRLF on all 102 lines.
- Not checked: anything on Windows.
- Nothing is committed and nothing is running. No `data/` folder and no
  scratch files are left. 60 boxes are ticked, 18 open.
- Next in line, named and not sent: `logic` on W2u; `platform` on W2p,
  to be cut in two before it goes out.

## 2026-11-29: check for anything left running (chat `fun-shi-base`)

- Asked by the owner to close or remove any background task, routine
  or scheduled thing. Found nothing to close: no routines (this chat
  and the whole account), no background commands or monitors, and
  both agents (`logic`, `platform`) are finished, not running.
- One pytest process seen on the Mac belongs to another project's
  folder and was left alone.
- State unchanged: 697 tests pass, 60 boxes ticked, 18 open, nothing
  committed.

## 2026-11-29: chat `fun-shi-base` wrapped up

- Asked by the owner to wrap up and to do any promise left open: none
  was open, and nothing new was started. The "Next" lists are
  information, not promises.
- Full suite once more: 697 passed. Docs checked against the code:
  every name the checklist and the walkthrough (sections 38 to 41)
  give for this chat's work exists in the files; `WAITING_FOR_W3` is
  gone from the tests; 60 boxes ticked, 18 open. Two standing parts of
  the walkthrough that were behind the code (the file list, and how
  the Windows launcher starts the cat) were brought up to date during
  this chat.
- Done in this chat: rounds 18 to 21 (W3l, W3c, W3m, W3e, W3n, W3o,
  W3f, W2s, W2t, W2o). W3c and W3e were cut in two first (W3n, W3o).
- Nothing is committed. Against the last commit (0c94905) git shows 11
  files changed and none new: the three docs,
  `deskcat/windows/window.py`, `deskcat/windows/menu.py`,
  `run_cat.bat`, `run_cat.command` (its "can be run" mark only) and
  four test files. Nothing is running, no routine exists, no `data/`
  folder and no scratch files are left.
- For whoever goes on: next in line are `logic` on W2u and `platform`
  on W2p, only on the owner's word. W2p holds two things (ask and
  write the stop file; wait and say what happened) and W2n holds two
  as well: cut each in two before it goes out. `logic`'s open items
  (W2u, W2v) are in `tests/test_windows_app.py`, which W3g, W3h, W2q,
  W2w and W2x share: never out together. Waiting for the owner: 11d,
  the first look on a real screen, and every check that needs a
  Windows PC (the list is item W3k, 16 lines).
- The two agents live only in this chat; another chat starts its own
  two once. `../PREFERENCES.md` says two items for each agent in a
  round; in this chat the owner named one each from round 19 on.

## 2026-11-29: checkout `fun-shi-core` set up

- New checkout on commit c7e7cb6 ("Sync updates from fun-shi-base"),
  which holds rounds 18 to 21. `../PREFERENCES.md` read (115 lines, 11
  sections) and taken as the rules for this chat; no rule was new.
- Environment made inside this folder: `.venv` with Python 3.15.2,
  pytest 9.2.0 and pyobjc-framework-Cocoa 13.1, temp folder
  `.venv/tmp`, `.venv/setup_done` written. Full suite: 697 passed.
- `run_cat.command` got its "can be run" mark again (the commit stores
  it without; one launcher test needs it). Git shows that and this
  entry as the only changes. No source code was edited, no agents
  were started, nothing is running.
- State: 60 boxes ticked, 18 open. Next in line, only on the owner's
  word: `logic` on W2u then W2v; `platform` on W2p (to be cut in two
  first) and W2n (the same).

## 2026-11-29: round 22, items W2u and W2p

- The owner named one item each: W2u to `logic`, W2p to `platform`.
  `../PREFERENCES.md` says two a round; the number is the owner's and
  no rule was changed, so the file stays as it is.
- Before it went out W2p was cut in two in the checklist: W2p is the
  question and the stop file, the new W2y is the wait and the two
  closing sentences. The decisions were written into W2p first.
- The two agents were started once in this chat (`logic`, `platform`),
  both at the same time, each with its one item.
- W2u (`logic`): the full-disk test in `tests/test_windows_app.py` now
  holds that its fake was met, twice and from where. Test file only.
- W2p (`platform`): `:already` in `run_cat.bat` asks; S and Enter
  writes `data\cat.stop`, any other answer leaves the cat. One new
  test and two pins widened in `tests/test_launcher.py`.
- Checked by the main agent: both diffs read, full suite 698 passed
  (697 before, one new test), five breaks run again in a scratch copy
  (deleted), each failed a test. Two lines added to the PC list of
  W3k (17 and 18). Walkthrough section 42 and the Windows how-to-run
  paragraph written.
- State: 62 boxes ticked, 17 open. Nothing committed, nothing running,
  no `data/` folder, no scratch files.
- Next, only on the owner's word: `logic` W2v; `platform` W2y. W2n
  holds two things and is cut before it goes out. W2v is in the app's
  test file, so W3g, W3h, W2q, W2w and W2x wait for it.

## 2026-11-29: round 23, items W2v and W2y

- The owner named one item each ("W2V2 logic and W2I2 platform", read
  as W2v to `logic` and W2y to `platform`, the two named in the last
  Next list). Sent to the same two agents as round 22.
- W2y's decisions were written into its checklist item before it went
  out (ten tries, the wait before the look, "put away" closes by
  itself, "did not go away" through `:stop`, the stop file left).
- W2v (`logic`): one new test in `tests/test_windows_app.py`: a stop
  file in the cat's first second ends it at the first look.
- W2y (`platform`): `run_cat.bat` has the labels `:waiting` and
  `:gone`; one new test and three pins widened in
  `tests/test_launcher.py`.
- Checked by the main agent: both diffs read, full suite 700 passed
  (698 before, two new tests), seven breaks run again in a scratch
  copy (deleted), each failed a test. PC list of W3k: line 18
  rewritten, line 19 added. Walkthrough section 43 and the Windows
  how-to-run paragraph written; a note on W2n in its item.
- State: 64 boxes ticked, 15 open. W2b stays open until W2n is done.
  Nothing committed, nothing running, no `data/` folder, no scratch
  files.
- Next, only on the owner's word: `platform` W2n, cut in two first.
  `logic` has no open item of its own left; the open app items (W2q,
  W2w, W2x, W3g, W3h) are `platform`'s by the checklist and share
  `deskcat/windows/app.py` and its test file, so one of them could go
  to `logic` while `platform` is on the launcher.

## 2026-11-29: round 24, items W2n and W2q

- The owner named one item each: W2n to `platform`, W2q to `logic`
  (W2q was `platform`'s by the list; `logic` had none of its own).
- Before it went out W2n was cut in two in the checklist: W2n is the
  wait for the cat's lock after the start, the new W2z shows the end
  of the log. Decisions for W2n and for W2q were written into their
  items first.
- W2n (`platform`): `run_cat.bat` has the labels `:starting` and
  `:started`; "The cat is on the desktop." is said only after the lock
  was seen, else "The cat could not start." One new test and four pins
  widened in `tests/test_launcher.py`.
- W2q (`logic`): `run()` in `deskcat/windows/app.py` asks the lock
  first; a second cat prints one sentence and ends with 0, touching
  nothing. One new test; one case of an older test replaced on
  purpose (a folder named `cat.lock` now reads as a cat).
- Checked by the main agent: both diffs read, full suite 702 passed
  (700 before, two new tests), ten breaks run again in a scratch copy
  (deleted), each failed a test. PC list of W3k: lines 20 to 22
  added. Walkthrough section 44 and the Windows how-to-run paragraph
  written.
- State: 66 boxes ticked, 14 open. W2b stays open until W2z is done.
  Nothing committed, nothing running, no `data/` folder, no scratch
  files.
- Next, only on the owner's word: `platform` W2z; `logic` W2w (a
  comment in the app file, `platform`'s by the list). W2x, W3g and
  W3h share the app file and go one at a time after it.

## 2026-11-29: round 25, items W2z and W2w

- The owner named one item each: W2z to `platform`, W2w to `logic`.
  Neither was cut; the decisions for both were written into their
  items first, and the one line of Python for W2z was tried by the
  main agent before it went out.
- W2z (`platform`): when no cat came, `run_cat.bat` shows the last 15
  lines of `data\cat.log` and then says so. One new text test and one
  test that runs the `.bat`'s Python line for real (five cases) in
  `tests/test_launcher.py`.
- W2w (`logic`): the comment on the lock in `run()` of
  `deskcat/windows/app.py` now says what the code does. No code line
  changed.
- W2b (the Windows launcher without a console) is ticked: all its
  parts are done in code. None of it has run on a PC.
- Checked by the main agent: both diffs read, full suite 708 passed
  (702 before; six new: one text test, five real runs), seven breaks
  run again in a scratch copy (deleted), each failed a test. PC list
  of W3k: line 21 rewritten. Walkthrough section 45 and the Windows
  how-to-run paragraph written.
- A pytest process seen at the end belongs to another project's
  folder (`alfred-v2-dev`) and was left alone.
- State: 69 boxes ticked, 11 open. Nothing committed, nothing running,
  no `data/` folder, no scratch files.
- Next, only on the owner's word: `logic` W2x (a cat that could not
  take its lock says so; the app file it has just worked in);
  `platform` 13d (paste in the macOS name window), cut in two first.
  W3g and W3h share the app file with W2x and wait for it.

## 2026-11-29: round 26, items W2x and 13d

- The owner named one item each ("W to X to logic and 13D to
  platform", read as W2x and 13d).
- Before it went out 13d was cut in two in the checklist: 13d builds
  the main menu, the new 13f gives it to the app. Decisions for 13d
  and for W2x were written into their items first.
- W2x (`logic`): a cat that gets no lock says so on `sys.stderr`, with
  the lock's path, and runs all the same. The module docstring of
  `deskcat/windows/app.py` was rewrapped. No new test; two widened.
- 13d (`platform`): `main_menu()` and `EDIT_ENTRIES` in
  `deskcat/macos/menu.py`. Three new tests in
  `tests/test_macos_menu.py`, one of them with the real AppKit in a
  child process. Nothing calls the function yet.
- Checked by the main agent: both diffs read, full suite 711 passed
  (708 before, three new tests), eight breaks run again in a scratch
  copy (deleted), each failed a test. Lines added to item 11d for the
  owner's first look. Walkthrough section 46 written.
- State: 71 boxes ticked, 10 open. Nothing committed, nothing running,
  no `data/` folder, no scratch files.
- Next, only on the owner's word: `platform` 13f (the app is given
  its main menu); `logic` W3g (the Windows mouse wired into the app,
  `platform`'s by the list). W3h shares the app file with W3g and
  comes after it.

## 2026-11-29: background check, nothing to close

- Asked by the owner to close or delete anything left in the
  background. Found nothing to close: no routines (this chat and the
  whole account), no background commands or monitors, and both agents
  (`logic`, `platform`) are finished, not running.
- The pytest processes seen on the Mac belong to another project's
  folder (`leadsense-v2-try`) and were left alone.
- State unchanged: 711 tests pass, 71 boxes ticked, 10 open, nothing
  committed, no `data/` folder, no scratch files.

## 2026-11-29: chat `fun-shi-core` wrapped up

- Asked by the owner to wrap up and to do any promise left open: none
  was open, and nothing new was started. The "Next" lists are
  information, not promises.
- Full suite once more: 711 passed. Docs checked against the code:
  every name the checklist and the walkthrough (sections 42 to 46)
  give for this chat's work exists in the files; 71 boxes ticked, 10
  open; `run_cat.bat` has 173 lines, all with Windows line endings.
  One standing line of the walkthrough was behind the code (the file
  list's line for `deskcat/macos/menu.py`) and was brought up to
  date.
- Done in this chat: rounds 22 to 26, one item for each agent a round
  (W2u, W2p, W2v, W2y, W2n, W2q, W2z, W2w, W2x, 13d). W2p, W2n and 13d
  were cut in two first (W2y, W2z, 13f). W2b, the Windows launcher
  without a console, is ticked: complete in code, never run on a PC.
- Nothing is committed. Against the last commit (c7e7cb6) git shows 10
  files changed and none new: the three docs, `run_cat.bat`,
  `run_cat.command` (its "can be run" mark only),
  `deskcat/windows/app.py`, `deskcat/macos/menu.py` and three test
  files. Nothing is running, no routine exists, no `data/` folder and
  no scratch files are left.
- For whoever goes on: next in line are `platform` on 13f (the macOS
  app is given its main menu) and `logic` on W3g (the Windows mouse
  wired into the app), only on the owner's word. W3h shares the app
  file with W3g and comes after it. Waiting for the owner: 11d, the
  first look on a real screen (it now has lines for paste in the
  name window), and every check that needs a Windows PC (the list is
  item W3k, 22 lines).
- The two agents live only in this chat; another chat starts its own
  two once. `../PREFERENCES.md` says two items for each agent in a
  round; in this chat the owner named one each in every round, and
  no rule was changed.

## 2026-11-29: checkout `fun-shi-try` set up

- New checkout at commit 1aade14 ("Sync updates from fun-shi-core"),
  which holds rounds 22 to 26. `../PREFERENCES.md` read (115 lines, 11
  sections, last updated 2026-11-29) and taken as the rules for this
  chat; nothing in it was changed.
- Environment made inside this folder as the rules say: `.venv` with
  `TMPDIR` in `.venv/tmp`, pip with no cache and no config file
  (pytest 9.2.0, pyobjc-framework-Cocoa 13.1, Python 3.15.2),
  `.venv/setup_done` written, `run_cat.command` marked as runnable
  again (the commit stores it without that mark).
- Full suite: 711 passed. 71 boxes ticked, 10 open. No source code
  edited, no agents started, nothing left running, no `data/` folder.
  Uncommitted: this entry and the launcher's "can be run" mark.

## 2026-11-29: round 27, items 13f and W3g

- The owner: "13F to platform and W3G to logic", one item each. Both
  were looked at for size first and not cut (one line and its tests
  each); what was decided was written into the two items before they
  went out. The two agents `logic` and `platform` were started for
  this chat, once.
- 13f (`platform`): `app.setMainMenu_(main_menu())` in `run()` of
  `deskcat/macos/app.py`, before the window. One new test in
  `tests/test_macos_app.py`, two widened.
- W3g (`logic`): `window.set_hand(driver)` in `_stay()` of
  `deskcat/windows/app.py`; the comment and the docstring brought up
  to date. Two new tests and three helpers in
  `tests/test_windows_app.py`.
- Checked by the main agent: both diffs read, full suite 714 passed
  (711 before, three new tests), five breaks run again in a scratch
  copy (deleted), each failed a test. A line added to item 11d.
  Walkthrough section 47 written; its file list and the table of
  section 28 brought up to date.
- State: 73 boxes ticked, 8 open. Nothing committed, nothing running,
  no `data/` folder, no scratch files.
- Next, only on the owner's word: W3h (the Windows menu and the name
  window wired into the app), to be cut first: it is two things. No
  other item is open for an agent; the rest waits for the owner (11d,
  W3k) or is parked (W3i, W3j), and 14 comes last.

## 2026-11-29: round 28, items W3h and W3p

- The owner: "W3H to platform and its second part to logic". W3h was
  cut first, and into three, not two: W3h (the menu on the app), W3p
  (the name window on the app) and W3q (a menu that cannot open stays
  out of Tk; not given out). What was decided was written into the
  items before they went out.
- The two share `deskcat/windows/app.py` and its test file, and W3p
  needs W3h, so they went out one after the other: W3h to `platform`,
  checked, then W3p to `logic`. The same two agents as in round 27.
- W3h (`platform`): `CatMenu(driver, root)` and `window.set_menu(...)`
  in `_stay()`. The menu's fakes became `add_menu_fakes(fake)` in
  `tests/test_windows_menu.py` and are used by the app's tests; three
  new tests, helper `pick`.
- W3p (`logic`): `Menu` gets `functools.partial(ask_name, root)`. Two
  new tests, helper `asked`; `test_nothing_asks_for_a_name_yet_...`
  is gone, replaced by them.
- Checked by the main agent: both diffs read, full suite 718 passed
  (714 before: five new tests, one replaced), five breaks run again
  in a scratch copy (deleted), each failed a test. Walkthrough section
  48 written; its file list and the table of section 28 brought up to
  date.
- Found by `logic`, now item W3r (a test only): no test lets time pass
  while the name window is open.
- State: 75 boxes ticked, 9 open. Nothing committed, nothing running,
  no `data/` folder, no scratch files.
- Next, only on the owner's word: `platform` W3q; `logic` W3r. Both
  use `tests/test_windows_app.py`, so they go out one after the other.

## 2026-11-29: round 29, items W3q and W3r

- The owner: "W3Q to platform and W3R to logic", one item each.
  Neither was cut (a few lines and one test; one test). Both use
  `tests/test_windows_app.py`, so they went out one after the other:
  W3q, checked, then W3r. The same two agents.
- W3q (`platform`): `own` in `_stay()` passes on what it is called
  with; the window is handed a holder whose `popup` is wrapped by it.
  A menu that cannot open is shown, the cat is saved once and ends
  with code 1. One new test.
- W3r (`logic`): one new test, no source changed. Ticks come in under
  an open name window, the name is saved once with the time it was
  given, one timer is left. No fault found.
- Checked by the main agent: the diff and the test read, full suite
  720 passed (718 before, two new tests), three breaks run again in a
  scratch copy (deleted), each failed a test. Walkthrough section 49
  written.
- Noticed by `logic` and decided against as an item: an end request
  under the open name window. The reason is in item W3r; it is on the
  PC list.
- State: 77 boxes ticked, 7 open. Nothing committed, nothing running,
  no `data/` folder, no scratch files.
- What is open: 11 and 11d (the owner's first look on a real screen),
  W3 with W3k (the owner's look on a PC; W3i and W3j are parked until
  then), and 14 (the v1 check against the spec). No item is open for
  an agent as the list stands; 14 would be cut first, and its part
  that needs no screen could go to an agent, only on the owner's
  word.

## 2026-11-29: round 30, items 14a and 14b

- The owner: "let's do it", to item 14's part that needs no screen.
  Item 14 was cut first into 14a to 14d: the read through the spec's
  v1 lines (14a the window layers, `platform`; 14b the logic,
  `logic`; both read only and at the same time), the ticking of the
  spec's summary (14c, the main agent, not started) and the run by
  hand for CPU and memory (14d, the owner).
- 14a: of eight lines, six are met in code and held by tests against
  the fakes (Windows believed), "clicks pass through" can only be
  seen, and "never takes the keyboard" is not built on Windows (W3i,
  W3j, parked). The menu says "Name..." where the spec says
  "Settings".
- 14b: wander, sleep, energy, the save file and the sprites are met.
  Idle has no "look around". Found by running made-up days: naps and
  idles follow one another (a sleep of 703 s from energy 0), and a
  walk stops short on ground wider than 1800 points.
- Checked by the main agent: the places and tests the two reports
  name were looked up and are there; full suite 720 passed; no file
  under `deskcat/` or `tests/` changed this round.
- Written up: new items 14e to 14i, each with what was decided; three
  lines added to 11d; lines 23 to 26 added to the list in W3k and its
  line 3 reworded (a drag stops at the work area). Walkthrough
  section 50 written.
- State: 79 boxes ticked, 14 open. Nothing committed, nothing
  running, no `data/` folder, no scratch files.
- Next, only on the owner's word: 14e (the main agent, the spec's two
  lines); `logic` 14f. `platform` has no item of its own: 14h, 14g
  and 14i are the logic's files.

## 2026-11-29: final run of the suite for now; replies are one line

- Asked by the owner to run the tests one final time for now: 720
  passed. Nothing is running, no routine, no `data/` folder, no
  scratch files; both agents are finished.
- A new rule from the owner: replies are one line only. Written into
  `../PREFERENCES.md` section 1 (it said "under 5 bullets" before);
  what is next is named in that same line, and the detail stays in
  these docs.
- Nothing is committed. Against the last commit (1aade14) git shows
  10 files changed and none new: the three docs, `../PREFERENCES.md`,
  `run_cat.command` (its "can be run" mark only),
  `deskcat/macos/app.py`, `deskcat/windows/app.py` and three test
  files. 79 boxes ticked, 14 open.
- Next, only on the owner's word: 14e (the main agent), `logic` 14f,
  `platform` 14i.

## 2026-11-29: background check, nothing to close

- Asked by the owner to stop or delete anything in the background.
  Found nothing to close: no routines (this chat and the whole
  account), no background commands or monitors, no cron table, no
  cat process, and both agents (`logic`, `platform`) are finished,
  not running.
- The pytest processes seen on the Mac belong to another project's
  folder (`leadsense-v2-edit`) and were left alone.
- State unchanged: 720 tests pass, 79 boxes ticked, 14 open, nothing
  committed, no `data/` folder, no scratch files.

## 2026-11-29: chat `fun-shi-try` wrapped up

- Asked by the owner to wrap up and to do any promise left open: none
  was open, and nothing new was started. The "Next" lists are
  information, not promises.
- Full suite once more: 720 passed. Docs checked against the code:
  every name the checklist and the walkthrough (sections 47 to 50)
  give for this chat's work exists in the files, and the test that
  was replaced is gone; 79 boxes ticked, 14 open; the list in W3k has
  26 lines; `run_cat.bat` still has Windows line endings.
- Done in this chat: rounds 27 to 30, one item for each agent a round
  (13f, W3g, W3h, W3p, W3q, W3r, and the two read-only checks 14a and
  14b). W3h was cut in three first (W3p, W3q) and 14 in four (14a to
  14d); W3r and 14e to 14i are items found on the way. Everything of
  the Windows mouse and menu that can be built here is built.
- Nothing is committed. Against the last commit (1aade14) git shows
  10 files changed and none new: the three docs, `../PREFERENCES.md`
  (replies are one line now), `run_cat.command` (its "can be run"
  mark only), `deskcat/macos/app.py`, `deskcat/windows/app.py` and
  three test files. Nothing is running, no routine exists, no `data/`
  folder and no scratch files are left.
- For whoever goes on: next in line are 14e (the main agent: two
  lines of the spec brought into agreement with the cat), `logic` on
  14f (a nap may follow a nap: a test and a sentence) and `platform`
  on 14i (the speeds pinned by number), only on the owner's word.
  14f, 14g and 14h share `tests/test_brain.py` and go one after the
  other; 14c comes after 14e. Waiting for the owner: 11d and 14d (the
  first look and the 30-minute run on a real Mac screen) and W3k (the
  list for a Windows PC; W3i and W3j hang on it).
- The two agents live only in this chat; another chat starts its own
  two once. `../PREFERENCES.md` says two items for each agent in a
  round; in this chat the owner named one each in every round, and
  that rule was not changed.

## 2026-11-29: checkout `fun-shi-edit` set up

- New checkout at commit 0ada88f ("Sync updates from fun-shi-try"),
  which holds rounds 27 to 30. `../PREFERENCES.md` read (118 lines, 11
  sections): nothing new in it; replies are one line, and a round is
  still written as two items for each agent.
- Environment made inside `cat_companion/` only: `.venv` with
  Python 3.15.2, pytest 9.2.0 and `pyobjc-framework-Cocoa` 13.1,
  `TMPDIR` in `.venv/tmp`, no pip cache, `.venv/setup_done` written by
  hand (the launcher was not run, so no `data/` folder exists).
- `run_cat.command` got its "can be run" mark back (the commit stores
  it without); that mark and this entry are the only changes git shows.
- Full suite: 720 passed. 79 boxes ticked, 14 open. No source file
  edited, no agent started, nothing left running.
- Next in line, only on the owner's word: 14e (the main agent),
  `logic` on 14f, `platform` on 14i. Waiting for the owner: 11d, 14d,
  W3k.

## 2026-11-29: round 31, items 14e, 14f and 14i

- The owner: "14E for you, 14F for logic, and 14I for platform", one
  item each. The two agents of this chat were started once for it
  (`logic` and `platform`), both at the same time.
- Before it went out, 14i was cut in two: the walking speed stayed as
  14i (`tests/test_world.py`), the animation speeds became 14j
  (`tests/test_sprites.py`, with what was decided: the test holds the
  numbers the cat has; idle, sit and dragged are slower than the
  spec's "8 to 12" on purpose, and that line is looked at in 14c).
- 14e (the main agent, docs only): the spec's Idle line says what the
  idle animation is, a blink and a tail flick; "Look around" is now
  the first later behaviour and is in the checklist's phase 2 list.
  The right-click line names the menu's entries as they are, with
  "Name..." and what becomes of it.
- 14f (`logic`): one test in two cases, nap after nap at energy 0,
  each a fresh 1 to 5 minutes, and getting up once energy is at 20 or
  more. No fault found in `brain.py`. The sentence went into the
  spec's Sleep line.
- 14i (`platform`, a logic test because nothing of its own was open
  and no file is shared with 14f): one test in two cases, 60 points a
  second to the right and to the left, in one tick or in ten.
- Checked by the main agent: both diffs read (21 and 9 lines added,
  tests only); full suite 724 passed; three breaks run again in a
  scratch copy (no nap after a nap, always asleep after a nap, speed
  61) and each failed the new test; the scratch folders are gone.
- State: 82 boxes ticked, 12 open. Nothing committed, nothing
  running, no `data/` folder, no scratch files. Walkthrough section
  51 written.
- Next, only on the owner's word: `logic` 14g (same test file as 14f,
  now free); `platform` 14j; 14h after 14g; 14c (the main agent)
  after 14j. Waiting for the owner: 11d, 14d, W3k.

## 2026-11-29: round 32, items 14g and 14j

- The owner: "14G for logic and 14J for platform", one item each, and
  the rule said again: a task that gets a little too big is split
  into small ones on the checklist, done one at a time. It is already
  in `../PREFERENCES.md` (sections 2 and 8) in those words, so that
  file was not changed. Both items were looked at for size first and
  neither was cut: one test each, in two different files.
- Tried by the main agent before sending: "no idle after an idle"
  already fails ten tests, so 14g was given a narrower aim, written
  into the item: a run of four or more idles. And of the seven
  animation speeds, idle, sit and dragged could be changed without
  any test failing.
- 14g (`logic`): one test; a rested cat by day is followed until it
  walks off; every idle fresh and 3 to 10 s; 32 of 200 seeds stand
  through four or more, the longest run is 12. No fault in `brain.py`.
- 14j (`platform`, a logic test again, no file shared with 14g): one
  test and the table `V1_SPEEDS`; the seven speeds compared whole.
- Sent by message to the same two agents; nothing new was started.
  Checked by the main agent: both diffs read (15 and 6 lines added,
  tests only); full suite 726 passed; one break of each run again in
  a scratch copy (a cap of two idles; dragged at 10) and each failed
  its new test; the scratch folders are gone.
- State: 84 boxes ticked, 10 open. Nothing committed, nothing
  running, no `data/` folder, no scratch files. Walkthrough section
  52 written.
- Next, only on the owner's word: `logic` 14h (the walk limit follows
  the ground's width; the first item of this chat that changes code,
  looked at for size before it goes out); 14c (the main agent: the
  spec's summary, and the "8 to 12 fps" line). `platform` has nothing
  open. Waiting for the owner: 11d, 14d, W3k.

## 2026-11-29: round 33, items 14h, 14k and 14c

- The owner: "14H for logic and 14C for you", and, since nothing was
  left for `platform`: give it another job and spread the work over
  the two agents. Both items were looked at for size first and both
  were cut. 14h in two: the brain's limit stayed 14h (`logic`), the
  walk seen with brain and world together became 14k (`platform`,
  sent after 14h was checked, because it needs it). 14c in two: the
  ticking stayed 14c, the "8 to 12 fps" line of the spec's section 11
  became 14l (the main agent, not started).
- Decided before 14h went out, after a try in a scratch copy: the
  brain gets a pace of its own, `WANDER_PACE = 30.0` points a second,
  and a new walk gets `max(WANDER_LIMIT, width / WANDER_PACE)`
  seconds. With the fixed 30 s, 233 of 1600 walks stopped short on
  ground 4000 wide; with this, none up to 8000.
- 14h (`logic`): done as decided; a new test in 8 cases and one
  changed. The agent stopped with one failing test in
  `tests/test_cat.py` that had rested on the 30 seconds and asked;
  decided: one long tick of 200 s in place of a slower cat. Then 734
  passed.
- 14k (`platform`): one test, 200 walks on ground 4000 wide, all
  arrive; the brain's pace is under the world's speed by name.
- 14c (the main agent): the spec's section 14 has seven lines ticked
  and says what a tick means; the first line stays open for the
  click that passes through (11d, W3k line 1).
- Checked by the main agent: all diffs read (`deskcat/brain.py` 8
  lines added, 2 taken out); full suite 735 passed; the fixed 30 s
  and a walking speed of 25 run again in a scratch copy, each failed
  the new tests; the scratch folders are gone.
- State: 87 boxes ticked, 9 open. Nothing committed, nothing
  running, no `data/` folder, no scratch files. Walkthrough section
  53 written.
- Next, only on the owner's word: 14l (the main agent, one line of
  the spec). After it nothing is left that can be done without a
  screen: 11d and 14d (the owner's Mac look and 30-minute run), W3k
  (the PC list; W3i and W3j hang on it). Neither agent has an open
  item; the later-phase list is not split and is the owner's to open.
- The owner's new rule is in `../PREFERENCES.md`, section 8: an agent
  with nothing left of its own gets another job, and the open work is
  spread over both.

## 2026-11-29: item 14l, the spec's line on speeds

- The owner: "let's go with what you said", to the last Next line:
  read as 14l alone (the main agent, docs only); nothing was given to
  the agents and the later-phase list was not opened.
- 14l: the spec's section 11 said "Animates at 8 to 12 fps and drops
  to about 1 fps while sleeping". It now says what the cat does: it is
  worked out and drawn 10 times a second and once a second asleep,
  and each animation has its own speed (walk, fall and land 10,
  dragged 5, idle 2, sit and sleep 1). Checked against
  `deskcat/loop.py` and the test of item 14j.
- Full suite: 735 passed. No code changed.
- State: 88 boxes ticked, 8 open, and none of the eight can be done
  here: 11d and 14d (the owner's look and 30-minute run on a real
  Mac screen; 11 and 14 are ticked with them), W3k (the list for a
  Windows PC; W3, W3i and W3j hang on it). Nothing committed, nothing
  running, no `data/` folder, no scratch files. Walkthrough section
  54 written.
- Next: nothing for the main agent or the two agents until the owner
  has looked at the cat on a screen, or opens the later-phase list.

## 2026-11-29: background check, nothing to close

- The owner: the use on a real screen is left for later; asked for a
  look for anything running or waiting in the background, to be
  stopped or deleted.
- Found nothing to close: no routine on the account, no background
  task or monitor in this chat, no crontab, no launch job for the
  cat, and both agents (`logic`, `platform`) are finished and are not
  running. One pytest process on this Mac belongs to another chat's
  folder (`alfred-v2-main`) and was left alone. The look at the
  system's job lists was the only reading outside the repo.
- Nothing was changed in code or tests. No `data/` folder, no scratch
  files. Uncommitted against 0ada88f: 11 files.

## 2026-11-29: chat `fun-shi-edit` wrapped up

- The owner asked for any promise left open to be kept and for the
  chat to be wrapped up. None was open: everything said in this chat
  was done in the turn it was said (the setup, rounds 31 to 33, 14l,
  the background check), and nothing new was started. The "Next"
  lines are information, not promises.
- Full suite once more: 735 passed. Docs checked against the code:
  every test, helper and constant the checklist and the walkthrough
  (sections 51 to 54) name for this chat's work exists in the files;
  88 boxes ticked, 8 open; the spec's section 14 has seven of eight
  lines ticked; `run_cat.bat` still has Windows line endings.
- Done in this chat: 14e, 14f, 14i (round 31), 14g, 14j (round 32),
  14h, 14k, 14c (round 33) and 14l, one item for each agent a round.
  14i, 14h and 14c were each cut in two first (14j, 14k, 14l). One
  change to the cat: a walk gets time by the width of the ground
  (`Brain.WANDER_PACE`). The rest is tests (720 to 735) and the
  spec's words brought into agreement with the cat.
- Nothing is committed. Against the last commit (0ada88f) git shows
  11 files changed and none new: the three docs, `CAT_COMPANION.md`,
  `../PREFERENCES.md` (section 8: an agent with nothing left gets
  another job), `run_cat.command` (its "can be run" mark only),
  `deskcat/brain.py` and four test files (`test_brain.py`,
  `test_cat.py`, `test_sprites.py`, `test_world.py`). Nothing is
  running, no routine exists, no `data/` folder and no scratch files
  are left.
- For whoever goes on: v1 has no item left that can be done without
  a screen. Waiting for the owner, who has put it off for now: 11d
  and 14d (the first look and the 30-minute run on a real Mac
  screen; 11 and 14 are ticked with them) and W3k (the list of 26
  lines for a Windows PC; W3, W3i and W3j hang on it). The
  later-phase list is not split and is the owner's to open.
- The two agents live only in this chat; another chat starts its own
  two once. `../PREFERENCES.md` says two items for each agent in a
  round; in this chat the owner named one each in every round, and
  that rule was not changed. Its section 2 still asks for a 3-bullet
  list after a setup turn, while section 1 asks for one line; the one
  line was followed.

## 2026-11-30: Windows only, and no other directories (chat `fun-shi-v2`)

- The owner set two rules, both written into `../PREFERENCES.md` the
  same turn (sections 4 and 11, date at the top):
  - Windows only: "we are not going to do anything for Mac. Let's just
    work for the Windows one." No work for macOS from here on. Read as:
    the macOS code (`deskcat/macos/`, `run_cat.command`) and its tests
    stay untouched and nothing is deleted; that reading was told to the
    owner.
  - Never look into other directories: no other project's folder, no
    other checkout and no other chat's folder or history. Only this
    repo's own folder.
- `TODO_CHECKLIST.md`: a note above phase 1; 11d and 14d (the look and
  the 30-minute run on a Mac) marked parked, not deleted. Boxes are as
  before: 88 ticked, 8 open.
- What is open for v1 now: W3k (the owner's look on a Windows PC), with
  W3, W3i and W3j hanging on it. The later-phase list is not split.
- No code changed, so no test run; this checkout has no `.venv` yet.
  Nothing committed, nothing running.

## 2026-11-30: round 34 begun, phase 2 opened (chat `fun-shi-v2`)

- The owner: "get two agents fired up as we said and assign tasks to
  them". With nothing left in v1 that can be done without a PC, this
  was read as opening phase 2, and said so in the reply.
- This checkout had no `.venv`: made one inside `cat_companion/`
  (Python 3.15.2, pytest 9.2.0, pip with no cache and no config file).
  First run: 734 passed, 1 failed, `test_launcher_can_be_double_clicked`:
  `run_cat.command` is in Git without its "can be run" mark. The mark
  was set (`chmod +x`, nothing in the file changed) so that the suite
  is green for the agents: 735 passed. This is the one touch on a
  macOS file, for the suite and not for the Mac.
- `TODO_CHECKLIST.md`: a new section "Phase 2: opened 2026-11-30
  (Windows only)" at the end, with the decisions taken first (what a
  personality is, how it is saved, what it does to the weights; how
  Windows is asked about full screen, with the Microsoft Learn page
  read today as its source) and four items: P1, P2, P3, F1. P4, P5 and
  F2 are named and not cut yet.
- The two agents were started once: `logic` and `platform`. Round 34:
  `logic` P1 then P2; `platform` F1 then P3. Each gets its second item
  only after its first is checked here, and P3 only after P1 is.

## 2026-11-30: round 34 done, items P1, P2, P3 and F1

- `logic`: P1 (`deskcat/personality.py`: the three traits, their roll,
  to and from a dict), then P2 (`Brain.weights` takes a personality:
  sleep times 0.5 + lazy, wander times 0.5 + playful).
- `platform`: F1 (`deskcat/windows/fullscreen.py`:
  `app_is_full_screen()`, never run on Windows), then P3 (the save
  file keeps `"traits"`; outside its role, sent after P1 was checked).
- Each item was read and the suite run here before the next went out.
  Tests: 735 to 881, none that existed changed. The agents' mutation
  checks are listed in the checklist items.
- Not wired in yet: a cat started today behaves as before. Named for
  later and not cut: P4, P5a, P5b, F2a, F2b.
- Docs: the four items ticked with their notes; walkthrough section 55
  and two lines in its file map; one row in the spec's section 13
  (Windows only from 2026-11-30).
- Nothing committed. Git shows changed: `../PREFERENCES.md`, the three
  docs, `CAT_COMPANION.md`, `deskcat/brain.py`, `deskcat/store.py`,
  `tests/test_brain.py`, `tests/test_store.py`, `run_cat.command` (its
  mark only); new: `deskcat/personality.py`,
  `deskcat/windows/fullscreen.py`, `tests/test_personality.py`,
  `tests/test_windows_fullscreen.py`. Both agents are idle, nothing is
  running, no routine exists, no scratch files.

## 2026-11-30: round 35, items P4, P5a, F2a and F2b

- The owner: "let the logic handle the task of brain carrying the
  personality and all, whatever you mentioned, and also let the
  platform one handle the task you mentioned". The four items were
  written into the checklist first, with the decisions above them; F2
  was cut anew (F2a the window can be hidden, F2b the app asks and
  hides), since asking with nothing done about the answer is no piece
  of work.
- `logic`: P4 (`Brain(rng, personality=None)`, handed to `weights` on
  every tick, a wrong thing refused as the brain is made), then P5a
  (`Cat(..., personality=None)` hands it on; `cat.personality`).
- `platform`: F2a (`hide(window)` in the window's file), then F2b (the
  app asks once a second and hides or shows on a change; a held cat
  stays).
- One change to an item, accepted: F2a asked for a method
  `CatWindow.hide()`; the agent made a function `hide(window)`,
  because a test holds the two windows to the same public methods and
  the macOS one is not touched any more.
- Each item was read and the suite run here before the next went out.
  Tests: 881 to 910, none that existed changed.
- Docs: the four items ticked with their notes; W3k has lines 27 to
  31 for the owner's look at the hiding; walkthrough section 56 and
  its file map; one line in the spec's section 2.
- Not done: nothing rolls a personality yet (P5b), so a cat started
  today has none. Named and not cut: P5b, F3 (a hidden cat rests).
- Nothing committed. Changed since the last entry's list:
  `deskcat/cat.py`, `deskcat/windows/app.py`,
  `deskcat/windows/window.py`, `tests/test_cat.py`,
  `tests/test_windows_app.py`, `tests/test_windows_window.py`. Both
  agents are idle, nothing is running, no routine exists, no scratch
  files.

## 2026-11-30: round 36, items P5b and F3

- The owner named one task for each agent: the first start rolls the
  personality (`logic`), the hidden cat rests (`platform`).
- Before it went out the roll was tried here on a copy of
  `deskcat/loop.py`, put back afterwards (the file was the same as
  before, and the suite at 910): six tests that exist fail with it.
  So the task was cut in two and only the first part sent: P5b, the
  saved personality reaches the cat. The roll is P5c, with the tests
  it changes named. The owner was told in the reply.
- `logic`: P5b, one line in `Loop.start`, 9 test cases.
- `platform`: F3, the app's tick timer stops while the window is
  hidden and one tick comes before it is shown again. One test of F2b
  that held the opposite was rewritten and renamed; 4 new tests.
- Both read and the suite run here: 910 to 923.
- Docs: both items ticked with their notes; W3k line 27 reworded (the
  cat comes back where it was); walkthrough section 57; one line in
  the spec's section 11. Named and not cut: P5c, F4 (the cat rests
  while the screen is locked).
- Seen at the end: one `pytest` run that was not started here was
  going for a few seconds and ended by itself; it was not touched.
- Nothing committed. Changed since the last entry's list:
  `deskcat/loop.py`, `tests/test_loop.py`. Both agents are idle,
  nothing is running, no routine exists, no scratch files.

## 2026-11-30: round 37, items P5c and F4a

- The owner named one task for each agent: the first start rolls the
  personality (`logic`), the cat rests while the screen is locked
  (`platform`). The second was cut in two before it went out and only
  the question sent (F4a); the owner was told in the reply.
- `logic`, P5c: stopped once with its change taken back out and the
  suite green, because a test not on the item's list failed (P5b's
  test on bad traits, six cases). The list had been made by a try in
  round 36, before P5b's tests existed: missed here. The test was
  named in the item, leave was given, and the roll went in: `_rolled`
  in `deskcat/loop.py`, seven test functions changed by the
  personality they now find (two of them renamed), 5 new tests.
- `platform`, F4a: `screen_is_locked()` beside `app_is_full_screen()`,
  the asking shared in `_state()`; 29 new tests. Not wired.
- Both read and the suite run here: 923 to 957.
- Docs: both items ticked with their notes; walkthrough section 58
  (with the whole path of a personality from file to weights); three
  lines in the spec's section 6. Named and not cut: F4b, E1 (a tired
  cat walks slower).
- Nothing committed. Changed since the last entry's list:
  `tests/test_menu.py`, `tests/test_windows_fullscreen.py` (new since
  round 34, changed again). Both agents are idle, nothing is running,
  no routine exists, no scratch files.

## 2026-11-30: round 38, items F4b and E1a

- The owner named one task for each agent: the app rests the cat on a
  locked screen (`platform`), a tired cat walks slower (`logic`). The
  second was cut in two before it went out and only the first part
  sent (E1a, the world can walk at a pace); the owner was told in the
  reply.
- `platform`, F4b: `watch` asks "full screen or locked"; a yes to
  either sends the cat away as F2b and F3 built it. 8 new tests.
- `logic`, E1a: `World.walk_toward(target_x, seconds, pace=1.0)`. 38
  new test cases. Nothing uses the pace yet.
- Both read and the suite run here: 957 to 1003, none that existed
  changed.
- Docs: both items ticked with their notes; W3k has lines 32 and 33;
  walkthrough section 59 and its file map; the spec's section 11 line
  brought up to date. Named and not cut: E1b (with a try for the
  tests it moves right before it goes out), S1 (start with the
  computer).
- Nothing committed. Changed since the last entry's list:
  `deskcat/world.py`, `tests/test_world.py`. Both agents are idle,
  nothing is running, no routine exists, no scratch files.

## 2026-11-30: chat `fun-shi-v2` wrapped up

- Asked by the owner: wrap up, close anything running or scheduled,
  and keep any promise left open.
- Promises: none was open. The "next" named at the end of each reply
  is information and was not started.
- Running or scheduled: no routine exists on the account, this chat
  has no background task and no monitor, and the two agents (`logic`,
  `platform`) are idle. One `pytest` run of another project (it names
  `tests/test_security`, which this repo does not have) was seen in
  the process list; it is not this chat's and was left alone.
- Checked once more: 1003 tests pass; the names the checklist and the
  walkthrough (sections 55 to 59) give for this chat's work are in
  the code (`Personality`, `_rolled`, `Brain`/`Cat` with
  `personality=None`, `walk_toward` with `pace=1.0`, `hide`,
  `app_is_full_screen`, `screen_is_locked`); 102 boxes ticked, 8
  open; W3k has 33 lines.
- Done in this chat (rounds 34 to 38): the owner's two new rules
  (Windows only; never look into other directories) written into
  `../PREFERENCES.md`; phase 2 opened; the personality from roll to
  weights (P1, P2, P3, P4, P5a, P5b, P5c); on Windows the cat goes
  away and rests for a full-screen app and for a locked screen (F1,
  F2a, F2b, F3, F4a, F4b); the walk can take a pace (E1a).
- Nothing is committed (the last commit is a4e9ddc). Git shows 21
  files changed and 4 new: `../PREFERENCES.md`, the three docs,
  `CAT_COMPANION.md`, `run_cat.command` (its "can be run" mark only),
  in `deskcat/`: `brain.py`, `cat.py`, `loop.py`, `store.py`,
  `world.py`, `windows/app.py`, `windows/window.py`, new
  `personality.py` and `windows/fullscreen.py`; in `tests/`:
  `test_brain.py`, `test_cat.py`, `test_loop.py`, `test_menu.py`,
  `test_store.py`, `test_windows_app.py`, `test_windows_window.py`,
  `test_world.py`, new `test_personality.py` and
  `test_windows_fullscreen.py`. No scratch files, no `data/` folder.
- For whoever goes on: named and not cut are E1b (the cat picks its
  pace from its energy; the rule is decided in the checklist, and a
  try for the tests it moves comes right before it goes out) and S1
  (the Windows cat starts with the computer; how Windows is told is
  decided first). Waiting for the owner: the look on a Windows PC
  (W3k, 33 lines; W3, W3i and W3j hang on it). Parked: the macOS
  items 11d and 14d.
- The two agents live only in this chat; another chat starts its own
  two once. `../PREFERENCES.md` says two items for each agent in a
  round; rounds 34 and 35 were two each, and in rounds 36 to 38 the
  owner named one each, so that rule was not changed. A fresh
  checkout needs its `.venv` made and `chmod +x run_cat.command`
  before the suite is green.

## 2026-11-30: chat `fun-shi-v2-alt` set up

- Asked by the owner: read `../PREFERENCES.md`, say how far the project
  is, and set up the environment as that file says.
- This checkout is at commit fb16fef, which holds rounds 34 to 38 (the
  last entry's "nothing is committed" was true for that chat's folder).
- Setup, all inside `cat_companion/`: `.venv` made with Python 3.15.2,
  `TMPDIR` at `.venv/tmp`, pip with no cache and no config file,
  `requirements-dev.txt` installed (pytest 9.2.0, PyObjC 13.1).
- First run: 1002 passed, 1 failed (`test_launcher_can_be_double_clicked`:
  `run_cat.command` comes out of Git without its "can be run" mark).
  After `chmod +x run_cat.command`: 1003 pass. Git shows that one file
  as changed (its mark only, no line of it); no source code was edited.
- Counted: 102 boxes ticked, 8 open (93%). v1: 88 of 96; the 8 open all
  wait for the owner's eyes (W3k with W3, W3i, W3j on a Windows PC;
  11, 11d, 14, 14d are the parked macOS look). Phase 2: 14 items done,
  which is 2 of the roughly 41 features in its list (personality;
  hiding for full screen, with the locked screen added), and a third
  begun (E1a).
- Next, named and not cut: E1b (`logic`), S1 (`platform`). No agent has
  been started in this chat; nothing is running, no routine exists.

## 2026-11-30: round 39 (E1b, S1a)

- Asked by the owner: E1b to `logic`, S1 to `platform`. One item
  each.
- The two agents of this chat were started (once; they are reused
  from here on).
- Before they went out: a try showed that the cat handing its pace
  to the walk moves three tests in `tests/test_loop.py`, so E1b was
  cut to the rule alone and the hand-over became E1c. S1 was cut
  into S1a to S1f, and how Windows is told was decided (one value
  under the user's Run key, with `winreg`). All written into the
  checklist first.
- `logic`, E1b: `Cat.pace_at(energy)` with `RESTED_PACE_FROM` and
  `SLOWEST_PACE`. 19 new test cases. Nothing uses it yet.
- `platform`, S1a: new `deskcat/windows/startup.py` with
  `starts_at_login()`. 21 new test cases over a fake `winreg`.
  Nothing asks it yet; never run on Windows.
- Both read and the suite run here: 1003 to 1043, none that existed
  changed.
- Docs: both items ticked with their notes; walkthrough section 60
  and its file map. The spec is unchanged: nothing the user can see
  is different yet.
- Nothing committed. Changed since commit fb16fef:
  `deskcat/cat.py`, `tests/test_cat.py`, the three docs,
  `run_cat.command` (its "can be run" mark only); new:
  `deskcat/windows/startup.py`, `tests/test_windows_startup.py`.
  Both agents are idle, nothing is running, no routine exists, no
  scratch files.
- Next, named and not sent: E1c (`logic`), S1b (`platform`).

## 2026-11-30: round 40 (E1c, S1b)

- Asked by the owner: E1c to `logic`, S1b to `platform`. One item
  each; the same two agents as in round 39.
- Before they went out: the try for E1c run again (the same three
  tests in `tests/test_loop.py`, no other), how those three move
  decided, and for S1b the call, the right and the look at the
  command decided. All written into the checklist first.
- `logic`, E1c: `Cat._think` hands the pace to the walk; the three
  tests moved; 10 new test cases. A tired cat walks slower now.
- `platform`, S1b: `start_at_login(command)` with
  `_refuse_a_bad_command` and `LONGEST_COMMAND`. 41 new test cases.
  Nothing calls it yet; never run on Windows.
- Both read and the suite run here: 1043 to 1094. Three tests that
  existed changed, the three named beforehand.
- Docs: both items ticked with their notes; walkthrough section 61
  and its file map; the spec's section 6 says that "walks slower"
  is built.
- Nothing committed. Changed since the last entry's list:
  `tests/test_loop.py`, `CAT_COMPANION.md`. Both agents are idle,
  nothing is running, no routine exists, no scratch files.
- Next, named and not sent: S1c (`platform`; the command, to be
  decided and cut first). For `logic` nothing is cut; the first
  half of S1e (a menu entry that can show a tick) is the nearest.

## 2026-11-30: round 41 (S1c, S1e)

- Asked by the owner: S1c to `platform`, the first part of S1e to
  `logic`. One item each; the same two agents.
- Before they went out: the command decided (the cat's `pythonw.exe`
  and a script `start_cat.pyw`, both with whole paths; the script is
  a new item, S1g), S1e cut in three (S1e the tick's place, S1h the
  entry, S1i the Windows menu draws it), a try for the new field
  (no test moves). All written into the checklist first.
- `platform`, S1c: `login_command(folder=None)`, `LOGIN_SCRIPT`,
  `_own_folder()`. 27 new test cases. It found that a text of
  exactly 260 characters, asked for in the item, cannot be (always
  odd), and held the true edge instead.
- `logic`, S1e: `Entry.checked`. 8 new test cases.
- Both read and the suite run here: 1094 to 1129, none that existed
  changed.
- Docs: both items ticked with their notes; walkthrough section 62
  and its file map. The spec is unchanged: nothing the user can see
  is different yet.
- Nothing committed. Changed since the last entry's list:
  `deskcat/menu.py`, `tests/test_menu.py`. Both agents are idle,
  nothing is running, no routine exists, no scratch files.
- Next, named and not sent: S1g (`platform`; the script), S1h
  (`logic`; the menu holds "Start at login").

## 2026-11-30: round 42 (S1g, S1h)

- Asked by the owner: S1g to `platform`, S1h to `logic`. One item
  each; the same two agents.
- Before they went out: the script sets no temp folder (the cat
  makes no temp file; looked for), how the switch is handed to the
  menu decided (`login`, with `starts()` and `available()`), and
  S1h cut in two (S1h shows the switch, S1j turns it). All written
  into the checklist first.
- `platform`, S1g: new `start_cat.pyw` and
  `tests/test_start_script.py`, 12 test cases. Never run on
  Windows.
- `logic`, S1h: `Menu(..., login=None)` and the entry before Quit.
  19 new test cases. It noticed that Quit asks the switch on its
  way; that is the new item S1k.
- Both read and the suite run here: 1129 to 1160, none that existed
  changed.
- Docs: both items ticked with their notes; walkthrough section 63,
  its file map and a line in section 4. The spec is unchanged:
  nothing the user can see is different yet.
- Nothing committed. New since the last entry's list:
  `start_cat.pyw`, `tests/test_start_script.py`. Both agents are
  idle, nothing is running, no routine exists, no scratch files.
- Next, named and not sent: S1d (`platform`; switch it off), S1k
  (`logic`; Quit works whatever the switch does).

## 2026-11-30: round 43 (S1d, S1k)

- Asked by the owner: S1d to `platform`, S1k to `logic`. One item
  each; the same two agents.
- Before they went out: off decided (the value deleted, the key
  opened and never made, a missing value is a yes), and two tries
  for S1k (every key in `ENTRIES` moves three cases of a test that
  exists; only the keys that are not the switch's moves none). All
  written into the checklist first.
- `platform`, S1d: `stop_at_login()`. 13 new test cases. Never run
  on Windows.
- `logic`, S1k: one line of look-up in `Menu.choose`. 16 new test
  cases.
- Both read and the suite run here: 1160 to 1189, none that existed
  changed.
- Docs: both items ticked with their notes; walkthrough section 64
  and its file map. The spec is unchanged: nothing the user can see
  is different yet.
- Nothing committed. No file is new or newly changed since the
  last entry's list. Both agents are idle, nothing is running, no
  routine exists, no scratch files.
- Next, named and not sent: S1i (`platform`; the Windows menu draws
  the tick), S1j (`logic`; a choice turns the switch over).

## 2026-11-30: round 44 (S1i, S1j)

- Asked by the owner: S1i to `platform`, S1j to `logic`. One item
  each; the same two agents.
- Before they went out: how the tick is drawn decided (Tk's
  checkbutton item with a variable the menu keeps), what a choice
  asks of the switch decided (`set(on)`, the other way of what was
  read; the answer not looked at; works before the cat's start),
  and a try for S1j (one test that exists moves, S1h's "does
  nothing yet", in two of its four cases). All written into the
  checklist first.
- `platform`, S1i: `CatMenu.fill` draws a switch as a checkbutton;
  `CatMenu.ticks`. 13 new test cases; the test of Tk names got its
  two new names. Never run on Windows.
- `logic`, S1j: the choice turns the switch. The one test named
  rewritten in place; 7 new test cases.
- Both read and the suite run here: 1189 to 1209. Two tests that
  existed changed, both named beforehand.
- Docs: both items ticked with their notes; walkthrough section 65
  and its file map. The spec is unchanged: nothing the user can see
  is different yet.
- Nothing committed. Changed since the last entry's list:
  `deskcat/windows/menu.py`, `tests/test_windows_menu.py`. Both
  agents are idle, nothing is running, no routine exists, no
  scratch files.
- Next, named and not sent: S1f (`platform`; the app hands the
  menu a switch; to be cut first). For `logic` nothing is cut; the
  laser dot is next in the list of phase 2 and needs its plan
  first.

## 2026-11-30: chat `fun-shi-v2-alt` wrapped up

- Asked by the owner: wrap up, delete any automation or scheduled
  task this chat made, and keep any promise left open.
- Promises: none was open. The "next" named at the end of each
  reply is information and was not started.
- Running or scheduled: this chat made no routine and has none, no
  background task and no monitor; the two agents (`logic`,
  `platform`) have finished their last items and are idle; no
  `pytest` and no cat is running. Only this chat's own things were
  looked at.
- Checked once more: 1209 tests pass; the names the checklist and
  the walkthrough (sections 60 to 65) give for this chat's work are
  in the code (`Cat.pace_at` and its use in `_think`; in
  `deskcat/windows/startup.py` `starts_at_login`, `start_at_login`,
  `stop_at_login`, `login_command`, `RUN_KEY`, `VALUE_NAME`,
  `LONGEST_COMMAND`, `LOGIN_SCRIPT`; `start_cat.pyw`;
  `Entry.checked`, `Menu(..., login=None)` and the choice's
  `set`; `CatMenu.ticks` and `add_checkbutton`); 114 boxes ticked,
  8 open; W3k still has 33 lines.
- Done in this chat (rounds 39 to 44, one item for each agent in
  each, as the owner named them): a tired cat walks slower (E1b,
  E1c; with E1a that is whole, and the spec's section 6 says so);
  "start at login" for Windows in eleven small items: the question,
  on, the command, off, the script (S1a, S1b, S1c, S1d, S1g), the
  entry with a tick, shown, safe beside Quit, turned (S1e, S1h,
  S1k, S1j), and the Windows menu draws the tick (S1i).
- Not joined yet: `deskcat/windows/app.py` still makes its menu
  without a switch, so on a PC nothing of "start at login" is seen.
  That is S1f, named and not cut.
- Nothing is committed (the last commit is fb16fef). Git shows 12
  files changed and 4 new: the three docs, `CAT_COMPANION.md`,
  `run_cat.command` (its "can be run" mark only, from the setup);
  in `deskcat/`: `cat.py`, `menu.py`, `windows/menu.py`, new
  `windows/startup.py`; new `start_cat.pyw`; in `tests/`:
  `test_cat.py`, `test_loop.py`, `test_menu.py`,
  `test_windows_menu.py`, new `test_windows_startup.py` and
  `test_start_script.py`. `../PREFERENCES.md` was not changed. No
  scratch files, no `data/` folder.
- For whoever goes on: S1f (`platform`) is cut first: the thing
  that is handed in (a switch made of the four functions:
  `starts`, `available`, `set`), then the handing in at the one
  line in `windows/app.py` that makes the menu, then the lines for
  W3k. Those lines are collected under "For the owner's look" in
  S1a, S1b, S1c, S1d, S1g and S1i (the 260 characters, the right
  that deletes a value, Task Manager's own off-switch, a `%` in
  the folder's name, a mapped drive, a greyed-out switch's tick).
  `logic` has nothing cut: the laser dot is next in the list of
  phase 2 and needs its plan first (v1 has no frames for a run or
  a pounce). Waiting for the owner: the look on a Windows PC (W3k;
  W3, W3i and W3j hang on it). Parked: the macOS items 11d and 14d.
- The two agents live only in this chat; another chat starts its
  own two once. `../PREFERENCES.md` says two items for each agent
  in a round; in every round of this chat the owner named one
  each, so that rule was not changed. A fresh checkout needs its
  `.venv` made and `chmod +x run_cat.command` before the suite is
  green.

## 2026-11-30: chat `fun-shi-v2-dev` set up

- A new checkout at commit 158a19e, which holds rounds 39 to 44
  (committed by the owner's sync). The owner asked for
  `../PREFERENCES.md` to be read and the environment set up from
  it; all 11 sections were read and are followed from this turn.
  The file was not changed: no rule is new.
- Made, inside `cat_companion/` only: `.venv` (Python 3.15.2,
  pytest 9.2.0 from `requirements-dev.txt`, pip with
  `--no-cache-dir` and `PIP_CONFIG_FILE=/dev/null`), and
  `.venv/tmp` as `TMPDIR`. Both are ignored by Git.
- The suite's first run: 1208 passed, 1 failed
  (`test_launcher_can_be_double_clicked`: the checkout brings
  `run_cat.command` without its "can be run" mark). After
  `chmod +x run_cat.command`: 1209 passed. Git shows that file as
  changed, the mark only; no line of it or of any source file was
  edited.
- State: 114 boxes ticked, 8 open (11, 11d, 14, 14d parked for
  macOS; W3, W3i, W3j, W3k wait for the owner's look on a PC).
  Nothing runs in the background; no routine was made; the two
  agents (`logic`, `platform`) are not started yet in this chat.
- Next, not started: S1f for `platform`, cut first (the switch
  over the four functions of `windows/startup.py`); for `logic`
  the laser dot's plan.

## 2026-11-30: round 45 (S1l, LZ0)

- Asked by the owner: "S1F to platform and the laser dot plan to
  logic". One item each. The two agents (`platform`, `logic`) were
  started in this chat for this round; they are the two for all
  later rounds here.
- Before they went out: both were a little too big and were cut.
  S1f into S1l (the switch), S1m (the app hands it in), S1n (lines
  for W3k). The plan into LZ0 (the agent reads and reports) and
  the writing of the plan (the main agent). The switch's three
  answers decided. All written into the checklist first.
- `platform`, S1l: class `LoginSwitch` in
  `deskcat/windows/startup.py`. 18 new test cases; no test that
  existed changed; eight mutation checks. Never run on Windows.
- `logic`, LZ0: reading only. No run or pounce frames exist; the
  logic cannot learn the pointer off the cat; 13 proposed picks
  and about 16 small items, written down in the checklist as they
  came.
- Read and the suite run here: 1209 to 1227. One mutation check
  of my own on `available()` (2 failed, put back).
- Docs: both items ticked with their notes (116 ticked, 8 open);
  walkthrough section 66 and its file map. The spec is unchanged:
  nothing the user can see is different yet.
- Nothing committed. Changed since the setup entry:
  `deskcat/windows/startup.py`, `tests/test_windows_startup.py`
  and the three docs. Both agents are idle, nothing is running,
  no routine exists, no scratch files.
- Next, named and not sent: S1m (`platform`; the app hands the
  menu the switch). For `logic` nothing is cut until the laser
  dot's plan is written from the report (the main agent, docs
  only); its first item would be LZ1 (the chase as a state of the
  brain).

## 2026-11-30: round 46 (S1m, LZ1)

- Asked by the owner: "S1M for the platform and LZ1 for the
  logic". One item each; the same two agents.
- Before they went out: the laser dot's plan written into the
  checklist (four phases, the 13 picks of LZ0 decided, pick 2
  made exact for LZ1); for S1m a try on a copy (two tests that
  exist move, both named) and the rule that no test of the app
  reaches the registry. All in the checklist first.
- `platform`, S1m: the app hands the menu a `LoginSwitch`. 11 new
  test cases, the two named tests rewritten in place. "Start at
  login" is now joined end to end. Never run on Windows.
- `logic`, LZ1: the brain can chase for a minute (`chase()`,
  `end_chase()`, `CHASE_SECONDS`). 46 new test cases; no test
  that existed changed. Nothing calls it yet.
- Both read and the suite run here: 1227 to 1284. One mutation
  check of my own on the brain (21 failed, put back).
- Docs: both items ticked with their notes (118 ticked, 8 open);
  walkthrough section 67 and its file map; the spec's section 9
  says "start at login" is built for Windows.
- Nothing committed. Changed since the last entry's list:
  `deskcat/brain.py`, `tests/test_brain.py`,
  `deskcat/windows/app.py`, `tests/test_windows_app.py`,
  `CAT_COMPANION.md`. Both agents are idle, nothing is running,
  no routine exists, no scratch files.
- Next, named and not sent: LZ2 for `logic` (the cat takes the
  chase; to be looked at for its size first), LZP1 for `platform`
  (where the pointer is). S1n, the lines for W3k, is the main
  agent's.

## 2026-11-30: round 47 (LZ2a, LZP1)

- Asked by the owner: "LZ2 is going to logic and LZP1 is going to
  platform". One item each; the same two agents.
- Before they went out: LZ2 cut into LZ2a (told to chase, to
  stop, asked about it) and LZ2b (picked up, clicked); what
  `chase()` and `stop_chase()` do and what `pointer(window)`
  answers decided. All in the checklist first.
- `logic`, LZ2a: `Cat.chasing`, `chase()`, `stop_chase()`. 17 new
  test cases; no test that existed changed. One mutation cannot
  be seen yet (the show in `stop_chase()`), written down for LZ3.
- `platform`, LZP1: `pointer(window)` in `windows/window.py`. 15
  new test cases; the test of Tk's names got one line. Never run
  on Windows, and never on a real Tk.
- Both read and the suite run here: 1284 to 1316. One mutation
  check of my own on the cat (1 failed, put back).
- Docs: both items ticked with their notes (120 ticked, 8 open);
  walkthrough section 68 and its file map. The spec is unchanged:
  nothing the user can see is different yet.
- Nothing committed. Changed since the last entry's list:
  `deskcat/cat.py`, `tests/test_cat.py`,
  `deskcat/windows/window.py`, `tests/test_windows_window.py`.
  Both agents are idle, nothing is running, no routine exists, no
  scratch files.
- Next, named and not sent: LZ2b for `logic` (picked up, clicked),
  LZP2 for `platform` (the dot's window; to be looked at for its
  size first). S1n, the lines for W3k, is the main agent's.

## 2026-11-30: round 48 (LZ2b, LZP2a)

- Asked by the owner: "LZ2B is going for logic and LZP2 is for
  platform". One item each; the same two agents.
- Before they went out: LZP2 cut into LZP2a (the window made) and
  LZP2b (shown, hidden, placed); what `pick_up` and `poke` do to
  a chase decided; the dot's window decided (a `Toplevel`, 14
  pixels, `#ff1a1a`, the cat's key colour), and where its disc
  will stand to the pointer. All in the checklist first.
- `logic`, LZ2b: `pick_up` ends a chase, `poke` leaves it alone.
  9 new test cases; no test that existed changed. LZ2 is whole.
- `platform`, LZP2a: new `deskcat/windows/dot.py` and
  `tests/test_windows_dot.py` (10 tests). No file that existed
  was edited. Never run on Windows.
- Both read and the suite run here: 1316 to 1335. One mutation
  check of my own on the dot (1 failed, put back).
- Docs: both items ticked with their notes (122 ticked, 8 open);
  walkthrough section 69, its file map, and the list of files in
  section 3, which had fallen behind (`personality.py`,
  `fullscreen.py`, `startup.py`, `start_cat.pyw` were missing).
  The spec is unchanged: nothing the user can see is different.
- Nothing committed. New since the last entry's list:
  `deskcat/windows/dot.py`, `tests/test_windows_dot.py`. Both
  agents are idle, nothing is running, no routine exists, no
  scratch files.
- Next, named and not sent: LZ3 for `logic` (the cat runs to the
  pointer), LZP2b for `platform` (the dot shown, hidden, placed);
  both to be looked at for their size first. S1n, the lines for
  W3k, is the main agent's.

## 2026-11-30: round 49 (LZ3a, LZP2b)

- Asked by the owner: "LZ3 is for logic and LZP2B is for
  platform". One item each; the same two agents.
- Before they went out: both cut once more. LZ3 into LZ3a (the
  cat moves) and LZ3b (what it shows); "shown, hidden, placed"
  into LZP2b (shown, hidden) and LZP2c (placed). The run's rules
  decided (three times the walk, the reach of 8, the brain
  first, None stands). All in the checklist first.
- `logic`, LZ3a: `Cat.tick` takes `pointer_x`; a chasing cat
  runs toward it. 68 new test cases; no test that existed
  changed.
- `platform`, LZP2b: stopped before starting, because one test
  that exists holds the exact list of Tk's names in `dot.py` and
  `deiconify` is new; my brief had guessed otherwise. Allowed
  that one word; then `Dot.show()` and `Dot.hide()`, 6 new
  tests. Never run on Windows.
- Both read and the suite run here: 1335 to 1409. One mutation
  check of my own on the reach (1 failed, put back).
- Docs: both items ticked with their notes (124 ticked, 8 open);
  walkthrough section 70 and its file map. The spec is unchanged:
  nothing the user can see is different yet.
- Nothing committed. No new file since the last entry's list.
  Both agents are idle, nothing is running, no routine exists,
  no scratch files.
- Next, named and not sent: LZ3b for `logic` (what a chasing cat
  shows), LZP2c for `platform` (the dot put at a place). S1n,
  the lines for W3k, is the main agent's.

## 2026-11-30: round 50 (LZ3b, LZP2c)

- Asked by the owner: "LZ3B to logic and LZP2C to platform". One
  item each; the same two agents.
- Before they went out: both looked at for their size, each one
  thing, sent whole. What a chasing cat shows decided (the walk
  for "chasing and ran"); the dot's place decided (Tk's own
  counting, the lower right corner at the place). All in the
  checklist first.
- `logic`, LZ3b: the flag `_ran` and the branch in `_show`. 16
  new test cases; no test that existed changed. The mutation
  left open in LZ2a is closed.
- `platform`, LZP2c: `Dot.move_to(x, y)`. 16 new test cases; no
  test that existed changed. Never run on Windows.
- Both read and the suite run here: 1409 to 1441. The old
  mutation run again by me (1 failed, put back).
- Docs: both items ticked with their notes (126 ticked, 8 open);
  walkthrough section 71 and its file map. The spec is unchanged:
  nothing the user can see is different yet.
- Nothing committed. No new file since the last entry's list.
  Both agents are idle, nothing is running, no routine exists,
  no scratch files.
- Next, named and not sent: LZ4 for `logic` (the win), LZP3 for
  `platform` (the dot follows the pointer); both to be looked at
  for their size first, LZ4 with a try for the tests it moves.
  S1n, the lines for W3k, is the main agent's.

## 2026-11-30: chat `fun-shi-v2-dev` wrapped up

- Asked by the owner: wrap up, delete any routine or scheduled
  task this chat made, do any promise left open.
- Looked at, this chat only: no routine was ever made here, no
  background command or monitor is running, the two agents
  (`logic`, `platform`) are idle. Nothing to delete. No promise
  was open: the "next" in each report is information, and
  nothing in it was started.
- The suite once more: 1441 passed. 126 boxes ticked, 8 open
  (11, 11d, 14, 14d parked for macOS; W3, W3i, W3j, W3k wait for
  the owner's look on a PC).
- Done in this chat (rounds 45 to 50, one item for each agent in
  each, as the owner named them; six of the twelve named items
  were cut first and only their first part sent):
  "start at login" for Windows joined end to end (S1l the
  switch, S1m the app hands it to the menu; the spec's section 9
  says so); the laser dot planned (LZ0 the facts, then the plan
  with its four phases and 13 decisions in the checklist's round
  46) and begun: the brain can chase for a minute (LZ1), the cat
  can be told to chase and stop and meets a hand and a click
  rightly (LZ2a, LZ2b), runs to the pointer it is handed and
  shows the walk (LZ3a, LZ3b); Windows says where the pointer is
  (LZP1) and the dot's window is made, shown, hidden and placed
  (LZP2a, LZP2b, LZP2c).
- Not joined yet: nothing calls the chase or makes a dot. The
  loop does not take a pointer, the menu has no "Laser dot", the
  app joins nothing. On a PC nothing of the laser dot is seen.
- Nothing is committed (the last commit is 158a19e). Git shows
  15 files changed and 2 new: the three docs, `CAT_COMPANION.md`,
  `run_cat.command` (its "can be run" mark only, from the
  setup); in `deskcat/`: `brain.py`, `cat.py`, `windows/app.py`,
  `windows/startup.py`, `windows/window.py`, new
  `windows/dot.py`; in `tests/`: `test_brain.py`, `test_cat.py`,
  `test_windows_app.py`, `test_windows_startup.py`,
  `test_windows_window.py`, new `test_windows_dot.py`.
  `../PREFERENCES.md` was not changed. No scratch files, no
  `data/` folder.
- For whoever goes on, in the checklist's order: LZ4 for `logic`
  (the win: `land` once, then sit, when the minute is over; to
  be made exact and looked at for its size, with a try first for
  the about five tests of `test_cat.py` that hold "idle, not
  sitting" on that tick); LZP3 for `platform` (the dot follows
  the pointer on a timer of its own; to be looked at for its
  size: the timer, its rate, who starts and stops it, an error
  inside it); then LZ5 to LZ7, LZP4, LZP5, the art LZA1 to LZA4.
  S1n is the main agent's, docs only: the lines for W3k,
  collected from "For the owner's look" in S1a, S1b, S1c, S1d,
  S1g, S1i, S1l, S1m, and now also LZP1, LZP2a, LZP2b, LZP2c.
  Waiting for the owner: the look on a Windows PC (W3k; W3, W3i
  and W3j hang on it). Parked: the macOS items 11d and 14d.
- The two agents live only in this chat; another chat starts its
  own two once. `../PREFERENCES.md` says two items for each agent
  in a round; in every round of this chat the owner named one
  each, so that rule was not changed. A fresh checkout needs its
  `.venv` made and `chmod +x run_cat.command` before the suite is
  green. A test that holds the exact list of Tk's names a file
  uses stands in the window's and in the dot's tests: an item
  that adds a call on Tk is told it may add its name there.

## 2026-11-30: chat `fun-shi-v2-main` set up

- A new checkout at commit 8c66395, which holds rounds 45 to 50
  (committed by the owner's sync). The owner asked for
  `../PREFERENCES.md` to be read and followed as a habit, the
  environment made from it, and the share of the project that is
  done. All 11 sections were read and are followed from this
  turn. The file was not changed: no rule is new.
- Made, inside `cat_companion/` only: `.venv` (Python 3.15.2,
  pytest 9.2.0 from `requirements-dev.txt`, pip with
  `--no-cache-dir` and `PIP_CONFIG_FILE=/dev/null`), and
  `.venv/tmp` as `TMPDIR`. Both are ignored by Git.
- `chmod +x run_cat.command` was done before the first run (the
  checkout brings it without its "can be run" mark, and
  `test_launcher_can_be_double_clicked` fails without it). Git
  shows that file as changed, the mark only; no line of it or of
  any source file was edited. The suite: 1441 passed.
- How much is done, as told to the owner. v1: 88 of 96 boxes,
  92%; the 8 open ones all need a look by hand (W3, W3i, W3j,
  W3k on a Windows PC; 11, 11d, 14, 14d parked for macOS). Phase
  2: of the 41 features in its list, 3 are whole (personality,
  hiding on full screen and lock, start at login) and the laser
  dot is about a third built and not joined, so about 8%; "a
  tired cat walks slower" is also done and is not one of the 41.
  By boxes alone it is 126 of 134 (94%), which says too much:
  most of phase 2 is not split into boxes yet.
- Nothing runs in the background; no routine was made; the two
  agents (`logic`, `platform`) are not started yet in this chat.
- Next, not started: LZ4 for `logic` (the win; to be made exact
  and sized first), LZP3 for `platform` (the dot follows the
  pointer; to be sized first); S1n is the main agent's.

## 2026-11-30: round 51 (LZ4a, LZP3a)

- Asked by the owner: "LZ4 to logic and LZP3 to platform", and
  one-line replies (already the rule in `../PREFERENCES.md`
  section 1; the file was not changed). One item each. The two
  agents (`logic`, `platform`) were started in this chat, once,
  both in the foreground.
- Before they went out: both looked at for their size and both
  cut. LZ4 in two (LZ4a the land, LZ4b the sit after it), LZP3
  in three (LZP3a one step, LZP3b the timer, LZP3c joined to
  show and hide). Only LZ4a and LZP3a went out. Decided and
  written into the checklist first: the win is the minute's end
  and nothing else, the cat lands where it stands and is busy for
  it; `follow()` asks the dot's own window and stays put for
  (-1, -1) and a `TclError`. A try of LZ4a on a copy named the
  five functions of `tests/test_cat.py` that would move.
- `logic`, LZ4a: two lines in `Cat._think`. 16 new test cases;
  the five named tests changed for the land, three renamed.
- `platform`, LZP3a: `Dot.follow()`. 21 new test cases; the list
  of Tk's names got `winfo_pointerxy`. Never run on Windows.
- Changed by me after the read: the agent had gone round the
  test of Tk's names with `place = self.move_to; place(x, y)`.
  Now the source says `self.move_to(x, y)` and the test counts a
  call on `self` as the dot's own.
- Both read and the suite run here: 1441 to 1478. One mutation
  of each run again by me, each seen to fail and put back.
- Docs: both items ticked with their notes (128 ticked, 8 open);
  walkthrough section 72 and its file map. The spec is unchanged:
  nothing the user can see is different yet, because nothing
  starts a chase or makes a dot.
- Nothing committed (the last commit is 8c66395). Git shows 8
  files changed, none new: the three docs, `run_cat.command` (its
  mark only), `deskcat/cat.py`, `deskcat/windows/dot.py`,
  `tests/test_cat.py`, `tests/test_windows_dot.py`. Both agents
  are idle, nothing is running, no routine exists, no scratch
  files.
- Next, named and not sent: LZ4b for `logic` (the sit after the
  land), LZP3b for `platform` (the timer); both need a decision
  first. S1n, the lines for W3k, is the main agent's.

## 2026-11-30: round 52 (LZ4b, LZP3b)

- Asked by the owner: "LZ4B for logic and LZP3B for platform".
  One item each; the same two agents, sent to again and not
  started anew.
- Before they went out: both looked at for their size. LZ4b is
  one thing and went out whole; LZP3b was cut in two (starting
  the timer went out, stopping it is LZP3d). Decided and written
  into the checklist first: the win is remembered in `_won` and
  the cat is sat down where the land is cleared; the dot's step
  moves first and sets the next after it, 33 ms later, and a
  `TclError` ends the timer quietly. A try of LZ4b on a copy
  named the nine functions of `tests/test_cat.py` that would
  move.
- `logic`, LZ4b: the flag `_won`, four places in `cat.py`. 8 new
  test cases; the nine named tests changed for the sit, four
  renamed. One mutation cannot be seen and is written down.
- `platform`, LZP3b: `FOLLOW_MS`, `Dot.start()`, `Dot._step()`.
  25 new test cases; the list of Tk's names got `after`. Never
  run on Windows.
- Both read and the suite run here: 1478 to 1511. One mutation
  of each run again by me, each seen to fail and put back; my
  first one for the cat had not applied and was done again.
- Docs: both items ticked with their notes (130 ticked, 8 open);
  walkthrough section 73 and its file map. The spec is unchanged:
  nothing the user can see is different yet.
- Nothing committed (the last commit is 8c66395). Git shows the
  same 8 files changed, none new. Both agents are idle, nothing
  is running, no routine exists, no scratch files.
- Next, named and not sent: LZ5 for `logic` (the loop takes a
  pointer; to be looked at for its size first), LZP3d for
  `platform` (`Dot.stop()`). S1n, the lines for W3k, is the main
  agent's.

## 2026-11-30: round 53 (LZ5a, LZP3d)

- Asked by the owner: "LZ5 to logic and LCP3D to platform"; the
  second read as LZP3d, the item named last for `platform`, and
  said so in the reply. One item each; the same two agents.
- Before they went out: both looked at for their size. LZ5 names
  four things and was cut in two (LZ5a the pointer and the two
  things to ask went out; LZ5b is `chase(on)`). LZP3d is one
  thing and went out whole. Decided and written into the
  checklist first: what a pointer is, that a wrong one is refused
  when the loop is made, `can_chase` true before the start too,
  `chasing` false for a loop that is not running; `stop()` puts
  `_waiting` down before it asks Tk.
- `logic`, LZ5a: `Loop(window, path, rng, pointer=None)`,
  `can_chase`, `chasing`. 17 new test cases; no test that existed
  changed.
- `platform`, LZP3d: `Dot.stop()`. 15 new test cases; the list of
  Tk's names got `after_cancel`. It also made one sentence of
  `start()`'s words true and said so. Never run on Windows.
- Both read and the suite run here: 1511 to 1543. One mutation
  of each run again by me, each seen to fail and put back.
- Decided after the round: LZP3c (showing starts the timer,
  hiding stops it) is not built as an item; the app does both
  pairs in LZP5.
- Docs: both items ticked with their notes (132 ticked, 8 open);
  walkthrough section 74 and its file map. The spec is unchanged:
  nothing the user can see is different yet.
- Nothing committed (the last commit is 8c66395). Git shows 10
  files changed, none new: the 8 of before, `deskcat/loop.py`
  and `tests/test_loop.py`. Both agents are idle, nothing is
  running, no routine exists, no scratch files.
- Next, named and not sent: LZ5b for `logic` (`Loop.chase(on)`),
  LZP4 for `platform` (the app hands the pointer to the loop; to
  be cut first). S1n, the lines for W3k, is the main agent's.

## 2026-11-30: round 54 (LZ5b, LZP4a)

- Asked by the owner: "LZ5B to logic and LZP4 to platform". One
  item each; the same two agents.
- Before they went out: both looked at for their size. LZ5b is
  one thing and went out whole. LZP4 was cut in two (LZP4a the
  pointer as an x for the cat went out; LZP4b is the app handing
  it to the loop). Decided and written into the checklist first:
  `chase(on)` does nothing for a loop that is not running or has
  no pointer and draws the cat anew at once; the dot's x for the
  cat is the pointer's x less half the side of the cat's window.
- `logic`, LZ5b: `Loop.chase(on)`. 35 new test cases; no test
  that existed changed.
- `platform`, LZP4a: `pointer_x(window)` in `windows/window.py`.
  27 new test cases; no test that existed changed. It also made
  one sentence of `pointer()`'s words true and said so. Never
  run on Windows.
- Both read and the suite run here: 1543 to 1605. One mutation
  of each run again by me, each seen to fail and put back.
- Docs: both items ticked with their notes (134 ticked, 8 open);
  walkthrough section 75 and its file map. The spec is unchanged:
  nothing the user can see is different yet.
- Nothing committed (the last commit is 8c66395). Git shows 12
  files changed, none new: the 10 of before,
  `deskcat/windows/window.py` and `tests/test_windows_window.py`.
  Both agents are idle, nothing is running, no routine exists,
  no scratch files.
- Next, named and not sent: LZ6 for `logic` (the loop asks the
  pointer while chasing; to be looked at for its size first),
  LZP4b for `platform` (the app hands the pointer to the loop).
  S1n, the lines for W3k, is the main agent's.

## 2026-11-30: round 55 (LZ6a, LZP4b)

- Asked by the owner: "LZ6 to logic and LZP4B to platform". One
  item each; the same two agents.
- Before they went out: both tried on a copy by me and put back.
  LZ6 was cut in two (LZ6a the asking went out; LZ6b is "a bad
  answer counts as none"); the try named three functions of
  `tests/test_loop.py` that would move. LZP4b is one thing and
  went out whole; the try showed 13 functions of
  `tests/test_windows_app.py` failing, twelve of them only for
  the fake loop's three arguments. All written into the
  checklist first.
- `logic`, LZ6a: one line in `Loop.tick`. 7 new test cases; of
  the three named tests one was replaced and two changed a
  count.
- `platform`, LZP4b: the import and the one line in `_stay`. 2
  new test functions; the fake loop takes a fourth thing and the
  loop's test holds the partial. Never run on Windows.
- Both read and the suite run here: 1605 to 1614. One mutation
  of each run again by me, each seen to fail and put back.
- Docs: both items ticked with their notes (136 ticked, 8 open);
  walkthrough section 76 and its file map. The spec is unchanged:
  nothing the user can see is different yet.
- Nothing committed (the last commit is 8c66395). Git shows 14
  files changed, none new: the 12 of before,
  `deskcat/windows/app.py` and `tests/test_windows_app.py`. Both
  agents are idle, nothing is running, no routine exists, no
  scratch files.
- Next, named and not sent: LZ6b for `logic` (a bad answer counts
  as none), LZP5 for `platform` (the app makes a dot and shows it
  while the cat chases; to be cut first). Then LZ7, the menu's
  entry. S1n, the lines for W3k, is the main agent's.

## 2026-11-30: round 56 (LZ6b, LZP5a)

- Asked by the owner: "LZ6B to logic and LZP5 to platform". One
  item each; the same two agents.
- Before they went out: LZ6b looked at and sent whole. LZP5 cut
  in three (LZP5a the app makes a dot went out; LZP5b shows it
  while the cat chases; LZP5c a cat sent away takes it along).
  LZP5a tried on a copy by me, twice: 76 cases fail for a fake
  tkinter without a Toplevel, and none once `loaded_app()` knows
  the dot's fakes. Decided and written into the checklist first:
  a real number is what the cat takes for one; the dot is made
  before the loop, so an error out of it comes out as one out of
  the window does (the agent had proposed after the start).
- `logic`, LZ6b: `_place(answer)` and its use in `tick`. 34 new
  test cases; no test that existed changed.
- `platform`, LZP5a: the import and `dot = Dot(root)`. 5 new test
  cases; `loaded_app()` knows the dot's fakes. Never run on
  Windows.
- Both read and the suite run here: 1614 to 1653. One mutation
  of each run again by me, each seen to fail and put back.
- Docs: both items ticked with their notes (138 ticked, 8 open);
  walkthrough section 77 and its file map. The spec is unchanged:
  nothing the user can see is different yet.
- Nothing committed (the last commit is 8c66395). Git shows the
  same 14 files changed, none new. Both agents are idle, nothing
  is running, no routine exists, no scratch files.
- Next, named and not sent: LZ7 for `logic` (the menu's entry;
  two items, the entry first), LZP5b for `platform` (the dot is
  shown while the cat chases). S1n, the lines for W3k, is the
  main agent's.

## 2026-11-30: chat `fun-shi-v2-main` wrapped up

- Asked by the owner: wrap up the chat, and do first whatever was
  promised and not done. No promise was open: the "next" named at
  the end of each round is information, not a promise, and none
  of it was started. Nothing was running in this chat: no
  background command, no monitor, no routine was ever made, and
  the two agents (`logic`, `platform`) are idle.
- The suite once more: 1653 passed. 138 boxes ticked, 8 open (11,
  11d, 14, 14d parked for macOS; W3, W3i, W3j, W3k wait for the
  owner's look on a Windows PC).
- What this chat did, rounds 51 to 56, one item for each agent in
  each: the cat lands when its chase's minute is over and then
  sits (LZ4a, LZ4b); the loop takes a pointer, says whether it
  can chase and is chasing, starts and stops a chase, asks the
  pointer on each tick of one and takes a bad answer for none
  (LZ5a, LZ5b, LZ6a, LZ6b); the dot goes to the pointer, follows
  it on a timer that can be started and stopped (LZP3a, LZP3b,
  LZP3d); Windows says where the dot is as an x for the cat, the
  app hands that to the loop and makes a dot (LZP4a, LZP4b,
  LZP5a).
- Not joined yet: the menu has no "Laser dot", so nothing starts
  a chase, and the app never shows its dot. On a PC nothing of
  the laser dot is seen.
- Nothing is committed (the last commit is 8c66395). Git shows
  14 files changed and none new: the three docs,
  `run_cat.command` (its "can be run" mark only, from the
  setup); in `deskcat/`: `cat.py`, `loop.py`, `windows/app.py`,
  `windows/dot.py`, `windows/window.py`; in `tests/`:
  `test_cat.py`, `test_loop.py`, `test_windows_app.py`,
  `test_windows_dot.py`, `test_windows_window.py`.
  `../PREFERENCES.md` was not changed. No scratch files, no
  `data/` folder.
- For whoever goes on, in the checklist's order: LZ7 for `logic`,
  in two (LZ7a the entry after Sleep, only for a loop that can
  chase, ticked while it chases; LZ7b choosing it calls
  `loop.chase(not loop.chasing)`), with two things to decide
  first: `NoLoop` in `tests/test_windows_startup.py` knows no
  `can_chase`, and `choose` looks keys up in `ENTRIES` when
  there is a login switch. LZP5b for `platform` (the dot is
  started and then shown while the cat chases, hidden and then
  stopped after; the fake loop needs `chasing = False`; a try
  first), then LZP5c (a cat sent away takes the dot along). Then
  the art, LZA1 to LZA4. S1n is the main agent's, docs only: the
  lines for W3k, collected from "For the owner's look" in the
  S1 items and in LZP1 to LZP5a.
- The two agents live only in this chat; another chat starts its
  own two once. `../PREFERENCES.md` says two items for each agent
  in a round; in every round of this chat the owner named one
  each, so that rule was not changed. A fresh checkout needs its
  `.venv` made and `chmod +x run_cat.command` before the suite is
  green.

## 2026-11-30: chat `fun-shi-v2-work` set up

- A new checkout at commit 7d88cd6, which holds rounds 51 to 56
  (committed by the owner's sync). The owner first asked for the
  share of the project that is done, then for
  `../PREFERENCES.md` to be read and followed as a habit and the
  environment made from it. All 11 sections were read and are
  followed from this turn. The file was not changed: no rule is
  new.
- Made, inside `cat_companion/` only: `.venv` (Python 3.15.2,
  pytest 9.2.0 from `requirements-dev.txt`, pip with
  `--no-cache-dir` and `PIP_CONFIG_FILE=/dev/null`), and
  `.venv/tmp` as `TMPDIR`. Both are ignored by Git.
- `chmod +x run_cat.command` was done before the first run (the
  checkout brings it without its "can be run" mark, and
  `test_launcher_can_be_double_clicked` fails without it). Git
  shows that file as changed, the mark only; no line of it or of
  any source file was edited. The suite: 1653 passed.
- How much is done, as told to the owner. v1: 88 of 96 boxes,
  92%; the 8 open ones all need a look by hand (W3, W3i, W3j,
  W3k on a Windows PC; 11, 11d, 14, 14d parked for macOS). Phase
  2: of the 41 features in its list, 3 are whole (personality,
  hiding on full screen and lock, start at login) and the laser
  dot is about two thirds built and not joined (LZ1 to LZ6,
  LZP1 to LZP4 and LZP5a done; LZ7, LZP5b, LZP5c and the art
  LZA1 to LZA4 open), so about 9%. All boxes together: 138 of
  146 ticked.
- The two agents are not started in this chat yet. Next, not
  started: LZ7a for `logic` (two things to decide first, see the
  wrap-up entry above), LZP5b for `platform` (a try first), S1n
  for the main agent.

## 2026-11-30: round 57 (LZP5b, LZ7a)

- Asked by the owner: "LZ7A to logic and LZP5B to platform". The
  two agents of this chat were started (`platform`, `logic`), one
  item each, both whole as cut in round 56.
- One after the other and not side by side: a try on a copy
  showed that LZ7a moves tests in `tests/test_windows_app.py`,
  the file LZP5b writes into. LZP5b went first.
- LZP5b (`platform`): in the app's `tick()`, after the driver's
  tick, `loop.chasing` is asked once; when a chase is found the
  dot is started and then shown, when none is found any more it
  is hidden and then stopped; the flag `dot_out`. The fake loop
  got `chasing = False`. 5 new test cases, 16 mutation checks.
  1658 passed.
- LZ7a (`logic`): the menu holds "Laser dot" right after Sleep
  for a loop that can chase, ticked while the cat chases, asked
  on every read; `choose` finds the key without asking the login
  switch and does nothing for it yet. The try was run again
  before it went out and found one more test that would move
  (LZP5b's new one); the fake loop got `can_chase = False` and
  that test stayed. Moved with it, as named: `NoLoop`, and four
  places in `tests/test_windows_app.py` (the app's menu holds
  seven entries now). 16 new test cases, 26 mutation checks.
  1674 passed.
- Checked by the main agent for each: the change read, the suite
  run, one mutation run again and put back.
- Docs: the checklist's round 57 (decisions, both items, what is
  not sent), the walkthrough's file map and section 78. The spec
  was not changed: the laser dot is not joined yet.
- Nothing is committed (the last commit is 7d88cd6). Changed:
  the three docs, `run_cat.command` (its "can be run" mark only);
  `deskcat/menu.py`, `deskcat/windows/app.py`;
  `tests/test_menu.py`, `tests/test_windows_app.py`,
  `tests/test_windows_startup.py`. No new file, no scratch file.
- Next, not sent: LZ7b for `logic` (choosing the entry turns the
  chase over; a try first), LZP5c for `platform` (a cat sent away
  takes the dot along; to be sized first), S1n for the main
  agent.

## 2026-11-30: round 58 (LZ7b, LZP5c)

- Asked by the owner: "LZ7B to logic and LZP5C to platform". The
  same two agents, one item each, both whole, side by side (the
  tries on a copy showed no shared test).
- LZ7b (`logic`): choosing "Laser dot" tells the loop the other
  way than the entry shows, `loop.chase(not entry.checked)`,
  after the look whether the cat has started; nothing drawn or
  saved by the menu. The two named tests changed, 5 new
  functions, 15 mutation checks.
- LZP5c (`platform`): in `watch()` a cat that is sent away has
  its dot hidden, then stopped, and `dot_out` put down; the tick
  on the way back brings it out again when the cat still chases.
  6 new test cases, no test changed, 12 mutation checks. Seen: a
  chase lives through a long time away.
- 1685 passed. Checked by the main agent for each: the change
  read, the suite run, one mutation run again and put back.
- The laser dot's phases A and B are whole: on Windows the menu
  starts and stops the chase and the dot comes and goes with it.
  It runs with the walk's frames; never run on a PC.
- Docs: the checklist's round 58, the walkthrough's file map and
  section 79, and five lines in the spec's section 5 that say
  what is built.
- Nothing is committed (the last commit is 7d88cd6). Changed
  since then: the four docs, `run_cat.command` (its "can be run"
  mark only); `deskcat/menu.py`, `deskcat/windows/app.py`;
  `tests/test_menu.py`, `tests/test_windows_app.py`,
  `tests/test_windows_startup.py`. No new file, no scratch file.
- Next, not sent: LZA1 run frames for `logic` (to be sized
  first), LZP6 for `platform` (a test only: the choice in the
  real app brings the dot out), then LZP7 (the words of
  `dot.py`); phase D's lines are the main agent's.

## 2026-11-30: round 59 (LZA1a, LZP6)

- Asked by the owner: "LZ A1 to logic and LZ P6 to platform".
  The same two agents, one item each, side by side. LZA1 was cut
  first: LZA1a (the frames drawn) went out, LZA1b (into the
  table) did not. LZP6 went out whole.
- LZA1a (`logic`): `RUN` in `deskcat/sprites.py`, six frames of
  one bound, only rows 27 to 31 redrawn, one frame with no foot
  on the ground. In no table and used by nothing. 31 new test
  cases (24 of them the tests for every frame), no test changed,
  22 mutation checks.
- LZP6 (`platform`): two tests in `tests/test_windows_app.py`
  that choose "Laser dot" in the real app and see the chase, the
  dot and the tick, and all of it taken back. No line of the app
  changed; six breaks seen to fail and put back.
- 1717 passed. Checked by the main agent for each: the change
  read (the frames as text), the suite run, one mutation run
  again and put back.
- Set right in the checklist: "should a cat sent away end its
  chase" was named as open in round 58; it was decided in round
  46 (the chase waits) and is built that way.
- Docs: the checklist's round 59 and the walkthrough's section
  80. The spec was not changed: its table still has Run as
  "later", which is true until the frames are shown.
- Nothing is committed (the last commit is 7d88cd6). Changed
  since then: the four docs, `run_cat.command` (its "can be run"
  mark only); `deskcat/menu.py`, `deskcat/sprites.py`,
  `deskcat/windows/app.py`; `tests/test_menu.py`,
  `tests/test_sprites.py`, `tests/test_windows_app.py`,
  `tests/test_windows_startup.py`. No new file, no scratch file.
- Next, not sent: LZA1b for `logic` ("run" into the table; a try
  first), LZP7 for `platform` (the words of `dot.py`); then LZA2.

## 2026-11-30: round 60 (LZA1b, LZP7)

- Asked by the owner: "LZ A1B to Logic, LZ P7 to Platform". The
  same two agents, one item each, side by side, both whole.
- LZA1b (`logic`): "run" stands in `ANIMATIONS` right after
  "walk", six frames at ten a second, looping; nothing plays it
  yet. The three named tests of `tests/test_sprites.py` changed,
  one new test, 13 mutation checks.
- LZP7 (`platform`): words only in `deskcat/windows/dot.py` (the
  first lines and `_step`'s). The file's code has the checksum it
  had.
- 1718 passed. Checked by the main agent for each: the change
  read, the suite run; for LZA1b one mutation run again and put
  back.
- Docs: the checklist's round 60, the walkthrough's file map and
  section 81, the spec's table (Run: drawn, not shown yet).
- Nothing is committed (the last commit is 7d88cd6). Changed
  since then: the four docs, `run_cat.command` (its "can be run"
  mark only); `deskcat/menu.py`, `deskcat/sprites.py`,
  `deskcat/windows/app.py`, `deskcat/windows/dot.py`;
  `tests/test_menu.py`, `tests/test_sprites.py`,
  `tests/test_windows_app.py`, `tests/test_windows_startup.py`.
  No new file, no scratch file.
- Next, not sent: LZA2 for `logic` (a chasing cat that ran shows
  "run"; a try first), LZA3 for `platform` (the pounce frames,
  to be cut first; outside its role, since nothing of its own is
  left in the laser dot).

## 2026-11-30: chat `fun-shi-v2-work` wrapped up

- Asked by the owner: to wrap the chat up and to fulfil any
  promise that is still open. None is open: every round's "next"
  was a list for the owner, not a promise, and nothing of it was
  started.
- Nothing runs: no background command, no monitor, no routine
  (none was made in this chat), and both agents have finished.
- The suite once more: 1718 passed.
- The docs against the code: one line of the spec was behind
  (section 5 said the run frames are not drawn); it now says
  they are drawn and not shown yet. The rest holds.
- What this chat did, rounds 57 to 60, on top of commit 7d88cd6:
  the menu holds "Laser dot" and choosing it starts and stops
  the chase (LZ7a, LZ7b); the app brings the dot out while the
  cat chases and a cat that is sent away takes it along (LZP5b,
  LZP5c); a test holds the joined thing in the real app (LZP6);
  the six run frames are drawn and stand in the table as "run"
  (LZA1a, LZA1b); the dot's own words are true (LZP7). The laser
  dot's phases A and B are whole. 146 boxes ticked, 8 open (all
  eight wait for the owner's look: W3, W3i, W3j, W3k on a PC;
  11, 11d, 14, 14d parked for macOS).
- Nothing is committed. Git shows 13 files changed and none new:
  the four docs; `run_cat.command` (its "can be run" mark only,
  from the setup); in `deskcat/`: `menu.py`, `sprites.py`,
  `windows/app.py`, `windows/dot.py`; in `tests/`:
  `test_menu.py`, `test_sprites.py`, `test_windows_app.py`,
  `test_windows_startup.py`. `../PREFERENCES.md` was not changed.
  No scratch files, no `data/` folder.
- For whoever goes on, in the checklist's order: LZA2 for
  `logic` (in `Cat._show` a chasing cat that ran shows "run" and
  not "walk"; a try first, since the tests that expect the
  walk's frames in a chase move, maybe in `test_loop.py` and the
  app's tests too). LZA3 for `platform`, outside its role (the
  pounce frames, 5 in the spec; cut first as LZA1 was: drawn,
  then into the table). Then LZA4 (the win plays the pounce).
  LZD is the main agent's, docs only: the lines for W3k, with
  S1n, collected from "For the owner's look" in the S1 and LZ
  items, and the spec's section 5 in full. Known and not an item
  yet: an error in a later step of the dot's timer goes into Tk.
- The two agents live only in this chat; another chat starts its
  own two once. `../PREFERENCES.md` says two items for each agent
  in a round; in every round of this chat the owner named one
  each, so that rule was not changed. A fresh checkout needs its
  `.venv` made and `chmod +x run_cat.command` before the suite is
  green.

## 2026-11-30: chat `fun-shi-v2-next` set up

- A new checkout at commit dc75b16, which holds rounds 57 to 60
  (committed by the owner's sync). The owner asked for
  `../PREFERENCES.md` to be read and followed as a habit in this
  chat and the environment made from it. All 11 sections (134
  lines) were read and are followed from this turn. The file was
  not changed: no rule is new.
- Made, inside `cat_companion/` only: `.venv` (Python 3.15.2,
  pytest 9.2.0 from `requirements-dev.txt`, pip with
  `--no-cache-dir` and `PIP_CONFIG_FILE=/dev/null`), and
  `.venv/tmp` as `TMPDIR`. Both are ignored by Git.
- `chmod +x run_cat.command` was done before the first run (the
  checkout brings it without its "can be run" mark, and
  `test_launcher_can_be_double_clicked` fails without it). Git
  shows that file as changed, the mark only; no line of it or of
  any source file was edited. The suite: 1718 passed.
- Where things stand: 146 boxes ticked, 8 open (all eight wait
  for the owner's look: W3, W3i, W3j, W3k on a Windows PC; 11,
  11d, 14, 14d parked for macOS).
- The two agents are not started in this chat yet. Next, not
  started: LZA2 for `logic` (a try first), LZA3 for `platform`
  (cut first: drawn, then into the table), LZD for the main
  agent.

## 2026-11-30: round 61 (LZA2, LZA3a)

- Asked by the owner: "LZA 2 for logic and LZA 3 for platform".
  The two agents were started in this chat (once), one item each,
  side by side. LZA2 went out whole; LZA3 was cut first and its
  first part, LZA3a, went out.
- LZA2 (`logic`): a chasing cat that ran in a tick shows "run"
  and not "walk" (one name in `Cat._show`, and its words). The 12
  named tests of `tests/test_cat.py` and `tests/test_loop.py`
  changed, one new test, 8 mutation checks.
- LZA3a (`platform`): `POUNCE` in `deskcat/sprites.py`, five
  frames of one leap on the spot, with a helper `_lifted`; in no
  table, used by nothing. 6 new tests and 20 more cases of the
  tests for every frame, 23 mutation checks.
- 1745 passed. Checked by the main agent for each: the change
  read, the suite run, one mutation run again and put back; the
  five frames looked at as text.
- Docs: the checklist's round 61, the walkthrough's file map and
  section 82, the spec's table and section 5 (Run: shown; Pounce:
  drawn, not shown yet).
- Nothing is committed (the last commit is dc75b16). Changed
  since then: the four docs, `run_cat.command` (its "can be run"
  mark only); `deskcat/cat.py`, `deskcat/sprites.py`;
  `tests/test_cat.py`, `tests/test_loop.py`,
  `tests/test_sprites.py`. No new file, no scratch file.
- Next, not sent: LZA3b for `platform` ("pounce" into the table;
  a try first), LZA4 for `logic` after it (the win plays the
  pounce; to be sized first); LZA2w (words above "run" in
  `sprites.py`) is the same file as LZA3b.

## 2026-11-30: round 62 (LZA3b, LZA4a)

- Asked by the owner: "LZA3B for platform and LZA4 for logic".
  The same two agents, one item each, side by side. LZA3b went
  out whole. LZA4 was tried on a copy first (21 test functions in
  three files fail with the one name) and cut; its first part,
  LZA4a, went out.
- LZA3b (`platform`): "pounce" stands in `ANIMATIONS` at the
  end, after "land", five frames at ten a second, played once;
  nothing plays it yet. The four named tests of
  `tests/test_sprites.py` changed, one new test, 20 mutation
  checks.
- LZA4a (`logic`): tests only, in `tests/test_cat.py`: `WIN`,
  `WIN_FRAMES`, `WIN_TICKS` above `winner`, and the tests of the
  win hold the name, the frames and the ticks by them; 13 names
  set right; no test added or removed. Six mutations of `cat.py`
  fail the same tests before and after.
- 1746 passed. Checked by the main agent for each: the change
  read, the suite run, one mutation run again and put back. The
  try for LZA4b run again: 5 tests fail (4 in
  `tests/test_loop.py`, 1 in `tests/test_menu.py`), where 21 did.
- Docs: the checklist's round 62, the walkthrough's file map and
  section 83, the spec's table and section 5 (Pounce: in the
  table, not shown yet).
- Nothing is committed (the last commit is dc75b16). Changed
  since then: the four docs, `run_cat.command` (its "can be run"
  mark only); `deskcat/cat.py`, `deskcat/sprites.py`;
  `tests/test_cat.py`, `tests/test_loop.py`,
  `tests/test_sprites.py`. No new file, no scratch file.
- Next, not sent: LZA4b for `logic` (the win plays the pounce;
  the try again first), LZA2w for `platform` (words only in
  `sprites.py`; best after LZA4b).

## 2026-11-30: round 63 (LZA4b)

- Asked by the owner: "LZA4B for logic and only one agent this
  time". One item, `logic` alone; `platform` got nothing. The try
  was run again first (5 tests) and the item went out whole.
- LZA4b (`logic`): the cat that has won shows "pounce" and not
  "land" (one name in `Cat._show`, and the words of `cat.py`);
  `WIN = "pounce"` in `tests/test_cat.py`; the five named tests
  of `tests/test_loop.py` and `tests/test_menu.py` changed and
  take `WIN` from the cat's tests; one more test holds both first
  frames. No new test. 12 mutation checks.
- 1746 passed. Checked by the main agent: the change read, the
  suite run, one mutation run again and put back.
- The laser dot's phase C is whole: run and pounce are drawn, in
  the table and shown.
- Docs: the checklist's round 63, the walkthrough's file map and
  section 84, the spec's table and section 5.
- Nothing is committed (the last commit is dc75b16). Changed
  since then: the four docs, `run_cat.command` (its "can be run"
  mark only); `deskcat/cat.py`, `deskcat/sprites.py`;
  `tests/test_cat.py`, `tests/test_loop.py`,
  `tests/test_menu.py`, `tests/test_sprites.py`. No new file, no
  scratch file.
- Next, not sent: LZAw (words only in `sprites.py` and
  `menu.py`; to be sized first), LZD for the main agent.

## 2026-11-30: round 64 (LZAw1, LZAw2)

- Asked by the owner: "work on that next one" (LZAw). Words only
  in two files, so cut by file: LZAw1 for `platform`
  (`deskcat/sprites.py`), LZAw2 for `logic` (`deskcat/menu.py`),
  side by side.
- LZAw1: the three places that said "nothing plays it yet" say
  who plays the run and the pounce. LZAw2: the two places that
  said "held, falling or landing" name the pounce of a win too.
- No code and no test changed: each file's code has the checksum
  taken before the items went out. 1746 passed.
- Docs: the checklist's round 64, the walkthrough's section 85.
- Nothing is committed (the last commit is dc75b16). Changed
  since then: the four docs, `run_cat.command` (its "can be run"
  mark only); `deskcat/cat.py`, `deskcat/menu.py`,
  `deskcat/sprites.py`; `tests/test_cat.py`,
  `tests/test_loop.py`, `tests/test_menu.py`,
  `tests/test_sprites.py`. No new file, no scratch file.
- Next, not sent: LZAw3 (two loose places in words, found in
  this round), LZD for the main agent.

## 2026-11-30: round 65 (LZAw3)

- Asked by the owner: "LZAW 32, and only one ... not two agents
  for this turn" (dictated; read as LZAw3). One item, `logic`
  alone; `platform` got nothing. It went out whole.
- LZAw3: three comments. In `deskcat/sprites.py` the pounce's
  speed is "as the walk, the run, the fall and the land go"; in
  `deskcat/cat.py` two places say "no random number" where they
  said "nothing ... drawn".
- No code and no test changed: each file's code has the checksum
  taken before the item went out. 1746 passed.
- Docs: the checklist's round 65, the walkthrough's section 86.
- Nothing is committed (the last commit is dc75b16). Changed
  since then: the four docs, `run_cat.command` (its "can be run"
  mark only); `deskcat/cat.py`, `deskcat/menu.py`,
  `deskcat/sprites.py`; `tests/test_cat.py`,
  `tests/test_loop.py`, `tests/test_menu.py`,
  `tests/test_sprites.py`. No new file, no scratch file.
- Next, not started: LZD for the main agent (docs only; to be
  sized first); after it the furniture's plan.

## 2026-11-30: round 66 (LZD1)

- Asked by the owner: "LCD" (dictated; read as LZD). The main
  agent's own item, docs only; the two agents got nothing. LZD
  was cut in three (the lines for "Start at login", the lines for
  the laser dot, the spec's section 5) and the first part done.
- LZD1 (this is S1n): W3k has lines 34 to 41, from the "For the
  owner's look" notes of S1a, S1b, S1c, S1d, S1g, S1i, S1l and
  S1m. The number in line 40 was tried with `login_command`
  first (107 characters of folder path are taken, 108 are not).
  One note left out with its reason; one line added that is from
  no item (a moved cat's tick).
- No code changed. 1746 passed.
- Docs: the checklist (W3k and round 66), the walkthrough's
  section 87.
- Nothing is committed (the last commit is dc75b16). Changed
  since then: the four docs, `run_cat.command` (its "can be run"
  mark only); `deskcat/cat.py`, `deskcat/menu.py`,
  `deskcat/sprites.py`; `tests/test_cat.py`,
  `tests/test_loop.py`, `tests/test_menu.py`,
  `tests/test_sprites.py`. No new file, no scratch file.
- Next, not started: LZD2 (the laser dot's lines for W3k), then
  LZD3 (the spec's section 5), both the main agent's.

## 2026-11-30: chat `fun-shi-v2-next` wrapped up

- Asked by the owner: to wrap up, and to fulfil any promise left
  open. None is open: every reply named what is next, as
  information, and nothing of it was promised or begun. Nothing
  runs in the background: no routine was made in this chat, both
  agents have finished, no command is left running.
- The suite once more: 1746 passed.
- The docs against the code: the walkthrough's file map
  (`sprites.py`, `cat.py`, `menu.py`), the spec's table and its
  laser dot lines say what the code does (the run and the pounce
  drawn, in the table and shown). Nothing was behind.
- What this chat did, rounds 61 to 66, on top of commit dc75b16:
  a chasing cat that ran shows the run (LZA2); the five pounce
  frames are drawn and stand in the table as "pounce", played
  once (LZA3a, LZA3b); the tests of the win take what it shows
  from one place, and the win plays the pounce (LZA4a, LZA4b);
  the words of `sprites.py`, `menu.py` and `cat.py` say so
  (LZAw1, LZAw2, LZAw3); the owner's list W3k has lines 34 to 41
  for "Start at login" (LZD1, which is S1n). The laser dot's
  phases A, B and C are whole. 155 boxes ticked, 8 open (all
  eight wait for the owner's look: W3, W3i, W3j, W3k on a PC;
  11, 11d, 14, 14d parked for macOS).
- Nothing is committed. Git shows 12 files changed and none new:
  the four docs; `run_cat.command` (its "can be run" mark only,
  from the setup); in `deskcat/`: `cat.py`, `menu.py`,
  `sprites.py`; in `tests/`: `test_cat.py`, `test_loop.py`,
  `test_menu.py`, `test_sprites.py`. `../PREFERENCES.md` was not
  changed. No scratch files, no `data/` folder.
- For whoever goes on, in the checklist's order: LZD2, the main
  agent's, docs only (the laser dot's lines for W3k, from about
  18 "For the owner's look" notes in LZP1 to LZP6, LZ7b, LZA1a,
  LZA3a and LZA4b; to be looked at for its size again first).
  LZD3, the same (the spec's section 5 on the laser dot, in
  full). Then phase 2's next feature, the furniture, which needs
  its plan first, as the laser dot did: a reading-only report by
  `logic`, then the picks by the main agent. Known and not items
  yet: an error in a later step of the dot's timer goes into Tk;
  no test holds that every leg of the pounce is closed; a cat
  whose folder was moved shows a tick for the old place (W3k
  line 41).
- The two agents live only in this chat; another chat starts its
  own two once. `../PREFERENCES.md` says two items for each agent
  in a round; in every round of this chat the owner named one
  each, and twice one agent only, so that rule was not changed. A
  fresh checkout needs its `.venv` made and `chmod +x
  run_cat.command` before the suite is green.


## 2026-12-01: chat `fun-shi-v2-lab` set up

- A new checkout at commit 9899f70, which holds rounds 61 to 66
  (committed by the owner's sync). The owner asked for
  `../PREFERENCES.md` to be read and followed in this chat and
  the whole environment set up from it. All 11 sections (134
  lines) were read and are followed from this turn. The file was
  not changed: no rule is new.
- Made, inside `cat_companion/` only: `.venv` (Python 3.15.2,
  pytest 9.2.0 from `requirements-dev.txt`, pip with
  `--no-cache-dir` and `PIP_CONFIG_FILE=/dev/null`), and
  `.venv/tmp` as `TMPDIR`. Both are ignored by Git.
- `chmod +x run_cat.command` was done before the first run (the
  checkout brings it without its "can be run" mark, and
  `test_launcher_can_be_double_clicked` fails without it). Git
  shows that file as changed, the mark only; no line of it or of
  any source file was edited. The suite: 1746 passed.
- Where things stand: 155 boxes ticked, 8 open (all eight wait
  for the owner's look: W3, W3i, W3j, W3k on a Windows PC; 11,
  11d, 14, 14d parked for macOS).
- The two agents are not started in this chat yet. Next, not
  started: LZD2 (the laser dot's lines for W3k) and LZD3 (the
  spec's section 5), both the main agent's and docs only; then
  the furniture's plan, which begins with a reading-only report
  by `logic`. `platform` has no item cut yet: one is to be cut
  for it from the furniture's plan or from the known points
  (the dot's timer error that goes into Tk).

## 2026-12-01: round 67 (LZD2a, FU0)

- Asked by the owner: "LZD 2 and the furniture plan for Logic".
  Both were looked at for their size first and cut; the first
  part of each was done. `platform` got nothing in this round.
- LZD2 (the main agent, docs only) is 18 notes; cut in three
  (LZD2a, LZD2b, LZD2c). LZD2a done: W3k has lines 42 to 45, for
  the dot by itself, from LZP1, LZP2a, LZP2b and LZP2c (the
  disc's shape, rim, size and red; typing, in front or behind,
  taskbar and Alt-Tab; the screen's top-left corner and a click
  at the tip; a second screen and a scaled display). Each was
  held against the code first. One note left out with its reason
  (it goes into LZD2b's line).
- The furniture's plan is cut as the laser dot's was: FU0, a
  reading-only report by `logic`, then FU-plan (the main agent).
  FU0 done: the agent `logic` was started in this chat (once, in
  the foreground, so nothing ran after the turn) and its report
  is written down in the checklist's round 67 as it came: what
  there is, what is missing, 16 proposed picks, the smallest
  slice that can be seen (a bed from the menu), and items FU1 to
  FU15 and FUP1 to FUP10 in four phases. It changed no file.
- No code changed. 1746 passed.
- Seen on the way and listed, not changed: the words of
  `pointer()` and `pointer_x()` in `deskcat/windows/window.py`
  are behind the code (LZPw).
- Docs: the checklist (W3k and round 67), the walkthrough's
  section 88.
- Nothing is committed (the last commit is 9899f70). Changed
  since then: the three docs and `run_cat.command` (its "can be
  run" mark only). No new file, no scratch file.
- Next, not started: FU-plan (the main agent; no FU item goes
  out before it); ready now are LZPw for `platform` (words) and
  LZAt for `logic` (a test that the pounce's legs are closed);
  then LZD2b, LZD2c, LZD3.

## 2026-12-01: round 68 (FU-plan, LZPw)

- Asked by the owner: "lodge furniture's plan pics with LZPW for
  platform" (dictated; read as the furniture plan's picks, by
  the main agent, and LZPw to `platform`). `logic` got nothing
  in this round.
- FU-plan (the main agent, docs only): the 16 picks of FU0 were
  held against the code and decided. 13 taken as proposed; two
  changed (4: `State.furniture` is a dict, empty by default, not
  None; 14: one window for each piece in the table, so one for
  the bed); one put off (16: the post's seconds and the box's
  weight, until they are reached). The phases stand as reported:
  A a bed that is seen, B it stays, C drag, D the cat sleeps in
  it; then the post and the box. Items are written to be done
  cold right before each goes out. All of it is in the
  checklist's round 68.
- LZPw (`platform`, words only): the agent `platform` was
  started in this chat (once, in the foreground). One sentence
  of `pointer_x()`'s docstring in `deskcat/windows/window.py`
  now says that the app hands it to the loop. The words of
  `pointer()` were true and stay; round 67's note that called
  them stale was wrong, and the item says so. Checked: the diff
  is that sentence alone; the file's code has the checksum taken
  before (a7f320d90a73b3d1).
- No code changed. 1746 passed.
- Docs: the checklist (round 68), the walkthrough's section 89.
- Nothing is committed (the last commit is 9899f70). Changed
  since then: the three docs, `run_cat.command` (its "can be
  run" mark only), `deskcat/windows/window.py` (words). No new
  file, no scratch file.
- Next, not started: FU1 (the bed drawn) for `logic`, FUP1 (the
  piece's window, made hidden) for `platform`, both to be cut or
  sized as they go out; then FU2, LZAt; LZD2b, LZD2c and LZD3
  for the main agent.

## 2026-12-01: round 69 (FU1a, FUP1)

- Asked by the owner: "FU1 for Logic and FUP1 for Platform". One
  item each, side by side (no file shared). FU1 was cut first
  (FU1a the palette and the bed drawn, FU1b the table); FUP1
  went out whole.
- Decided before they went out, and written above the items: a
  sleeping cat fills columns 1 to 28 and rows 18 to 31 of the
  grid, so a bed on the same grid, behind the cat's window,
  shows only above the cat and at the two ends; the bed is as
  wide as the grid with a back rim above row 18. The bed is its
  own mirror. No furniture colour is one of the cat's or the
  see-through one. A piece's window is as large as the cat's
  and holds a label.
- FU1a (`logic`): `FURNITURE` (four solid colours under capital
  letters: a blue-grey bed) and `BED` (rows 12 to 31) in
  `deskcat/sprites.py`; 8 new test functions in
  `tests/test_sprites.py`. No existing test moved.
- FUP1 (`platform`): new `deskcat/windows/piece.py`,
  `PieceWindow(root)`, made hidden, on top, see-through, 64 by
  64, with a label; new `tests/test_windows_piece.py` with 11
  test functions. No existing file changed.
- Checked by the main agent: both diffs read; the agents'
  breaks (17 and 27) reported test by test; one break of its own
  in each file, seen to fail and put back. 1770 passed (1746
  before: 11 and 13 new cases).
- Docs: the checklist (round 69), the walkthrough's file map and
  section 90.
- Nothing is committed (the last commit is 9899f70). Changed
  since then: the three docs, `run_cat.command` (its "can be
  run" mark only), `deskcat/windows/window.py` (words),
  `deskcat/sprites.py`, `tests/test_sprites.py`; new:
  `deskcat/windows/piece.py`, `tests/test_windows_piece.py`. No
  scratch file.
- Next, not sent: FU1b (the table `PIECES`) for `logic`, FUP2
  (the piece's picture) for `platform`.

## 2026-12-01: round 70 (FU1b)

- Asked by the owner: "FU1B pieces table for logic and just do
  one, this one". One agent only in this round: `logic`;
  `platform` got nothing.
- Decided before it went out: the table holds the grid alone,
  `PIECES = {"bed": BED}`; every piece is drawn in `FURNITURE`,
  so a piece's picture is `to_rgba(PIECES[name], FURNITURE)`.
- FU1b (`logic`): the table stands right after `BED` in
  `deskcat/sprites.py`; three new test functions in
  `tests/test_sprites.py`, one of them over every piece in the
  table, so a later piece is held without a new test. No
  existing test moved. FU1 is whole.
- Checked by the main agent: the lines read; the agent's ten
  breaks reported; one break of its own, seen to fail and put
  back. 1773 passed (1770 before).
- Docs: the checklist (round 70), the walkthrough's file map and
  section 91.
- Nothing is committed (the last commit is 9899f70). Changed
  since then: the three docs, `run_cat.command` (its "can be
  run" mark only), `deskcat/windows/window.py` (words),
  `deskcat/sprites.py`, `tests/test_sprites.py`; new:
  `deskcat/windows/piece.py`, `tests/test_windows_piece.py`. No
  scratch file.
- Next, not sent: FUP2 (the piece's picture) for `platform`, FU2
  (a piece in the logic; to be cut) for `logic`.

## 2026-12-01: round 71 (FU2a)

- Asked by the owner: "a few two-pieces in the logic for Logic 1
  and ... just do one agent again" (dictated; read as FU2 for
  `logic`, one agent only). `platform` got nothing.
- FU2 was cut in three first: FU2a a piece made put away that
  can be placed (sent), FU2b `put_away()`, FU2c a name that is
  no piece is refused.
- Decided before it went out: `Piece(name, x_range)`, the range
  being `(left, right)` as `World.x_range` gives it, since a
  piece stands on the ground only; a piece that is put away has
  no place (`x` is None); a place outside the range is the
  nearest edge; one that is no finite number is refused.
- FU2a (`logic`): new `deskcat/furniture.py` with `Piece`
  (`name`, `standing`, `x`, `place(x)`); new
  `tests/test_furniture.py` with 8 test functions (48 cases).
  No existing file changed. The agent's own picks, taken:
  `standing` is worked out from `x`; the range is kept as
  floats.
- Checked by the main agent: the file read; the agent's 18
  breaks reported; one break of its own, seen to fail and put
  back. 1821 passed (1773 before).
- Docs: the checklist (round 71), the walkthrough's file map and
  section 92.
- Nothing is committed (the last commit is 9899f70). Changed
  since then: the three docs, `run_cat.command` (its "can be
  run" mark only), `deskcat/windows/window.py` (words),
  `deskcat/sprites.py`, `tests/test_sprites.py`; new:
  `deskcat/furniture.py`, `deskcat/windows/piece.py`,
  `tests/test_furniture.py`, `tests/test_windows_piece.py`. No
  scratch file.
- Next, not sent: FU2b (`put_away()`) for `logic`, FUP2 (the
  piece's picture) for `platform`.

## 2026-12-01: round 72 (FU2b)

- Asked by the owner: "FU 2B for logic 1 and you can just do it
  yourself. Again just one agent" (dictated; read as FU2b for
  `logic`, one agent only, the brief and the checks left to the
  main agent; the reading was said to the owner before the item
  went out). `platform` got nothing.
- Decided before it went out: putting away takes the place with
  it; a piece put away already is left as it is, with no error;
  nothing is remembered.
- FU2b (`logic`): `Piece.put_away()` in `deskcat/furniture.py`;
  5 new test functions (8 cases) in `tests/test_furniture.py`.
  No existing test moved. One of the agent's breaks got through
  at first and the test was made to look after each call.
- Checked by the main agent: the method read; the agent's 8
  breaks reported; one break of its own, seen to fail and put
  back. 1829 passed (1821 before).
- Docs: the checklist (round 72), the walkthrough's file map and
  section 93.
- Nothing is committed (the last commit is 9899f70). Changed
  since then: the three docs, `run_cat.command` (its "can be
  run" mark only), `deskcat/windows/window.py` (words),
  `deskcat/sprites.py`, `tests/test_sprites.py`; new:
  `deskcat/furniture.py`, `deskcat/windows/piece.py`,
  `tests/test_furniture.py`, `tests/test_windows_piece.py`. No
  scratch file.
- Next, not sent: FU2c (a name that is no piece is refused) for
  `logic`, FUP2 (the piece's picture) for `platform`.

## 2026-12-01: chat `fun-shi-v2-lab` wrapped up

- Asked by the owner: to wrap up, and to fulfil any promise left
  open. None is open: every reply named what is next, as
  information, and nothing of it was promised or begun. Nothing
  runs in the background: no routine was made in this chat, both
  agents have finished, no command is left running.
- The suite once more: 1829 passed.
- The docs against the code: the walkthrough's file map names
  the two new source files (`deskcat/furniture.py`,
  `deskcat/windows/piece.py`) and says of `sprites.py` what it
  holds now; the spec's lines on furniture still say what is
  wanted and claim nothing built, which is so. Nothing was
  behind.
- What this chat did, rounds 67 to 72, on top of commit 9899f70:
  the owner's list W3k has lines 42 to 45 for the laser dot by
  itself (LZD2a); the furniture's facts were reported by `logic`
  (FU0) and its plan decided (FU-plan: the bed first, 15 picks
  made, one put off, four phases); one sentence of
  `pointer_x()`'s words made true (LZPw); the furniture's
  palette and the bed are drawn and the bed stands in the table
  `PIECES` (FU1a, FU1b); a piece's window can be made on Windows
  (FUP1); the logic has a piece that can be placed and put away
  (FU2a, FU2b). Nothing of the furniture is joined yet: no menu
  entry, the loop knows no piece, the app makes no window for
  one. 164 boxes ticked, 8 open (all eight wait for the owner's
  look: W3, W3i, W3j, W3k on a PC; 11, 11d, 14, 14d parked for
  macOS).
- Nothing is committed. Git shows 7 files changed and 4 new: the
  three docs; `run_cat.command` (its "can be run" mark only,
  from the setup); `deskcat/sprites.py`,
  `deskcat/windows/window.py` (words), `tests/test_sprites.py`;
  new: `deskcat/furniture.py`, `deskcat/windows/piece.py`,
  `tests/test_furniture.py`, `tests/test_windows_piece.py`.
  `../PREFERENCES.md` was not changed. No scratch files, no
  `data/` folder.
- For whoever goes on, in the checklist's order (round 72's
  list): FU2c for `logic` (a name that is no piece in `PIECES`
  is refused; a try first, since the tests of FU2a and FU2b make
  pieces by name). FUP2 for `platform` (`PieceWindow.show_frame`,
  to be looked at for its size first). Then FU3 (the loop takes
  pieces), FUP3, FUP4 and the rest of phase A, each written to
  be done cold right before it goes out, by the plan in round
  68. The main agent's own, docs only: LZD2b, LZD2c, LZD3.
  Small and ready: LZAt (a test that the pounce's legs are
  closed). Known and not items yet: an error in a later step of
  the dot's timer goes into Tk; a moved cat shows a tick for the
  old place (W3k line 41). For the owner's look once a bed can
  be seen: whether it reads as a bed, and whether an empty
  key-colour label is seen through.
- The two agents live only in this chat; another chat starts its
  own two once. `../PREFERENCES.md` says two items for each agent
  in a round; in every round of this chat the owner named one
  each, and in the last three one agent only (`logic`), so
  `platform` has had nothing since FUP1; that rule was not
  changed. A fresh checkout needs its `.venv` made and `chmod +x
  run_cat.command` before the suite is green.

## 2026-12-01: chat `fun-shi-v2-base` set up

- A new checkout at commit 3cc2b69, which holds rounds 67 to 72
  (committed by the owner's sync). The owner asked for
  `../PREFERENCES.md` to be read and followed in this chat, the
  whole environment set up from it, and how much of the project
  is left. All 11 sections (134 lines) were read and are
  followed from this turn. The file was not changed: no rule is
  new.
- Made, inside `cat_companion/` only: `.venv` (Python 3.15.2,
  pytest 9.2.0 from `requirements-dev.txt`, pip with
  `--no-cache-dir` and `PIP_CONFIG_FILE=/dev/null`), and
  `.venv/tmp` as `TMPDIR`. Both are ignored by Git.
- `chmod +x run_cat.command` was done before the first run (the
  checkout brings it without its "can be run" mark, and
  `test_launcher_can_be_double_clicked` fails without it). Git
  shows that file as changed, the mark only; no line of it or of
  any source file was edited. The suite: 1829 passed.
- How much is left, as told to the owner. v1: 8 of 96 boxes
  open, 8%, and all eight wait for the owner's look (W3, W3i,
  W3j, W3k on a Windows PC; 11, 11d, 14, 14d parked for macOS).
  Phase 2: of the 41 features in its list, 4 are whole in code
  (personality, hiding on full screen and lock, start at login,
  the laser dot, whose docs LZD2b, LZD2c and LZD3 are open) and
  the furniture is begun and not joined (FU1a, FU1b, FU2a, FU2b
  and FUP1 of about 25 items for the bed alone), so about 10%
  done and about 90% left. All boxes together: 164 ticked, 8
  open, which says too much, since most of phase 2 is not cut
  into boxes yet.
- Nothing runs in the background; no routine was made; the two
  agents (`logic`, `platform`) are not started in this chat yet.
  Next, not started: FU2c for `logic` (a name that is no piece
  in `PIECES` is refused; a try first), FUP2 for `platform`
  (`PieceWindow.show_frame`, to be looked at for its size
  first); the main agent's own, docs only: LZD2b.

## 2026-12-01: round 73 (FU2c, FUP2a)

- Asked by the owner: "FU 2C for logic and FUP 2 for platform.
  Also set up a scheduled automation for 1 hour from now to run
  the tests". The two agents were started in this chat (once,
  to be used again): `logic`, `platform`.
- FU2c went out whole (a try on a copy first: one test moved).
  FUP2 was cut in three (FUP2a the picture into the label, FUP2b
  a wrong length refused, FUP2c the same frame again); only
  FUP2a went out.
- FU2c done (`logic`): `Piece` refuses a name that is no text or
  no key of `PIECES`, before the range. FUP2a done (`platform`):
  `PieceWindow.show_frame(rgba)`. No file was shared. Each was
  read and broken once by the main agent. The suite: 1868
  passed. 166 boxes ticked, 8 open.
- The test run in an hour: read as one run, not one every hour.
  Routine `da67f8ccb971fdff9199ac175cc05ab7`, once at 08:57,
  gone after it; it changes no file and reports in one line.
- Nothing is committed. Nothing else runs in the background.
  Next, not started: FU3 for `logic` (size first), FUP2b for
  `platform`.

## 2026-12-01: round 74 (FU3a, FUP2b)

- Asked by the owner: "FU3 for logic and FUP2B for platform".
  FU3 was cut in two (FU3a the loop takes pieces and says so,
  FU3b `standing(name)`); only FU3a went out. FUP2b went out
  whole; the bad colour was cut off it as FUP2d (a test only).
- FU3a done (`logic`): `Loop(..., pointer=None, pieces=None)`,
  bad pieces refused, `can_furnish`. FUP2b done (`platform`):
  `show_frame` refuses a frame that is not `SIZE * SIZE * 4`
  bytes. The same two agents, by message; no file was shared.
  Each was read and broken once by the main agent. The suite:
  1897 passed. 168 boxes ticked, 8 open.
- Nothing is committed. The one test run of 08:57 is still to
  come (routine `da67f8ccb971fdff9199ac175cc05ab7`). Next, not
  started: FU3b for `logic`, FUP2c for `platform`.

## 2026-12-01: round 75 (FU3b, FUP2c)

- Asked by the owner: "FU3B for logic and FU P2C for platform".
  Both went out whole. FU3b brought what its answer is read
  from (the loop's pieces, made at the start), since an answer
  that is always False could not be tested.
- FU3b done (`logic`): `Loop.standing(name)`, `_furniture`.
  FUP2c done (`platform`): `show_frame` skips the frame it
  shows already (`_rgba`). The same two agents, by message; no
  file was shared. Each was read and broken once by the main
  agent. The suite: 1923 passed. 170 boxes ticked, 8 open.
- Nothing is committed. The one test run of 08:57 is still to
  come. Next, not started: FU4 for `logic` (to be cut first),
  FUP2d for `platform`.

## 2026-12-01: round 76 (FU4a, FUP2d)

- Asked by the owner: "FU4 for logic and FUP2D for platform".
  FU4 was cut in four (FU4a where a new piece stands, FU4b the
  loop places it, FU4c the loop puts it away, FU4d the screen's
  pieces are told); only FU4a went out. Decided for it: "one
  cat's width" is `furniture.BESIDE = 64.0`, a distance of the
  logic, so the logic need not know the window's scale.
- FU4a done (`logic`): `Piece.place_beside(x)`. FUP2d done
  (`platform`): tests only, no fault found, `piece.py`
  untouched. The same two agents, by message; no file was
  shared. Each was broken once by the main agent. The suite:
  1977 passed. 172 boxes ticked, 8 open.
- Nothing is committed. The one test run of 08:57 is still to
  come. Next, not started: FU4b for `logic`, FUP3 for `platform`
  (size first).

## 2026-12-01: round 77 (FU4b, FUP3)

- Asked by the owner: "FU4B for logic and FUP3 for platform".
  Both went out whole.
- FU4b done (`logic`): `Loop.furnish(name, on)` stands a piece
  beside the cat when `on` is true; `on` false does nothing yet
  (FU4c). FUP3 done (`platform`): `PieceWindow.move_to(x)`, on
  the bottom of the work area. The same two agents, by message;
  no file was shared. Each was read and broken once by the main
  agent. The suite: 2008 passed. 174 boxes ticked, 8 open.
- Nothing is committed. The one test run of 08:57 is still to
  come. Next, not started: FU4c for `logic`, FUP4 for `platform`
  (size first).

## 2026-12-01: round 78 (FU4c, FUP4a)

- Asked by the owner: "FU4C for logic and FUP4 for platform".
  FU4c went out whole. FUP4 was cut in two (FUP4a `show`, FUP4b
  `hide`); only FUP4a went out. Before the round the owner asked
  for one run of the suite: 2008 passed.
- FU4c done (`logic`): `Loop.furnish(name, False)` puts a
  standing piece away. FUP4a done (`platform`):
  `PieceWindow.show()`. The same two agents, by message; no file
  was shared. Each was read and broken once by the main agent.
  The suite: 2038 passed. 176 boxes ticked, 8 open.
- Nothing is committed. The one test run of 08:57 is still to
  come. Next, not started: FU4d for `logic` (size first), FUP4b
  for `platform`.

## 2026-12-01: chat `fun-shi-v2-base` wrapped up

- Asked by the owner: to wrap up, to do any promise still open,
  to delete the automation, and to add to `../PREFERENCES.md`
  that, no matter what happens, the project folder is never
  left.
- Promises: none was open. The "next" lists are information and
  nothing of them was started.
- The automation: the one test run set for 08:57 (routine
  `da67f8ccb971fdff9199ac175cc05ab7`) was deleted before it
  ran; this chat has no routine left, no background task and no
  agent at work. The suite was run here instead: 2038 passed.
- `../PREFERENCES.md`, section 4: the new line (never out of the
  project folder, no exception; what cannot be done inside is
  not done and the owner is told), and the date at the top.
- Docs held against the code: one sentence was behind,
  `furniture.py`'s "Nothing uses it yet" (the loop uses it since
  FU3b); it now says what the loop does. Words only; the suite
  again: 2038 passed.
- What this chat did (rounds 73 to 78, on commit 3cc2b69): FU2c,
  FU3a, FU3b, FU4a, FU4b, FU4c (`logic`); FUP2a to FUP2d, FUP3,
  FUP4a (`platform`). A piece has a name the table knows; the
  loop can be handed pieces, makes its furniture at the start,
  says whether a piece stands, stands one beside the cat and
  takes it away. A piece's window takes a picture, is put at its
  place and is shown. Not joined yet: the loop tells no screen,
  no menu entry, the app makes no piece window. 176 boxes
  ticked, 8 open (all eight wait for the owner's look: W3, W3i,
  W3j, W3k on a PC; 11, 11d, 14, 14d parked for macOS).
- Nothing is committed. Git shows 11 files changed and none
  new: `../PREFERENCES.md`; the three docs; `run_cat.command`
  (its "can be run" mark only); `deskcat/furniture.py`,
  `deskcat/loop.py`, `deskcat/windows/piece.py`;
  `tests/test_furniture.py`, `tests/test_loop.py`,
  `tests/test_windows_piece.py`. No scratch files.
- For whoever goes on, in the checklist's order (round 78's
  list): FU4d for `logic` (the screen's pieces are told; size
  first), then FU5 (the menu's entry; `FakeLoop` and `NoLoop`
  need `can_furnish` as a plain False then). FUP4b for
  `platform` (`PieceWindow.hide()`), then FUP5, FUP6. The main
  agent's own, docs only: LZD2b, LZD2c, LZD3. Small and ready:
  LZAt. Not an item yet: a test on the Windows side that holds
  `BESIDE` to `SIZE * SCALE`.
- The two agents live only in this chat; another chat starts its
  own two once. A fresh checkout needs its `.venv` made and
  `chmod +x run_cat.command` before the suite is green.
