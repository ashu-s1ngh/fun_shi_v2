# Preferences and rules

Every rule and preference the owner has given for this work, in one place.
Anyone (person or agent) working in this repo follows them, in every project
folder. When the owner
gives a new one or changes one, this file is updated in the same turn.
Last updated: 2026-12-01.

## 1. Replies

- One line only (set 2026-11-29: "keep your responses to only
  one-liners"; it was "under 5 bullets" before). The result first, then
  what is next, in the same line. No bullets, cards or sections; the
  detail goes into the docs.
- No offers of future work ("want me to...?"). Say what was done.
- What is next (the next checklist item or step) is named in that same
  line, so the owner does not have to ask. It is information only: not a
  promise and not an offer, and nothing in it is started until the owner
  says so.
- A promise (something to be done later) is still set apart: named as a
  promise at the very end of the line, never mixed into the rest.

## 2. Size of a turn

- A round is two checklist items for each agent (set 2026-11-29, to speed
  things up; it was one before), and only when the owner says to continue.
  Each agent does its two one after the other: the first is finished, with
  the tests passing, before the second is begun. Each item is still a small
  one. The number per round is the owner's to set.
- Whenever a task gets even a little too big, split it into several
  small items in `TODO_CHECKLIST.md` and do only one at a time. Never try
  to do everything in one run. (Said again and made stricter on
  2026-11-29: "a little too big" is already enough to split.)
- For creative or many-phase work: a full written plan first (every phase,
  in a Markdown file) and a maintained todo list, before building.
- On a setup turn: edit no source code, and end the reply with a 3-bullet
  next-steps list only.

## 3. Tests

- Short, offline, automated tests written with pytest.
- Anything outside the code is faked: network services, audio, the screen,
  the mouse, system calls. No real keys, logins, microphones or windows.
- Run the full pytest suite after every code change.

## 4. Where things live

- One folder per project at the top of the repo (the cat is in
  `cat_companion/`). A new companion or small project gets its own folder
  next to it, holding everything that project needs: code, tests, its own
  `.venv`, launchers and its own three living docs. This file stays at the
  top because it holds for all of them.
- Work strictly inside the repo root: read and create nothing outside it.
  Temp files included (`TMPDIR` points into the project's own `.venv/tmp`).
- Never, ever look into other directories (set 2026-11-30: "never, never
  ever try to look up other directories, other project ones, or other chat
  ones"). That means no other project's folder, no other checkout of this
  project and no other chat's folder or history: not to read, not to list,
  not to search. Only this repo's own folder is used. Agents are told the
  same.
- No matter what happens, never go out of the project folder (set
  2026-12-01, said again: "no matter what happens, never to go out of the
  project folder"). There is no exception: not for a failing command, a
  missing file, a setup step, a clean-up or a check. What cannot be done
  inside this folder is not done, and the owner is told. Agents are told
  the same.
- Commands for a project are run from inside its folder.
- No scratch files, stray changes or unrelated edits left behind.

## 5. Living docs

- Kept current in each project's folder and updated with every item:
  `TODO_CHECKLIST.md` (what to build, what is done), `PROJECT_JOURNAL.md`
  (dated log), `PROJECT_WALKTHROUGH_AND_LESSONS.md` (how it works, why,
  what was learned). The cat's spec is `cat_companion/CAT_COMPANION.md`.

## 6. History

- Never change history or contaminate it.
- Git: no amend, rebase, reset, force-push or squash of existing commits.
  No commits, stashes or branch changes unless the owner asks. Commits are
  the owner's call.
- Journals and logs are append only: add entries, never rewrite or delete
  old ones.

## 7. Decisions

- Design is delegated: do not ask design questions. Decide, write the
  reason down, get an independent review where it helps, add tests.
- Rights, publishing, commits and scope stay with the owner.
- Open decisions are shown all at once in one table: what each means in
  plain words, the options, and the recommended pick. Not one at a time.
- Anything that needs the owner's credentials, real hardware or personal
  details is parked, without asking again, until the owner brings it up.

## 8. Agents

- Never more than two agents, ever. That is a cap on how many exist, not
  on how many run at once.
- Start the two once and reuse the same two for all later work; never
  start a fresh pair.
- Each has its own role and gets two tasks per round (set 2026-11-29; one
  before), done one after the other and never both at once. A task that is
  even a little too big is split into todo items before it goes out.
- When one agent has nothing left of its own, it gets another job: the
  open work is spread over both agents, across the roles if need be (set
  2026-11-29: "if nothing is left for platform, then assign it another
  job and spread the work between those two subagents").
- Agents follow every rule in this file.
- Before each round, say in plain words which task goes to which agent,
  and name each agent's next task at the end of the round's report. That
  list is information, not a promise.
- In `cat_companion/` the two are `logic` (the plain-Python cat logic) and
  `platform` (the launchers and the macOS and Windows window layers).

## 9. Background work

- Nothing is left running after a turn: no background commands, monitors,
  routines or agents.
- A routine, if asked for, is kept easy to remove.
- The two agents get no new work until the owner says to continue.

## 10. Online lookups

- Never look up benchmarks or AI model details online, in any form (web
  search, web pages, docs sites, lookup tools). Agents are told the same.
- Model choices are the owner's.

## 11. The cat companion (`cat_companion/`)

- Windows only (set 2026-11-30: "we are not going to do anything for Mac.
  Let's just work for the Windows one"). No work is done for macOS: no new
  code, tests, fixes or checks by hand for it. All work goes to the logic
  and the Windows layer (`deskcat/windows/`, `run_cat.bat`).
- The macOS code that exists (`deskcat/macos/`, `run_cat.command`) and its
  tests stay as they are, untouched: nothing is deleted unless the owner
  says so. (Before 2026-11-30 the rule was: macOS and Windows, one logic,
  two thin window layers.)
- Later-phase features the owner asked for are in the spec and in the
  checklist's phase 2 list.
