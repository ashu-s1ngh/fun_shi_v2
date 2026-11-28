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


class DeskcatView(AppKit.NSView):
    """Draws one picture over its whole area with hard pixel edges.

    Only methods that AppKit itself calls may be defined here: PyObjC reads
    every method name as an Objective-C one.
    """

    picture = None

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
        self._view.setNeedsDisplay_(True)

    def move_to(self, x, y):
        """The ground is the bottom of the visible screen, above the Dock.
        macOS counts y upward from the bottom of the screen, as the logic does."""
        ground = self._visible_frame().origin.y
        self._panel.setFrameOrigin_(AppKit.NSMakePoint(x, ground + y))

    def bounds(self):
        """(left, right, top) for World: the positions that keep the whole cat
        on the visible screen."""
        visible = self._visible_frame()
        left = visible.origin.x
        right = max(left, left + visible.size.width - self._side)
        top = max(0.0, visible.size.height - self._side)
        return (left, right, top)

    def _visible_frame(self):
        """The screen with the menu bar, without the menu bar and the Dock.

        Read on every call, so a Dock that moves or resizes is followed. Not
        mainScreen(): that is the screen the user is typing on, and the cat
        would jump from screen to screen.
        """
        return AppKit.NSScreen.screens()[0].visibleFrame()
