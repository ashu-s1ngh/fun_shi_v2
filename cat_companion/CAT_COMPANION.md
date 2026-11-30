# Desktop Cat Companion: Spec

A small cat that lives on the desktop, wanders around, reacts to the user and
stays out of the way. This file lists everything it should have. Items marked
**[v1]** are the first working version; the rest come later.

## 1. Character

- One cat, about 64x64 px on screen (pixel art drawn at 32x32, scaled 2x).
- Pixel art style: few frames per animation, cheap to draw, scales cleanly.
- Default coat: orange tabby. The coat can be swapped (see Customisation).
- Has a name the user can set. Default: "Mochi".
- Personality: curious, lazy, a little needy. It never talks in sentences; it
  communicates with poses, sounds and small emote bubbles (heart, "?", "zzz", "!").

## 2. Window behaviour

- **[v1]** Transparent, borderless, always-on-top window the size of the sprite.
- **[v1]** Clicks on transparent pixels pass through to whatever is underneath.
- **[v1]** Stays inside the screen bounds and stands on the bottom edge (above the Dock or the taskbar).
- Works across multiple monitors and can walk from one to another.
- Can stand and sit on top of other windows' title bars, and falls if that
  window moves or closes.
- Hides automatically when an app is full screen (video, games, presentations).
  Built for Windows on 2026-11-30 (checklist items F1, F2a, F2b); never run on a PC.
- **[v1]** Does not appear in the Dock or the app switcher; lives in the menu bar
  instead. On Windows: no taskbar button; the right-click menu is the way in,
  and a tray icon comes later.

## 3. Animations

Each is a looping or one-shot set of frames, with left and right
versions made by mirroring.

| Animation | Frames | Version |
|---|---|---|
| Idle (blink, tail flick) | 4 | v1 |
| Walk | 6 | v1 |
| Sit | 2 | v1 |
| Sleep (breathing, "zzz") | 4 | v1 |
| Dragged (dangling by the scruff) | 2 | v1 |
| Fall (2, loops while in the air) and land (2, plays once) | 4 | v1 |
| Run | 6 | later; drawn on 2026-11-30 and shown by the cat that chases the laser dot (checklist items LZA1a, LZA1b, LZA2) |
| Jump | 5 | later |
| Groom (lick paw) | 6 | later |
| Stretch and yawn | 5 | later |
| Pounce | 5 | later; drawn on 2026-11-30, plays once, shown by the cat that has won the laser dot (checklist items LZA3a, LZA3b, LZA4b) |
| Purr / being petted | 4 | later |
| Eat | 6 | later |
| Loaf | 2 | later |
| Startled (puffed up) | 3 | later |
| Climb screen edge | 6 | later |
| Peek (half hidden behind an edge) | 3 | later |
| Stalk (low crouch, wiggle) | 4 | later |
| Scratch (on the post) | 4 | later |
| Tap paws (along with typing) | 4 | later |
| Sway (to music) | 4 | later |
| Kitten set (idle, walk, sit, sleep, dragged, fall) | 22 | later |

## 4. Behaviours

The cat is a state machine. It picks its next state at random, weighted by its
needs (section 6) and the time of day.

- **[v1]** Idle: stand or sit for a few seconds, blinking and flicking its tail.
- **[v1]** Wander: walk to a random spot along the ground.
- **[v1]** Sleep: nap for 1 to 5 minutes; more likely when energy is low or late at night.
  A worn-out cat takes one nap after another until it has the energy to get up.
- Look around: while standing or sitting, now and then turns its head to
  glance left and right. Needs frames of its own.
- Chase cursor: run after the pointer for a few seconds, then pounce on it.
- Watch cursor: head and eyes follow the pointer while sitting.
- Groom, stretch, loaf: filler behaviours between walks.
- Zoomies: rare burst of running back and forth.
- Window perch: jump onto a window title bar and sit or sleep there.
- Bring a gift: occasionally drops a toy mouse or leaf near the cursor.
- Knock things over: bats a small prop off a window edge. Props only; it never
  touches real files or windows.
- Sit on the keyboard: when the user has typed for a long stretch, it walks
  toward the active window and loafs beside it.
- Hide and peek: slips behind a screen edge or the Dock and peeks out with
  only its ears and eyes showing; comes out when the pointer gets close.
- Paw prints: leaves a short trail after zoomies or a pounce; each print fades
  within a few seconds and never blocks clicks.
- Hunt: now and then a butterfly or bug drifts across the screen; the cat
  stalks it, wiggles and pounces. It misses most of the time.
- Use furniture (section 5): sleeps in the bed, hides in the box and pops out,
  scratches the post after a nap.

## 5. Interaction

- **[v1]** Drag: pick the cat up with the mouse and drop it; it falls and lands.
- **[v1]** Click: wakes it if asleep, otherwise it sits down or stands up. An ear
  twitch and a meow come later, with their art and sound.
- **[v1]** Right click: menu with Feed, Play, Sleep, Name..., Quit. Feed and Play
  show greyed out until they exist; Name... asks for the cat's name and sets
  nothing else. It becomes Settings when there is more to set (section 9).
- Pet: hold and move the pointer over it to make it purr and raise happiness.
- Feed: drop a food bowl from the menu; the cat walks over and eats.
- Play: toss a yarn ball or wave a feather with the cursor.
- Throw: release a drag with speed and the cat flies in an arc, then lands on its feet.
- Global hotkey to hide or show the cat.
- Laser dot: switched on from the menu; the pointer becomes a red dot the cat
  chases flat out. Switches itself off after a minute so the cat can "win".
  Built for Windows on 2026-11-30 (checklist items LZ1 to LZ7b and LZP1 to
  LZP5c): "Laser dot" with a tick in the cat's right-click menu, after Sleep; a
  red dot of its own rides on the pointer, which is left as it is. The cat runs
  with the run's six frames (items LZA1a, LZA1b, LZA2). When the minute is
  over the cat pounces once where it stands, with the pounce's five frames, and
  then sits (items LZA3a, LZA3b, LZA4a, LZA4b). Never run on a PC.
- Furniture: a bed, a cardboard box and a scratching post, added from the menu
  and dragged to where they should stand. Each can be put away again.
- Photo: a menu item that saves the cat's current pose as a PNG with a clear
  background.

## 6. Needs and mood

Three values from 0 to 100 that change slowly over time. They only change what
the cat does and how it looks; the cat cannot die, get sick or run away.

| Need | Falls when | Rises when | Effect when low |
|---|---|---|---|
| Fullness | time passes | fed | sits by the bowl spot, meows now and then |
| Energy | awake and active | sleeping | sleeps more, walks slower |
| Happiness | ignored for hours | petted, played with | sulks, turns its back |

- **[v1]** Energy only, driving the sleep and wake cycle.
- "Walks slower" was built on 2026-11-30 (checklist items E1a to E1c): the
  full walk from energy 50 up, falling evenly to 0.6 of it at energy 20.
- Mood shows through pose and emote bubble, never through pop-ups.
- Time away never punishes: while the app is closed the cat counts as resting,
  so energy rises, and fullness and happiness stop falling at a mild low (30)
  instead of reaching zero.

Personality, growth and bond (all later):

- Personality: three traits rolled once at first run and saved: lazy, playful,
  shy. They shift how often behaviours are picked (a lazy cat naps more, a
  playful one chases more, a shy one hides more), so no two cats act the same.
  "Adopt a new cat" in settings starts over with a fresh roll.
  Built on 2026-11-30 (checklist items P1 to P5c): rolled at the first start,
  saved and kept; lazy and playful act on naps and walks; shy waits for hiding;
  "adopt a new cat" is not built.
- Growth: starts as a kitten and becomes an adult after four real weeks. The
  kitten is smaller, faster and clumsier. A setting can keep it a kitten or
  start it as an adult.
- Bond: a value that grows with days together, petting, feeding and play, and
  never goes down. Levels unlock behaviours: follows the pointer more, sleeps
  near the active window, brings gifts.

## 7. Awareness of the user

- Time of day: sleepier at night, zoomies in the evening, stretches in the morning.
- User idle: after a few minutes without input the cat curls up and sleeps too.
- User returns: wakes up and trots toward the cursor.
- Heavy typing: stays calm and out of the way of the active window.
- Low battery: yawns and lies down.
- Optional and off by default: break reminder (the cat paws at the screen after
  a set work time) and a simple focus timer (the cat sleeps during focus).
- Greeting: when the app starts or the screen unlocks, the cat trots in from
  a screen edge toward the pointer.
- Bedtime: after midnight it yawns, walks to its bed and looks back at you,
  at most once every half hour. No message, no sound.
- Quiet in calls: while the camera or microphone is in use it stays still and
  silent.
- Tap along: taps its paws while you type. It only needs to know that a key
  was pressed, never which one, and nothing is stored.
- Sway: sways gently while music is playing.
- The last three are off by default and need extra macOS permissions or
  system information; what exactly is checked when each is built, and anything
  that cannot be done without reading what you type or hear is dropped.

## 8. Sound

- Short sounds: meow, purr, chirp, landing thud, eating.
- Off by default, with a volume slider. Always silent when the system is muted.
  Staying silent in Do Not Disturb is wanted too, but whether macOS lets an app
  read that state is not checked yet; decide when sound is built.
- Random meows are limited to at most one every few minutes.

## 9. Customisation and settings

- Name, coat (orange tabby, black, white, calico, grey), size (1x, 2x, 3x).
- Accessories: collar, bow, hat. Seasonal ones unlock by date.
- Activity level: calm, normal, chaotic (how often it moves and chases).
- Toggles for sound, cursor chasing, window perching, reminders, start at login,
  paw prints, hunting, bedtime, quiet in calls, tap along and sway.
  "Start at login" was built for Windows on 2026-11-30 (checklist items S1a to
  S1m): an entry with a tick in the cat's right-click menu, before Quit; never
  run on a PC.
- Growth: grow normally, stay a kitten, or start as an adult.
- Adopt a new cat: starts over with a new personality (asks first).
- A coat is a colour palette, plus its own frames where the pattern differs
  (a calico is not a recoloured tabby). Extra coats load from a folder of small
  JSON files in that same form, so new skins need no code changes.

## 10. Persistence

- **[v1]** Saves name, energy, last position and the first-run date to one local
  JSON file, and restores the same cat on restart.
- Later the same file also holds the other settings and needs, the
  personality traits, the bond value and where the furniture stands. Total
  days together is worked out from the first-run date.
- Diary (later): one line per day in a local text file, written from counts
  the cat keeps ("napped 14 times, chased the pointer twice, caught 1 butterfly").
  Readable from the menu.
- Achievements (later): a short list of firsts and milestones (first pounce,
  first gift, 7 days together, grew up), shown once as an emote bubble and
  kept in the diary.
- No account, no network, no telemetry.

## 11. Performance and manners

- Under 1% CPU on average and under 100 MB of memory.
- The cat is worked out and drawn 10 times a second, and once a second while
  it sleeps. Each animation has a speed of its own, in frames a second: walk,
  fall and land 10, dragged 5, idle 2, sit and sleep 1.
- Pauses completely when hidden or when the screen is locked.
  Built for Windows on 2026-11-30 for a cat hidden by a full-screen app (checklist item F3)
  and for a locked screen or a screen saver (items F4a, F4b); never run on a PC.
- **[v1]** Never takes keyboard focus, even when clicked or dragged.
- Later: keeps clear of the text cursor and of items being dragged.
- Needs no special permissions for v1. Features that read other apps (window
  perching, keeping clear of the text cursor) may need a macOS permission such
  as Accessibility; which one is checked when each is built, and it is asked
  for only when that feature is turned on.
- The CPU and memory goals above are measured at the end of v1.

## 12. Out of scope

- Chat or AI conversation.
- Reading files, the clipboard, or screen contents.
- Online features, accounts, shops or multiplayer.
- More than one pet at a time.

## 13. Choices made and why

| Choice | Reason |
|---|---|
| Pixel art at 32x32 | Smallest amount of art that still reads clearly as a cat. |
| Needs cannot kill the cat | A companion should be pleasant to return to, not a chore. |
| Sound off by default | Unexpected noise during calls is the fastest way to get it uninstalled. |
| No speech or AI chat | Keeps it light, private and cheap to run. |
| Emote bubbles instead of notifications | Stays in character and never interrupts work. |
| macOS and Windows | Asked for both. One logic, two thin window layers, so every behaviour is written and tested once. macOS is built first because it is the machine at hand; the Windows layer can only be tried by hand on a Windows PC. |
| Windows only from 2026-11-30 | The owner's word: nothing more is done for macOS. What was built for it stays as it is, untouched; everything new is for the logic and the Windows layer. Where this file says macOS, it tells what was planned or built before that day. |
| Windows layer uses tkinter | It comes with Python on Windows, so no extra install, and it has a borderless, always-on-top window with a see-through key colour. Price: no partial transparency, so every sprite colour is fully opaque or fully clear. Unchecked until run on Windows. |
| Python with PyObjC (AppKit) | Native transparent, always-on-top, click-through windows and a menu bar item on macOS with one small dependency, and the logic stays plain Python that pytest can check without a screen. |
| Bond never goes down | Same reason as the needs: time away must not cost anything. |
| Personality rolled once and saved | Makes the cat feel like one particular cat instead of a program; a fresh roll is a deliberate "adopt" action. |
| Tap along and sway never see content | They only need "a key was pressed" and "music is playing"; if macOS cannot give that without more, the feature is dropped. |
| Bedtime and greeting use poses only | Consistent with no notifications and sound off by default. |
| Sprites stored as text grids in code | No image editor or image library needed; a coat is a different colour palette, plus its own frames where the pattern differs. |

## 14. v1 checklist

The working checklist with full steps is `TODO_CHECKLIST.md`; this is the summary.

Ticked on 2026-11-29 from the read of the code and its tests (checklist
items 14a to 14c). A tick means: built, and held by tests that stand in
for the screen. Nobody has seen the cat on a real screen yet, on a Mac
or on a PC; that look is the owner's (checklist items 11d, 14d and W3k),
and the Windows side is believed until then.

- [ ] Transparent always-on-top click-through window. Built: see-through,
  borderless and on top, and a press on a clear pixel does not touch the
  cat. Open: that such a click reaches what lies underneath can only be
  seen on a screen (11d; W3k line 1).
- [x] Sprites for idle, walk, sit, sleep, dragged, fall
- [x] State machine: idle, wander, sleep
- [x] Stays on screen, stands above the Dock or taskbar
- [x] Drag and drop with fall and landing
- [x] Click reaction and right-click menu (the menu's fourth entry is "Name...")
- [x] Energy need driving sleep
- [x] Save and restore state

Not in this summary, and open: on Windows the cat may still take the
keyboard when clicked (section 11; W3i and W3j, waiting for the PC look).
