"""The laser dot on Windows: a small borderless window of its own that stays
on top, with one red disc in it. Around the disc is the key colour, which
Windows shows as see-through, so only the disc is seen.

The dot is what the cat runs after. It is a window and not the system's
pointer made red: a pointer that was changed would stay changed after a
crash, and a window goes with the cat.

Here the window is made, with nothing on screen, and can be shown, hidden,
put at a place and sent once to where the pointer is, and a timer of its own
that keeps it at the pointer can be started and stopped. Showing and
following are two things here, and neither does the other: a dot that is
shown does not follow, and one that follows is not shown by it.

The app, app.py, makes the one dot there is and does the two together: it
starts the dot and then shows it while the cat chases, and hides it and then
stops it when the chase is over or the cat is sent away. None of this has run
on a Windows PC yet.
"""

import tkinter

# The cat's own see-through colour: one key colour for the whole cat.
from deskcat.windows.window import KEY_COLOUR

# Screen pixels across the dot, and so the side of its window. A guess: not
# yet seen on a PC next to the cat and the pointer.
DOT_SIDE = 14

# The red of the disc, written the way the key colour is: lower case, six
# digits. A guess too, until it is seen on a PC.
DOT_COLOUR = "#ff1a1a"

# Milliseconds from one step of following the pointer to the next: about 30
# steps a second, so that the dot does not drag behind the hand. A whole
# number, as Tk takes no other. A guess: not yet seen on a PC.
FOLLOW_MS = 33


class Dot:
    """`root` is the cat's Tk root: the dot's window hangs on it. A second Tk
    would be a second program inside this one, so none is made."""

    def __init__(self, root):
        window = tkinter.Toplevel(root)
        window.withdraw()  # first of all: nothing is on screen
        window.overrideredirect(True)  # no border and no title bar
        window.attributes("-topmost", True)
        window.attributes("-transparentcolor", KEY_COLOUR)
        window.configure(bg=KEY_COLOUR)
        window.geometry(f"{DOT_SIDE}x{DOT_SIDE}")
        # No border and no highlight: either one is a frame round the canvas,
        # which would be seen, and would push the disc down and to the right.
        canvas = tkinter.Canvas(window, width=DOT_SIDE, height=DOT_SIDE, bg=KEY_COLOUR, bd=0, highlightthickness=0)
        canvas.pack(fill="both", expand=True)
        # The pixels of the canvas are numbered 0 to DOT_SIDE - 1, and the
        # outline, one pixel wide, is drawn on the pixels of the two corners
        # themselves: from the first pixel to the last the circle is DOT_SIDE
        # across and fills the square. With DOT_SIDE as the far corner its
        # right and lower edge would be one pixel outside and cut off. The
        # outline is in the disc's colour, so it is part of the disc. All of
        # this is from memory: whether the circle is whole and round at this
        # size, only a PC can show.
        last = DOT_SIDE - 1
        canvas.create_oval(0, 0, last, last, fill=DOT_COLOUR, outline=DOT_COLOUR)
        self._window = window
        self._canvas = canvas
        # Tk's name for the `after` that brings the next step of following;
        # None while no step is waiting.
        self._waiting = None

    def show(self):
        """Put the dot on screen, as it was made or last seen: the size, the
        place and the disc are kept.

        Only the dot's own window is asked, never the root: the root is the
        cat's window, which may be away behind a full-screen app at this very
        moment and is to stay away. Nothing is remembered, so a dot that is
        shown already is asked of Tk again, which changes nothing."""
        self._window.deiconify()

    def hide(self):
        """Take the dot off the screen. show() brings it back as it was. Only
        the dot's own window is asked, as in show(). Hiding one that is
        hidden already, or was never shown, changes nothing."""
        self._window.withdraw()

    def move_to(self, x, y):
        """Put the dot at a place on the screen, counted as Tk counts: screen
        pixels from the top-left corner of the screen, y downward, which is
        how Tk says where the pointer is. Not the logic's coordinates: the
        dot has nothing to do with the ground, so no work area is asked and
        none can be missing.

        The window's lower right corner comes to the place, so the disc
        stands up-left of it. The window's last pixel is the one up-left of
        the place's own, and the place's own pixel, where the tip of the
        pointer is, is outside the window: a click there goes to what the
        user aims at and not to the dot.

        Only the place is set. The dot is not shown by it, and the root is
        never asked."""
        # Rounded first, as the cat's place is, and then the side taken off:
        # Tk takes whole pixels.
        left, top = round(x) - DOT_SIDE, round(y) - DOT_SIDE
        # The place only, with no size in it. One left of or above the screen
        # is written with its minus after the plus, "+-14+-14" for the
        # screen's own corner, which is believed to be how Tk takes a place
        # below zero: from memory. A place set while the dot is hidden is
        # believed to be kept until it is shown, as the cat's is: not seen on
        # a PC.
        self._window.geometry(f"+{left}+{top}")

    def follow(self):
        """Put the dot where the mouse pointer is now, once: one step of
        following. Nothing here does it again; a timer is to call this.

        The dot's own window is asked, once, for both numbers of one moment,
        and they go to move_to() as they are: Tk's counting on both sides.
        Not pointer() of the cat's window, which answers in the logic's
        counting and needs the work area and the cat's window; the dot needs
        neither. The root is never asked.

        The dot stays where it was when the pointer is not on this screen and
        when Tk cannot say (a window that is gone). Never raises for those:
        this is to run inside a timer. Any other error is let through.

        Gives nothing back, and the dot is not shown by it."""
        try:
            x, y = self._window.winfo_pointerxy()
        except tkinter.TclError:
            return
        # Tk's answer for a pointer that is not on this screen is -1 for both:
        # from memory, not seen on a PC. Only one of them at -1 is a real
        # place, one pixel left of the screen or above it, and the dot goes
        # there.
        if (x, y) == (-1, -1):
            return
        self.move_to(x, y)

    def start(self):
        """The dot follows the pointer from now on: one step at once, and each
        step sets the next, FOLLOW_MS later, on the dot's own window and
        never on the root.

        One timer only: while a step is waiting nothing is asked of Tk. After
        a timer that ended by itself (see _step) this begins anew.

        The dot is not shown by it. stop() ends the timer."""
        if self._waiting is None:
            self._step()

    def _step(self):
        """One step of following, and the next one set. What the timer calls.

        The dot is moved first and the next step is set after it. The cat's
        own tick sets its next one first; here a fault in the moving would
        then be told 30 times a second. This way it is told once and the dot
        stands still. After a step that the timer brought the cat lives on.
        The first step is another thing: start() calls it, so its error goes
        to whoever called start(). That is the app, inside the cat's own
        tick, which shows it and ends the cat.

        When Tk cannot do it (a window that is gone), in the placing or in
        the setting of the next step, no next step is set and nothing is
        raised: the timer has ended. A pointer that Tk cannot say is
        follow()'s to bear and ends nothing. Any other error is let through,
        and no next step is set then either."""
        # The step that was waiting is this one, and an `after` fires once:
        # nothing waits now, whatever comes of this step.
        self._waiting = None
        try:
            self.follow()
            self._waiting = self._window.after(FOLLOW_MS, self._step)
        except tkinter.TclError:
            pass

    def stop(self):
        """The dot follows the pointer no longer: the step that waits is taken
        back, on the dot's own window and never on the root. With no step
        waiting (never started, stopped already, a timer that ended by
        itself) nothing is asked of Tk.

        The dot is not hidden and not moved by it: it stays where its last
        step put it. start() after it begins anew, with one step at once.

        When Tk cannot do it (a window that is gone) nothing is raised. Any
        other error is let through. Either way nothing waits afterwards.

        A stop() from inside a step is not handled: nothing in a step calls
        out of the dot, so it cannot happen."""
        # Put down first and Tk asked after it: whatever comes of the asking,
        # nothing waits and start() begins anew.
        waiting, self._waiting = self._waiting, None
        if waiting is None:
            return
        try:
            self._window.after_cancel(waiting)
        except tkinter.TclError:
            pass
