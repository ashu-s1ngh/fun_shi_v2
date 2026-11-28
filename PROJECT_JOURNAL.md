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
