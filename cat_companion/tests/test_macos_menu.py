import contextlib
import gc
import importlib
import json
import os
import subprocess
import sys
import types
import weakref

import pytest

import deskcat.macos
from deskcat.driver import Driver
from deskcat.hand import Hand
from deskcat.menu import ENTRIES, Entry, Menu
from deskcat.store import NAME_LIMIT

from .conftest import PROJECT_ROOT
from .test_loop import TAMA, started
from .test_macos_window import Recorder, appkit_used_in, fake_appkit, missing_from_real_appkit, rect
from .test_menu import Clock

SOURCE = PROJECT_ROOT / "deskcat" / "macos" / "menu.py"
MODULE = "deskcat.macos.menu"
CAT_FACE = "\N{CAT FACE}"


def add_menu_fakes(fake):
    """Adds what the menu, the menu bar and the name window need to a fake
    AppKit. `fake.user` is what the user will do in each name window, in
    turn: (the text typed or None to leave it, the button pressed)."""
    log, fake.alerts, fake.user, fake.status_items = fake.log, [], [], []

    class NSObject:
        @classmethod
        def alloc(cls):
            return cls()

        def init(self):
            return self

    class NSMenu(NSObject):
        def init(self):
            # As in AppKit: until told otherwise the menu decides by itself
            # which items can be chosen.
            self.items, self.autoenables, self.delegate, self.title = [], True, (lambda: None), ""
            return self

        def initWithTitle_(self, title):
            self.init().title = title
            return self

        def setAutoenablesItems_(self, flag):
            self.autoenables = flag

        def setDelegate_(self, delegate):
            # As in AppKit: a menu does not keep its delegate alive.
            self.delegate = weakref.ref(delegate)

        def addItem_(self, item):
            self.items.append(item)

        def removeAllItems(self):
            self.items = []

    class NSMenuItem(NSObject):
        def initWithTitle_action_keyEquivalent_(self, title, action, key):
            self.title, self.action, self.key = title, action, key
            self.target, self.represented, self.enabled, self.submenu = (lambda: None), None, True, None
            return self

        def setSubmenu_(self, menu):
            self.submenu = menu

        def setTarget_(self, target):
            # As in AppKit: an item does not keep its target alive.
            self.target = weakref.ref(target)

        def setRepresentedObject_(self, thing):
            self.represented = thing

        def representedObject(self):
            return self.represented

        def setEnabled_(self, flag):
            self.enabled = flag

    class StatusItem:
        def __init__(self, length):
            self.length, self.title, self.menu = length, None, None

        def button(self):
            return types.SimpleNamespace(setTitle_=lambda title: setattr(self, "title", title))

        def setMenu_(self, menu):
            self.menu = menu

    def status_item(length):
        item = StatusItem(length)
        # As in AppKit: the item is gone from the menu bar when nothing holds it.
        fake.status_items.append(weakref.ref(item))
        return item

    class NSTextField(NSObject):
        def initWithFrame_(self, frame):
            self.frame, self.text = frame, ""
            return self

        def setStringValue_(self, text):
            self.text = text

        def stringValue(self):
            return self.text

    class NSAlert(NSObject):
        def init(self):
            self.message = self.informative = self.field = self.first = self.shown = None
            self.buttons = []
            fake.alerts.append(self)
            return self

        def setMessageText_(self, text):
            self.message = text

        def setInformativeText_(self, text):
            self.informative = text

        def addButtonWithTitle_(self, title):
            self.buttons.append(title)

        def setAccessoryView_(self, view):
            self.field = view

        def window(self):
            return types.SimpleNamespace(setInitialFirstResponder_=lambda view: setattr(self, "first", view))

        def runModal(self):
            log.append(("NSAlert.runModal", ()))
            self.shown = self.field.stringValue()  # what the user finds in the field
            typed, button = fake.user.pop(0)
            if callable(typed):
                typed = typed()
            if typed is not None:
                self.field.setStringValue_(typed)
            return 1000 + self.buttons.index(button)

    fake.NSObject, fake.NSMenu, fake.NSMenuItem = NSObject, NSMenu, NSMenuItem
    fake.NSTextField, fake.NSAlert = NSTextField, NSAlert
    bar = types.SimpleNamespace(statusItemWithLength_=status_item)
    fake.NSStatusBar = types.SimpleNamespace(systemStatusBar=lambda: bar)
    fake.NSBeep = lambda: log.append(("NSBeep", ()))
    # The app that was in front before the name window came up.
    fake.front = Recorder(log, "front")
    fake.NSWorkspace = Recorder(log, "NSWorkspace", frontmostApplication=fake.front)
    if not hasattr(fake, "NSApplication"):
        fake.NSApplication = Recorder(log, "app")
    # The values the real AppKit gives, read from it by hand.
    fake.NSVariableStatusItemLength = -1
    fake.NSAlertFirstButtonReturn = 1000
    return fake


def can_be_chosen(menu, item):
    """AppKit's rule. A menu left to decide by itself ignores what the item
    was told and looks only at whether its target has the action."""
    if not menu.autoenables:
        return item.enabled
    return hasattr(item.target(), item.action.replace(":", "_"))


def opened(menu):
    """What the user sees when the menu opens, some time after it was made:
    (title, can it be chosen) of each item. AppKit asks the menu's delegate,
    if it is still there, to bring the menu up to date first."""
    gc.collect()
    delegate = menu.delegate()
    if delegate is not None:
        delegate.menuNeedsUpdate_(menu)
    return [(item.title, can_be_chosen(menu, item)) for item in menu.items]


def pick(menu, title):
    """The user opens the menu and chooses the item with this title."""
    assert (title, True) in opened(menu), f"{title!r} is not there or is greyed out"
    item = next(item for item in menu.items if item.title == title)
    assert item.target() is not None, "nothing kept the item's target alive"
    getattr(item.target(), item.action.replace(":", "_"))(item)


def status_item(mac):
    """The one item in the menu bar, or None when there is none (any more)."""
    gc.collect()
    alive = [item() for item in mac.AppKit.status_items if item() is not None]
    assert len(alive) <= 1
    return alive[0] if alive else None


@contextlib.contextmanager
def loaded(fake, *modules):
    """These deskcat.macos modules bound to a fake AppKit; all gone afterwards."""
    names = ("AppKit", *(f"deskcat.macos.{name}" for name in ("window", "menu", "app")))
    before = {name: sys.modules.pop(name, None) for name in names}
    sys.modules["AppKit"] = fake
    try:
        yield [importlib.import_module(f"deskcat.macos.{name}") for name in modules]
    finally:
        for name, module in before.items():
            vars(deskcat.macos).pop(name.rpartition(".")[2], None)
            sys.modules.pop(name, None)
            if module is not None:
                sys.modules[name] = module


@pytest.fixture
def mac():
    with loaded(add_menu_fakes(fake_appkit()), "menu") as (module,):
        yield module


class Chosen:
    """A driver that only writes down what was chosen."""

    def __init__(self):
        self.entries, self.keys = ENTRIES, []

    def choose(self, key):
        self.keys.append(key)


def names_in(mac):
    return [name for name, _ in mac.AppKit.log]


def test_the_menu_holds_the_entries_in_order_with_feed_and_play_greyed_out(mac):
    kept = mac.CatMenu(Chosen())
    menu = kept.menu
    listed = [(item.title, item.enabled, item.action, item.key, item.represented) for item in menu.items]
    assert listed == [(entry.title, entry.enabled, "choose:", "", entry.key) for entry in ENTRIES]
    assert opened(menu) == [("Feed", False), ("Play", False), ("Sleep", True), ("Name...", True), ("Quit", True)]


def test_a_chosen_item_reaches_the_driver_with_the_key_of_its_entry(mac):
    driver = Chosen()
    kept = mac.CatMenu(driver)
    menu = kept.menu
    for title in ("Quit", "Sleep", "Name..."):
        pick(menu, title)
    assert driver.keys == ["quit", "sleep", "settings"]
    with pytest.raises(AssertionError, match="greyed out"):
        pick(menu, "Feed")


def test_the_menu_works_for_as_long_as_the_cat_menu_is_kept_and_no_longer(mac):
    driver = Chosen()
    cat_menu = mac.CatMenu(driver)
    menu = cat_menu.menu
    pick(menu, "Sleep")  # AppKit keeps neither the target nor the delegate alive: the CatMenu does
    assert driver.keys == ["sleep"]

    del cat_menu
    driver.entries = ()
    assert len(opened(menu)) == len(ENTRIES)  # nobody is left to bring it up to date
    with pytest.raises(AssertionError, match="target alive"):
        pick(menu, "Sleep")


def test_the_entries_are_read_again_each_time_the_menu_opens(mac):
    driver = Chosen()
    kept = mac.CatMenu(driver)
    menu = kept.menu
    driver.entries = (Entry("wake", "Wake up"), Entry("feed", "Feed", enabled=False))
    assert opened(menu) == [("Wake up", True), ("Feed", False)]
    pick(menu, "Wake up")
    assert driver.keys == ["wake"]


def test_an_error_while_the_menu_is_brought_up_to_date_is_shown_and_leaves_it_as_it_was(mac, capsys):
    driver = Chosen()
    kept = mac.CatMenu(driver)
    menu = kept.menu
    driver.entries = (Entry("wake", "Wake up"), "not an entry")
    assert [title for title, _ in opened(menu)] == [entry.title for entry in ENTRIES]
    assert "AttributeError: 'str' object has no attribute" in capsys.readouterr().err


def test_the_menu_bar_item_shows_a_cat_face_and_holds_the_same_menu(mac):
    cat_menu = mac.CatMenu(Chosen())
    assert status_item(mac) is None
    cat_menu.add_to_menu_bar()
    cat_menu.add_to_menu_bar()
    item = status_item(mac)  # still there, and only one
    assert item.menu is cat_menu.menu and (item.title, item.length) == (CAT_FACE, -1)
    assert mac.STATUS_TITLE == CAT_FACE and len(mac.AppKit.status_items) == 1


def test_the_name_window_holds_the_name_and_gives_back_what_was_typed(mac):
    mac.AppKit.user = [("  Momo ", "OK")]
    assert mac.ask_name("Mochi") == "  Momo "  # as typed: the one rule for a name is the store's
    (alert,) = mac.AppKit.alerts
    assert alert.shown == "Mochi" and alert.buttons == ["OK", "Cancel"]
    assert alert.message == "What is the cat called?" and str(NAME_LIMIT) in alert.informative
    assert alert.first is alert.field and alert.field.frame == rect(0, 0, 260, 24)


def test_the_name_window_gives_none_at_cancel_whatever_was_typed(mac):
    mac.AppKit.user = [("Momo", "Cancel"), (None, "Cancel")]
    assert mac.ask_name("Mochi") is None
    assert mac.ask_name(None) is None  # no name yet: an empty field
    assert [alert.shown for alert in mac.AppKit.alerts] == ["Mochi", ""]


@pytest.mark.parametrize("button", ["OK", "Cancel"])
def test_the_app_comes_forward_for_the_name_window_and_gives_the_keyboard_back(mac, button):
    mac.AppKit.user = [("Momo", button)]
    mac.ask_name("Mochi")
    assert names_in(mac) == [
        "app.sharedApplication",
        "NSWorkspace.sharedWorkspace",
        "NSWorkspace.frontmostApplication",
        "app.activateIgnoringOtherApps_",
        "NSAlert.runModal",
        "front.activateWithOptions_",
    ]
    assert mac.AppKit.log[3][1] == (True,) and mac.AppKit.log[5][1] == (0,)


def test_with_no_app_in_front_the_name_window_still_answers_and_gives_the_keyboard_to_nobody(mac):
    # What a Mac says when no app is in front: None, not an app.
    mac.AppKit.NSWorkspace = Recorder(mac.AppKit.log, "NSWorkspace", frontmostApplication=None)
    mac.AppKit.user = [("Momo", "OK"), ("Tama", "Cancel")]
    assert mac.ask_name("Mochi") == "Momo"
    assert mac.ask_name("Mochi") is None
    assert names_in(mac).count("NSWorkspace.frontmostApplication") == names_in(mac).count("NSAlert.runModal") == 2
    assert "front.activateWithOptions_" not in names_in(mac)


def test_a_name_that_would_be_refused_gets_a_beep_and_the_window_again(mac):
    too_long = "m" * (NAME_LIMIT + 1)
    mac.AppKit.user = [("   ", "OK"), (too_long, "OK"), (too_long[:-1], "OK")]
    assert mac.ask_name("Mochi") == too_long[:-1]
    # What was typed is still there to be put right.
    assert [alert.shown for alert in mac.AppKit.alerts] == ["Mochi", "   ", too_long]
    assert names_in(mac).count("NSBeep") == 2
    assert names_in(mac).count("app.activateIgnoringOtherApps_") == names_in(mac).count("front.activateWithOptions_") == 1

    mac.AppKit.user = [("", "OK"), (None, "Cancel")]
    assert mac.ask_name("Mochi") is None


def test_a_second_name_window_is_not_opened_on_top_of_the_first(mac):
    asked_again = []

    def while_it_is_open():
        asked_again.append(mac.ask_name("Mochi"))
        return "Momo"

    mac.AppKit.user = [(while_it_is_open, "OK"), ("Tama", "OK")]
    assert mac.ask_name("Mochi") == "Momo"
    assert asked_again == [None] and len(mac.AppKit.alerts) == 1
    assert mac.ask_name("Momo") == "Tama"  # and it can be asked again afterwards


def test_a_name_window_that_fails_lets_the_error_out_gives_the_keyboard_back_and_can_be_asked_again(mac):
    def fails():
        raise RuntimeError("the name window broke")

    mac.AppKit.user = [(fails, "OK"), ("Tama", "OK")]
    with pytest.raises(RuntimeError, match="the name window broke"):  # catching it is the driver's job
        mac.ask_name("Mochi")
    # The app that was in front has the keyboard again, error or not.
    assert names_in(mac)[-2:] == ["NSAlert.runModal", "front.activateWithOptions_"]
    assert mac.AppKit.log[-1][1] == (0,)

    # The "a question is open" mark did not stay set: Name... opens again.
    assert mac.ask_name("Mochi") == "Tama"
    assert len(mac.AppKit.alerts) == 2 and names_in(mac).count("front.activateWithOptions_") == 2


def test_sleep_name_and_quit_from_the_menu_with_the_real_driver_menu_and_loop(mac, tmp_path, monkeypatch):
    def ended(code):
        raise AssertionError(f"the driver ended the process with code {code}")

    monkeypatch.setattr(os, "_exit", ended)
    path = tmp_path / "data" / "state.json"
    loop, window = started(path, TAMA)
    clock, timers, ends = Clock(), [], []
    driver = Driver(loop, Hand(loop.cat), Menu(loop, mac.ask_name, lambda: ends.append("end")), clock, timers.append)
    driver.follow_rate()
    kept = mac.CatMenu(driver)
    menu = kept.menu

    pick(menu, "Sleep")
    assert loop.cat.asleep and timers == [10, 1]

    mac.AppKit.user = [("Momo", "OK")]
    pick(menu, "Name...")
    assert mac.AppKit.alerts[0].shown == "Tama"
    assert loop.name == "Momo" and json.loads(path.read_text())["name"] == "Momo"

    saved = path.read_bytes()
    pick(menu, "Quit")
    assert ends == ["end"] and path.read_bytes() == saved  # the ending is the window layer's, and so is its save


FOUR = [("Cut", "cut:", "x"), ("Copy", "copy:", "c"), ("Paste", "paste:", "v"), ("Select All", "selectAll:", "a")]


def test_the_main_menu_holds_an_empty_first_menu_and_an_edit_menu_with_the_four(mac):
    menu = mac.main_menu()
    own, edit = menu.items
    # macOS takes the first item for the app's own menu: an empty one goes
    # there, so that Edit is not taken for it.
    assert (own.title, own.submenu.title, own.submenu.items) == ("", "", [])
    assert (edit.title, edit.submenu.title) == ("Edit", "Edit")
    assert all((item.action, item.key) == (None, "") for item in menu.items)
    four = edit.submenu.items
    assert [(item.title, item.action, item.key) for item in four] == FOUR == list(mac.EDIT_ENTRIES)
    # No target: AppKit then sends the action to whatever has the keyboard,
    # which is the name field. And AppKit is left to say which can be chosen.
    assert all(item.target() is None and item.represented is None and item.enabled for item in four)
    assert menu.autoenables and own.submenu.autoenables and edit.submenu.autoenables


def test_the_main_menu_is_a_new_one_each_time_and_leaves_the_cats_menu_as_it_was(mac):
    kept = mac.CatMenu(Chosen())
    before = opened(kept.menu)
    first, second = mac.main_menu(), mac.main_menu()
    menus = [first, second, *(item.submenu for menu in (first, second) for item in menu.items), kept.menu]
    assert len(menus) == len({id(menu) for menu in menus}) == 7
    assert len(first.items) == len(second.items) == 2 and len(second.items[1].submenu.items) == 4
    assert opened(kept.menu) == before and len(before) == len(ENTRIES) and kept.menu.autoenables is False


# A real menu, built with no screen, no app run and nothing shown: a child
# process asks it what it holds. Cmd is what AppKit adds to the key by itself.
MAIN_MENU_PROBE = """
import json, sys
try:
    import AppKit
except ImportError:
    sys.exit(3)
from deskcat.macos import menu
top = menu.main_menu().itemArray()
own, edit = (item.submenu() for item in top)
cmd = AppKit.NSEventModifierFlagCommand
four = [
    [str(item.title()), str(item.action()), str(item.keyEquivalent()), item.target() is None and item.keyEquivalentModifierMask() == cmd]
    for item in edit.itemArray()
]
print(json.dumps([len(top), own.numberOfItems(), str(top[1].title()), str(edit.title()), bool(edit.autoenablesItems()), four]))
"""


@pytest.mark.skipif(sys.platform != "darwin", reason="AppKit exists only on macOS")
def test_the_main_menu_built_by_the_real_appkit_holds_the_four_with_cmd_and_no_target():
    done = subprocess.run([sys.executable, "-B", "-c", MAIN_MENU_PROBE], cwd=PROJECT_ROOT, capture_output=True, text=True)
    if done.returncode == 3:
        pytest.skip("the real AppKit is not installed here")
    assert done.returncode == 0, f"the child ended with {done.returncode}: {done.stderr[-300:]}"
    assert json.loads(done.stdout) == [2, 0, "Edit", "Edit", True, [[*entry, True] for entry in FOUR]]


# What calls are made on in menu.py that is plain Python (see appkit_used_in).
PLAIN = {"self", "self.owner", "self._driver", "items"}
# Classes that are not named in menu.py but whose things it is handed: the
# item in the menu bar, the window of the alert, the app that was in front.
HANDED = ["NSStatusItem", "NSWindow", "NSRunningApplication"]

# Whether a protocol of the real AppKit has these methods: names only.
PROTOCOL_PROBE = """
import sys, AppKit, objc
has = {method["selector"].decode() for method in objc.protocolNamed(sys.argv[1]).instanceMethods()}
print(",".join(selector for selector in sys.argv[2:] if selector not in has))
"""


@pytest.mark.skipif(sys.platform != "darwin", reason="AppKit exists only on macOS")
def test_every_appkit_name_and_method_used_exists_in_the_real_appkit(mac):
    source = SOURCE.read_text()
    names, methods, others = appkit_used_in(source, PLAIN)
    assert {"NSMenu", "NSMenuItem", "NSStatusBar", "NSAlert", "NSTextField", "NSWorkspace", "NSObject"} <= set(names)
    assert {"setAutoenablesItems_", "statusItemWithLength_", "runModal", "activateWithOptions_", "button"} <= set(methods)
    assert {"initWithTitle_", "setSubmenu_"} <= set(methods)
    assert PLAIN <= others  # nothing is listed that is not there

    # The two methods written for AppKit to call. One is the action the items
    # are given, by its Objective-C name; the other is asked of the protocol.
    ours = {"choose_", "menuNeedsUpdate_"}
    assert ours <= set(methods) and source.count('"choose:"') == 1
    methods = [method for method in methods if method not in ours]
    assert missing_from_real_appkit([*names, *HANDED], methods) == ""
    assert missing_from_real_appkit([*names, "NSMenuu"], [*methods, "runModel"]) == "NSMenuu,activateWithOptions_,button,setInitialFirstResponder_,runModel"

    # The four actions of the main menu are not ours: the text that is being
    # typed into has them, and a misspelt one would only never be found.
    actions = [action.replace(":", "_") for _, action, _ in mac.EDIT_ENTRIES]
    assert len(actions) == 4 and all(source.count(f'"{action}"') == 1 for _, action, _ in mac.EDIT_ENTRIES)
    assert missing_from_real_appkit(["NSText"], [*actions, "selectall_"]) == "selectall_"

    asked = ["NSMenuDelegate", "menuNeedsUpdate:", "menuNeedsUpdat:"]
    done = subprocess.run([sys.executable, "-B", "-c", PROTOCOL_PROBE, *asked], cwd=PROJECT_ROOT, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    assert done.stdout.strip() == "menuNeedsUpdat:"
