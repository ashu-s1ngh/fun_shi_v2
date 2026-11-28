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
