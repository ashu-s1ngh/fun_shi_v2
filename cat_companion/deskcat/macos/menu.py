"""The cat's menu on macOS: one menu for the right click on the cat and for the
item in the menu bar, and the small window that asks for the cat's name.

What the menu holds and does is not decided here: the entries come from the
driver, and the key of a chosen one goes back to it.
"""

import traceback

import AppKit

from deskcat.store import NAME_LIMIT, clean_name

# What the menu bar shows. The same whatever the cat is called: a name may be
# 40 characters long, and the menu bar has no room for that.
STATUS_TITLE = "\N{CAT FACE}"

# Held while the name window is open: the menu bar item still works then, and
# a second name window on top of the first helps nobody.
_asking = False


class DeskcatMenuTarget(AppKit.NSObject):
    """What AppKit calls for the menu. Only methods that AppKit itself calls
    may be defined here: PyObjC reads every method name as an Objective-C one.
    """

    owner = None  # the CatMenu

    def menuNeedsUpdate_(self, menu):
        # Just before the menu opens, in either place. An error must not go
        # into AppKit: it is shown, and the menu stays as it was.
        try:
            self.owner.fill()
        except Exception:
            traceback.print_exc()

    def choose_(self, item):
        # The driver lets no error out.
        self.owner.chosen(item.representedObject())


class CatMenu:
    """`driver` is anything with `entries` and `choose(key)`. `menu` is the
    NSMenu, for CatWindow.set_menu(); add_to_menu_bar() shows the same one
    there."""

    def __init__(self, driver):
        self._driver = driver
        # Kept here: a menu item does not keep its target alive.
        self._target = DeskcatMenuTarget.alloc().init()
        self._target.owner = self
        self._status = None
        self.menu = AppKit.NSMenu.alloc().init()
        # Off: left on, AppKit decides by itself which items can be chosen,
        # and Feed and Play would not be grey.
        self.menu.setAutoenablesItems_(False)
        self.menu.setDelegate_(self._target)
        self.fill()

    def fill(self):
        """Read the entries again: what the menu holds may change with what
        the cat is doing. AppKit asks for this each time the menu opens."""
        items = []
        for entry in self._driver.entries:
            item = AppKit.NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(entry.title, "choose:", "")
            item.setTarget_(self._target)
            item.setRepresentedObject_(entry.key)
            item.setEnabled_(entry.enabled)
            items.append(item)
        self.menu.removeAllItems()
        for item in items:
            self.menu.addItem_(item)

    def chosen(self, key):
        self._driver.choose(key)

    def add_to_menu_bar(self):
        """An item in the menu bar that opens the same menu. Once is enough."""
        if self._status is not None:
            return
        bar = AppKit.NSStatusBar.systemStatusBar()
        # Kept: the item leaves the menu bar when nothing holds it any more.
        self._status = bar.statusItemWithLength_(AppKit.NSVariableStatusItemLength)
        self._status.button().setTitle_(STATUS_TITLE)
        self._status.setMenu_(self.menu)


def ask_name(current):
    """Ask what the cat is called, in a small window with one text field that
    already holds the name it has. The text typed, or None for Cancel.

    A name the store's rule refuses (empty, or too long) gets a beep and the
    window again, with what was typed still in it. So the name that comes
    back is one that will be kept.
    """
    global _asking
    if _asking:
        return None
    _asking = True
    app = AppKit.NSApplication.sharedApplication()
    # The cat's app is never the one in front, and only the app in front gets
    # the keyboard: it comes forward for the question, and afterwards the app
    # that was in front gets the keyboard back.
    before = AppKit.NSWorkspace.sharedWorkspace().frontmostApplication()
    app.activateIgnoringOtherApps_(True)
    try:
        text = current or ""
        while True:
            text = _name_window(text)
            if text is None or clean_name(text) is not None:
                return text
            AppKit.NSBeep()
    finally:
        _asking = False
        if before is not None:
            before.activateWithOptions_(0)


def _name_window(text):
    """Show the window once, holding `text`: what is in the field at OK, None at Cancel."""
    alert = AppKit.NSAlert.alloc().init()
    alert.setMessageText_("What is the cat called?")
    alert.setInformativeText_(f"A name of 1 to {NAME_LIMIT} characters.")
    alert.addButtonWithTitle_("OK")
    alert.addButtonWithTitle_("Cancel")
    field = AppKit.NSTextField.alloc().initWithFrame_(AppKit.NSMakeRect(0, 0, 260, 24))
    field.setStringValue_(text)
    alert.setAccessoryView_(field)
    # So that typing goes into the field without a click on it first.
    alert.window().setInitialFirstResponder_(field)
    if alert.runModal() != AppKit.NSAlertFirstButtonReturn:
        return None
    return str(field.stringValue())
