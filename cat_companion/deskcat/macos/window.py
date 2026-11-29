"""The cat's window on macOS: a small see-through panel that floats above the
other windows and never takes the keyboard.

Nothing here starts an app or a timer, and nothing is on screen until show().
"""

import AppKit

from deskcat.sprites import SIZE

SCALE = 2  # screen points for each sprite pixel

# A panel with the non-activating style can be clicked without its app coming
# to the front, so the app the user is typing in keeps the keyboard.
_STYLE = AppKit.NSWindowStyleMaskBorderless | AppKit.NSWindowStyleMaskNonactivatingPanel

# On every Space; left where it is by Mission Control; not in the window cycle.
_BEHAVIOUR = (
    AppKit.NSWindowCollectionBehaviorCanJoinAllSpaces
    | AppKit.NSWindowCollectionBehaviorStationary
    | AppKit.NSWindowCollectionBehaviorIgnoresCycle
)


def _bitmap(rgba, size):
    """A picture that owns a copy of the bytes: rows from the top, plain alpha."""
    picture = AppKit.NSBitmapImageRep.alloc()
    picture = picture.initWithBitmapDataPlanes_pixelsWide_pixelsHigh_bitsPerSample_samplesPerPixel_hasAlpha_isPlanar_colorSpaceName_bitmapFormat_bytesPerRow_bitsPerPixel_(
        None, size, size, 8, 4, True, False,
        AppKit.NSDeviceRGBColorSpace, AppKit.NSBitmapFormatAlphaNonpremultiplied,
        size * 4, 32,
    )
    picture.bitmapData()[:] = rgba
    return picture


def _visible_frame():
    """The screen with the menu bar, without the menu bar and the Dock.

    Read on every call, so a Dock that moves or resizes is followed. Not
    mainScreen(): that is the screen the user is typing on, and the cat
    would jump from screen to screen.

    Raises OSError while no screen is attached.
    """
    screens = AppKit.NSScreen.screens()
    # Counted before the first one is taken: asking an empty list for its
    # first entry ends the whole process at once, with nothing to catch.
    if len(screens) == 0:
        raise OSError("no screen is attached, so there is nowhere to put the cat")
    return screens[0].visibleFrame()


def _pointer():
    """Where the pointer is, in the logic's coordinates: move_to backwards.

    Asked of the screen and not of the mouse event: an event counts from the
    window, and the window itself moves during a drag.

    None while no screen is attached. Never raises: this runs inside the
    mouse methods AppKit calls, where an error has nowhere to go.
    """
    try:
        ground = _visible_frame().origin.y
    except OSError:
        return None
    spot = AppKit.NSEvent.mouseLocation()
    return (spot.x, spot.y - ground)


def _is_clear(rgba, area, spot):
    """Whether the pixel of the shown frame under a spot of the view is fully
    see-through. The view counts y upward and the frame's rows run from the
    top. No frame, or a spot outside the view, counts as clear."""
    if not rgba:
        return True
    size = int((len(rgba) // 4) ** 0.5)
    column = int(spot.x * size // area.width)
    row = size - 1 - int(spot.y * size // area.height)
    if not (0 <= column < size and 0 <= row < size):
        return True
    return rgba[(row * size + column) * 4 + 3] == 0


class DeskcatView(AppKit.NSView):
    """Draws one picture over its whole area with hard pixel edges, hands the
    left mouse button to `hand` when there is one, and opens its menu at a
    right click.

    Only methods that AppKit itself calls may be defined here: PyObjC reads
    every method name as an Objective-C one.
    """

    picture = None
    rgba = None  # the bytes of that picture, to tell the cat from the clear parts
    hand = None  # anything with press, move and release; see CatWindow.set_hand

    def isOpaque(self):
        return False

    def drawRect_(self, rect):
        # Wipe first, or the clear parts would keep the frame drawn before.
        AppKit.NSColor.clearColor().set()
        AppKit.NSRectFill(self.bounds())
        if self.picture is None:
            return
        AppKit.NSGraphicsContext.currentContext().setImageInterpolation_(AppKit.NSImageInterpolationNone)
        self.picture.drawInRect_(self.bounds())

    def acceptsFirstMouse_(self, event):
        # The panel is never the key window; without this the first click on
        # it could be spent on choosing the window instead of reaching the cat.
        return True

    def mouseDown_(self, event):
        # macOS is believed to pass clicks on fully clear pixels to whatever
        # is underneath by itself. If one arrives anyway it is not on the cat.
        # The view fills the window, so the event's place in the window is its
        # place in the view.
        if self.hand is None or _is_clear(self.rgba, self.bounds().size, event.locationInWindow()):
            return
        spot = _pointer()
        if spot is not None:
            self.hand.press(*spot)

    def mouseDragged_(self, event):
        spot = _pointer() if self.hand is not None else None
        if spot is not None:
            self.hand.move(*spot)

    def menuForEvent_(self, event):
        # Asked by AppKit at a right click: the menu it should open there, or
        # none. The view's own menu (see CatWindow.set_menu), but only on the
        # cat, as with the left button.
        if _is_clear(self.rgba, self.bounds().size, event.locationInWindow()):
            return None
        return self.menu()

    def mouseUp_(self, event):
        # One lost while there is no screen leaves the cat held; the hand
        # drops it on the next release.
        spot = _pointer() if self.hand is not None else None
        if spot is not None:
            self.hand.release(*spot)


class CatWindow:
    """Positions are the logic's: x to the right, y the height above the
    ground, both in screen points, for the bottom-left corner of the cat."""

    def __init__(self, size=SIZE, scale=SCALE):
        self._size = size
        self._side = size * scale
        self._rgba = None
        rect = AppKit.NSMakeRect(0, 0, self._side, self._side)
        panel = AppKit.NSPanel.alloc().initWithContentRect_styleMask_backing_defer_(
            rect, _STYLE, AppKit.NSBackingStoreBuffered, False
        )
        panel.setOpaque_(False)
        panel.setBackgroundColor_(AppKit.NSColor.clearColor())
        panel.setHasShadow_(False)
        panel.setLevel_(AppKit.NSFloatingWindowLevel)
        panel.setCollectionBehavior_(_BEHAVIOUR)
        # A panel hides while its app is not the active one, and this app
        # never is: without this the cat would vanish.
        panel.setHidesOnDeactivate_(False)
        # "Hide Others" in any app would take the cat along, and an app with
        # no Dock icon has no plain way to bring it back.
        panel.setCanHide_(False)
        panel.setBecomesKeyOnlyIfNeeded_(True)
        self._view = DeskcatView.alloc().initWithFrame_(rect)
        panel.setContentView_(self._view)
        self._panel = panel

    def show(self):
        """Put the cat on screen without bringing this app to the front."""
        self._panel.orderFrontRegardless()

    def show_frame(self, rgba):
        """Draw what sprites.to_rgba() returns. The frame already shown costs nothing."""
        wanted = self._size * self._size * 4
        if len(rgba) != wanted:
            raise ValueError(f"a frame is {wanted} bytes of RGBA, not {len(rgba)}")
        if rgba == self._rgba:
            return
        self._rgba = bytes(rgba)
        self._view.picture = _bitmap(self._rgba, self._size)
        self._view.rgba = self._rgba
        self._view.setNeedsDisplay_(True)

    def move_to(self, x, y):
        """The ground is the bottom of the visible screen, above the Dock.
        macOS counts y upward from the bottom of the screen, as the logic does.
        Raises OSError, and moves nothing, while no screen is attached."""
        ground = _visible_frame().origin.y
        self._panel.setFrameOrigin_(AppKit.NSMakePoint(x, ground + y))

    def bounds(self):
        """(left, right, top) for World: the positions that keep the whole cat
        on the visible screen. Raises OSError while no screen is attached."""
        visible = _visible_frame()
        left = visible.origin.x
        right = max(left, left + visible.size.width - self._side)
        top = max(0.0, visible.size.height - self._side)
        return (left, right, top)

    def set_hand(self, hand):
        """Send the left mouse button to anything with press(x, y), move(x, y)
        and release(x, y): the pointer's position, in the same coordinates as
        move_to. None stops it."""
        self._view.hand = hand

    def set_menu(self, menu):
        """Open this NSMenu at a right click on the cat. None stops it."""
        self._view.setMenu_(menu)
