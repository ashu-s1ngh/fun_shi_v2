import pathlib
import sys

import pytest

from deskcat.menu import Entry, Menu
from deskcat.windows import startup

from .conftest import PROJECT_ROOT

RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
COMMAND = r'"C:\Users\me\cat_companion\run_cat.bat"'

# The kinds of value, by winreg's own numbers.
REG_NONE, REG_SZ, REG_EXPAND_SZ, REG_BINARY, REG_DWORD, REG_MULTI_SZ = 0, 1, 2, 3, 4, 7


class Key:
    """An open key, with the two ways real winreg has to close one: Close(),
    and leaving a with block."""

    def __init__(self):
        self.open = True

    def Close(self):
        self.open = False

    def __enter__(self):
        return self

    def __exit__(self, *error):
        self.Close()


class Winreg:
    """A fake registry in place of the winreg module, which a Mac does not
    have. It holds the user's Run key with the cat's value in it."""

    HKEY_CURRENT_USER = 0x80000001
    HKEY_LOCAL_MACHINE = 0x80000002
    KEY_READ = 0x20019
    KEY_WRITE = 0x20006
    KEY_ALL_ACCESS = 0xF003F
    KEY_SET_VALUE = 0x0002
    REG_SZ, REG_EXPAND_SZ, REG_BINARY = 1, 2, 3

    def __init__(self):
        self.keys = {(self.HKEY_CURRENT_USER, RUN): {"DeskCat": (COMMAND, REG_SZ)}}
        self.open_error = None
        self.query_error = None
        self.create_error = None
        self.set_error = None
        self.delete_error = None
        self.opened = []  # what was asked for: (root, path, reserved, right)
        self.handles = []  # every key that was handed out
        self.asked = []  # the names of the values asked for
        self.created = []  # what was asked for with CreateKeyEx: (root, path, reserved, right)
        self.written = []  # what was handed to SetValueEx: (name, reserved, kind, value)
        self.deleted = []  # the names of the values asked to go

    @property
    def run(self):
        return self.keys[(self.HKEY_CURRENT_USER, RUN)]

    def left_open(self):
        return sum(handle.open for handle in self.handles)

    def OpenKey(self, key, sub_key, reserved=0, access=KEY_READ):
        self.opened.append((key, sub_key, reserved, access))
        if self.open_error is not None:
            raise self.open_error
        if (key, sub_key) not in self.keys:
            raise FileNotFoundError(2, "The system cannot find the file specified")
        handle = Key()
        handle.values = self.keys[(key, sub_key)]
        handle.access = access
        self.handles.append(handle)
        return handle

    def CreateKeyEx(self, key, sub_key, reserved=0, access=KEY_WRITE):
        """Opens the key as OpenKey does, and makes it first when it is not there."""
        self.created.append((key, sub_key, reserved, access))
        if self.create_error is not None:
            raise self.create_error
        handle = Key()
        handle.values = self.keys.setdefault((key, sub_key), {})
        handle.access = access
        self.handles.append(handle)
        return handle

    def SetValueEx(self, key, value_name, reserved, type, value):
        self.written.append((value_name, reserved, type, value))
        if not key.open:
            raise OSError(6, "The handle is invalid")
        if not key.access & self.KEY_SET_VALUE:
            raise PermissionError(5, "Access is denied")
        if self.set_error is not None:
            raise self.set_error
        key.values[value_name] = (value, type)

    def DeleteValue(self, key, value):
        self.deleted.append(value)
        if not key.open:
            raise OSError(6, "The handle is invalid")
        if not key.access & self.KEY_SET_VALUE:
            raise PermissionError(5, "Access is denied")
        if self.delete_error is not None:
            raise self.delete_error
        if value not in key.values:
            raise FileNotFoundError(2, "The system cannot find the file specified")
        del key.values[value]

    def QueryValueEx(self, key, value_name):
        self.asked.append(value_name)
        if not key.open:
            raise OSError(6, "The handle is invalid")
        if self.query_error is not None:
            raise self.query_error
        if value_name not in key.values:
            raise FileNotFoundError(2, "The system cannot find the file specified")
        return key.values[value_name]


@pytest.fixture
def winreg(monkeypatch):
    winreg = Winreg()
    monkeypatch.setitem(sys.modules, "winreg", winreg)
    return winreg


@pytest.mark.parametrize("kind", [REG_SZ, REG_EXPAND_SZ])
def test_a_text_value_named_deskcat_means_the_cat_starts_at_login(winreg, kind):
    winreg.run["DeskCat"] = (COMMAND, kind)
    assert startup.starts_at_login() is True
    assert len(winreg.handles) == 1 and winreg.left_open() == 0


def test_the_key_asked_for_is_the_users_run_key_and_the_right_is_read_only(winreg):
    startup.starts_at_login()
    assert winreg.opened == [(winreg.HKEY_CURRENT_USER, RUN, 0, winreg.KEY_READ)]


def test_the_value_asked_for_is_deskcat(winreg):
    startup.starts_at_login()
    assert winreg.asked == ["DeskCat"]


def test_the_key_and_the_value_have_names():
    assert startup.RUN_KEY == r"Software\Microsoft\Windows\CurrentVersion\Run"
    assert startup.VALUE_NAME == "DeskCat"


def test_no_value_is_not_starting_whatever_else_starts(winreg):
    del winreg.run["DeskCat"]
    winreg.run["OtherApp"] = (r"C:\other\app.exe", REG_SZ)
    assert startup.starts_at_login() is False
    assert winreg.asked == ["DeskCat"]
    assert len(winreg.handles) == 1 and winreg.left_open() == 0


def test_no_key_is_not_starting(winreg):
    winreg.keys.clear()
    assert startup.starts_at_login() is False
    assert len(winreg.opened) == 1 and winreg.asked == [] and winreg.handles == []


def test_the_same_value_under_another_key_is_not_starting(winreg):
    winreg.keys[(winreg.HKEY_LOCAL_MACHINE, RUN)] = winreg.keys.pop((winreg.HKEY_CURRENT_USER, RUN))
    assert startup.starts_at_login() is False


def test_an_empty_text_is_not_starting(winreg):
    winreg.run["DeskCat"] = ("", REG_SZ)
    assert startup.starts_at_login() is False
    assert winreg.left_open() == 0


@pytest.mark.parametrize(
    "value, kind",
    [(b"run_cat.bat\x00", REG_BINARY), (1, REG_DWORD), (["run_cat.bat"], REG_MULTI_SZ), (None, REG_NONE)],
)
def test_a_value_that_is_not_text_is_not_starting(winreg, value, kind):
    winreg.run["DeskCat"] = (value, kind)
    assert startup.starts_at_login() is False
    assert winreg.left_open() == 0


@pytest.mark.parametrize("error", [OSError("registry is broken"), PermissionError(5, "Access is denied")])
def test_an_os_error_from_opening_the_key_is_not_starting(winreg, error):
    winreg.open_error = error
    assert startup.starts_at_login() is False
    assert len(winreg.opened) == 1 and winreg.asked == [] and winreg.handles == []


@pytest.mark.parametrize("error", [OSError("registry is broken"), PermissionError(5, "Access is denied")])
def test_an_os_error_from_asking_the_value_is_not_starting_and_the_key_is_closed(winreg, error):
    winreg.query_error = error
    assert startup.starts_at_login() is False
    assert winreg.asked == ["DeskCat"]
    assert len(winreg.handles) == 1 and winreg.left_open() == 0


def test_no_winreg_at_all_is_not_starting(monkeypatch):
    monkeypatch.setitem(sys.modules, "winreg", None)  # the import fails, as on this Mac
    with pytest.raises(ImportError):
        import winreg  # noqa: F401
    assert startup.starts_at_login() is False


def test_the_module_keeps_no_winreg_of_its_own():
    assert not hasattr(startup, "winreg")


def test_windows_is_asked_again_on_every_call_and_nothing_is_remembered(winreg):
    assert startup.starts_at_login() is True
    assert startup.starts_at_login() is True
    assert len(winreg.opened) == 2 and winreg.asked == ["DeskCat", "DeskCat"]
    del winreg.run["DeskCat"]  # switched off, in Task Manager for one
    assert startup.starts_at_login() is False
    winreg.run["DeskCat"] = (COMMAND, REG_SZ)
    assert startup.starts_at_login() is True
    # A failure is not remembered either: the next call that works is believed.
    winreg.open_error = OSError("once")
    assert startup.starts_at_login() is False
    winreg.open_error = None
    assert startup.starts_at_login() is True
    assert len(winreg.opened) == 6 and len(winreg.handles) == 5 and winreg.left_open() == 0


OLD = (r'"C:\old place\run_cat.bat"', REG_EXPAND_SZ)
ERRORS = [OSError("registry is broken"), PermissionError(5, "Access is denied")]


@pytest.mark.parametrize("command", [COMMAND, "  " + COMMAND + " ", "cat"])
def test_switched_on_the_value_holds_the_very_command_as_text_under_the_users_run_key(winreg, command):
    del winreg.run["DeskCat"]
    assert startup.starts_at_login() is False
    assert startup.start_at_login(command) is True
    assert winreg.keys == {(winreg.HKEY_CURRENT_USER, RUN): {"DeskCat": (command, REG_SZ)}}
    assert winreg.written == [("DeskCat", 0, winreg.REG_SZ, command)]
    assert startup.starts_at_login() is True
    assert winreg.left_open() == 0


def test_the_right_asked_for_is_to_set_a_value_and_nothing_more(winreg):
    startup.start_at_login(COMMAND)
    assert winreg.created == [(winreg.HKEY_CURRENT_USER, RUN, 0, winreg.KEY_SET_VALUE)]
    assert winreg.KEY_SET_VALUE == 2
    assert winreg.opened == []  # the key is not opened a second way


def test_a_user_with_no_run_key_gets_one(winreg):
    winreg.keys.clear()
    assert startup.start_at_login(COMMAND) is True
    assert winreg.keys == {(winreg.HKEY_CURRENT_USER, RUN): {"DeskCat": (COMMAND, REG_SZ)}}
    assert startup.starts_at_login() is True


def test_an_old_value_is_written_over(winreg):
    winreg.run["DeskCat"] = OLD
    assert startup.start_at_login(COMMAND) is True
    assert winreg.run["DeskCat"] == (COMMAND, REG_SZ)


def test_other_programs_values_are_left_as_they_were(winreg):
    others = {"OtherApp": (r"C:\other\app.exe", REG_SZ), "Bytes": (b"\x01\x02", REG_BINARY)}
    winreg.run.update(others)
    assert startup.start_at_login(COMMAND) is True
    assert winreg.run == {**others, "DeskCat": (COMMAND, REG_SZ)}
    assert [name for name, *_ in winreg.written] == ["DeskCat"]


def test_the_key_is_closed_again_after_the_write(winreg):
    assert startup.start_at_login(COMMAND) is True
    assert len(winreg.handles) == 1 and winreg.left_open() == 0


@pytest.mark.parametrize("error", ERRORS)
def test_an_os_error_from_opening_the_key_is_a_no_and_nothing_is_written(winreg, error):
    winreg.run["DeskCat"] = OLD
    winreg.create_error = error
    assert startup.start_at_login(COMMAND) is False
    assert len(winreg.created) == 1 and winreg.written == [] and winreg.handles == []
    assert winreg.run == {"DeskCat": OLD}


@pytest.mark.parametrize("error", ERRORS)
def test_an_os_error_from_the_write_is_a_no_nothing_is_written_and_the_key_is_closed(winreg, error):
    winreg.run["DeskCat"] = OLD
    winreg.set_error = error
    assert startup.start_at_login(COMMAND) is False
    assert winreg.run == {"DeskCat": OLD}
    assert len(winreg.handles) == 1 and winreg.left_open() == 0


def test_a_no_is_not_remembered(winreg):
    winreg.set_error = OSError("once")
    assert startup.start_at_login(COMMAND) is False
    winreg.set_error = None
    assert startup.start_at_login(COMMAND) is True
    assert len(winreg.created) == 2 and winreg.left_open() == 0


def test_no_winreg_at_all_cannot_be_switched_on(monkeypatch):
    monkeypatch.setitem(sys.modules, "winreg", None)  # the import fails, as on this Mac
    assert startup.start_at_login(COMMAND) is False


BAD_COMMANDS = [
    None,
    COMMAND.encode(),
    1,
    [COMMAND],
    "",
    "   ",
    COMMAND + "\n",
    COMMAND + "\r\ncalc.exe",
    "run\x00cat",
    "run\tcat",
    "run\x1fcat",
    "run\x7fcat",
    "c" * 261,
]


@pytest.mark.parametrize("command", BAD_COMMANDS)
def test_a_bad_command_is_a_value_error_and_windows_is_not_asked_at_all(winreg, command):
    winreg.run["DeskCat"] = OLD
    with pytest.raises(ValueError):
        startup.start_at_login(command)
    assert winreg.created == [] and winreg.opened == [] and winreg.written == [] and winreg.handles == []
    assert winreg.run == {"DeskCat": OLD}


@pytest.mark.parametrize("command", BAD_COMMANDS)
def test_a_bad_command_is_refused_even_with_no_winreg_at_all(monkeypatch, command):
    monkeypatch.setitem(sys.modules, "winreg", None)
    with pytest.raises(ValueError):  # the look comes first, so it is not the False of "not Windows"
        startup.start_at_login(command)


def test_a_command_of_exactly_the_longest_length_is_taken(winreg):
    assert startup.LONGEST_COMMAND == 260
    command = "c" * 260
    assert startup.start_at_login(command) is True
    assert winreg.run["DeskCat"] == (command, REG_SZ)


FOLDER = r"C:\Users\me\cat_companion"
AT_LOGIN = r'"C:\Users\me\cat_companion\.venv\Scripts\pythonw.exe" "C:\Users\me\cat_companion\start_cat.pyw"'


def test_the_command_is_the_cats_own_pythonw_and_the_login_script_each_whole_and_in_quote_marks():
    assert startup.login_command(FOLDER) == AT_LOGIN
    assert startup.LOGIN_SCRIPT == "start_cat.pyw"


def test_a_folder_with_spaces_stays_inside_its_quote_marks():
    assert startup.login_command(r"D:\My Things\the cat") == (
        r'"D:\My Things\the cat\.venv\Scripts\pythonw.exe" "D:\My Things\the cat\start_cat.pyw"'
    )


@pytest.mark.parametrize(
    "folder",
    [
        FOLDER + "\\",
        "C:/Users/me/cat_companion",
        "C:/Users/me/cat_companion/",
        pathlib.PureWindowsPath(FOLDER),
        pathlib.Path("C:/Users/me/cat_companion"),
    ],
)
def test_a_slash_at_the_end_forward_slashes_and_a_path_object_give_the_same_text(folder):
    assert startup.login_command(folder) == AT_LOGIN


def test_a_share_is_taken():
    assert startup.login_command(r"\\server\share\cat") == (
        r'"\\server\share\cat\.venv\Scripts\pythonw.exe" "\\server\share\cat\start_cat.pyw"'
    )


def test_the_command_passes_the_look_and_is_the_very_value_written(winreg):
    command = startup.login_command(FOLDER)
    startup._refuse_a_bad_command(command)  # no ValueError
    assert startup.start_at_login(command) is True
    assert winreg.run["DeskCat"] == (AT_LOGIN, REG_SZ)


# Twice the folder, the two names after it, four quote marks and a space.
REST = len(r"\.venv\Scripts\pythonw.exe") + len(r"\start_cat.pyw") + 5


def folder_of(length):
    return "C:\\" + "c" * (length - 3)


@pytest.mark.parametrize(
    "folder",
    [
        r"\Users\me\cat",  # no drive
        "/Users/me/cat",  # no drive: a Mac's
        "C:cat",  # a drive, but not from the root
        "cat",
        r"me\cat",
        ".",
        "",
        r'C:\Users\the "best" cat',
        '"' + FOLDER + '"',
        "C:\\Users\\me\ncat",
        "C:\\Users\\me\\cat\r\n",
        "C:\\Users\\me\tcat",
        folder_of(108),  # one too long
        folder_of(400),
    ],
)
def test_no_command_for_a_folder_that_gives_no_good_one(folder):
    assert startup.login_command(folder) is None


def test_the_longest_folder_that_still_fits_is_taken():
    # The text holds the folder twice, so its length goes up in twos: 259,
    # then 261. No folder gives exactly 260.
    assert REST == 45 and startup.LONGEST_COMMAND == 260
    command = startup.login_command(folder_of(107))
    assert len(command) == 259
    assert command == f'"{folder_of(107)}\\.venv\\Scripts\\pythonw.exe" "{folder_of(107)}\\start_cat.pyw"'
    assert startup.login_command(folder_of(108)) is None  # it would be 261


def test_without_a_folder_the_cats_own_is_used(monkeypatch):
    monkeypatch.setattr(startup, "_own_folder", lambda: pathlib.PureWindowsPath(FOLDER))
    assert startup.login_command() == AT_LOGIN
    assert startup.login_command(None) == AT_LOGIN


def test_the_cats_own_folder_is_two_above_the_files_and_on_this_mac_gives_no_command():
    assert startup._own_folder() == PROJECT_ROOT
    assert (startup._own_folder() / "deskcat" / "windows" / "startup.py").samefile(startup.__file__)
    assert startup.login_command() is None or sys.platform == "win32"
    assert startup.login_command(PROJECT_ROOT) is None or sys.platform == "win32"


def test_nothing_on_the_disk_is_made_or_looked_at(monkeypatch, tmp_path):
    def looked():
        raise AssertionError("the disk was asked where the cat is")

    monkeypatch.setattr(startup, "_own_folder", looked)  # the one place that asks the disk
    monkeypatch.chdir(tmp_path)
    assert startup.login_command(r"C:\no\such\folder") == (
        r'"C:\no\such\folder\.venv\Scripts\pythonw.exe" "C:\no\such\folder\start_cat.pyw"'
    )
    assert startup.login_command("cat") is None
    assert startup.login_command(tmp_path / "cat") is None or sys.platform == "win32"
    assert list(tmp_path.iterdir()) == []


OTHERS = {"OtherApp": (r"C:\other\app.exe", REG_SZ), "Bytes": (b"\x01\x02", REG_BINARY)}


def test_switched_off_the_value_is_gone_and_the_cat_no_longer_starts_at_login(winreg):
    assert startup.starts_at_login() is True
    assert startup.stop_at_login() is True
    assert winreg.keys == {(winreg.HKEY_CURRENT_USER, RUN): {}}
    assert startup.starts_at_login() is False
    assert winreg.left_open() == 0


def test_switching_off_opens_the_users_run_key_with_the_right_to_set_a_value_and_nothing_more(winreg):
    startup.stop_at_login()
    assert winreg.opened == [(winreg.HKEY_CURRENT_USER, RUN, 0, winreg.KEY_SET_VALUE)]
    assert winreg.created == []  # opened, not made
    assert len(winreg.handles) == 1 and winreg.left_open() == 0


def test_the_value_asked_to_go_is_deskcat_and_other_programs_values_stay(winreg):
    winreg.run.update(OTHERS)
    assert startup.stop_at_login() is True
    assert winreg.deleted == ["DeskCat"]
    assert winreg.run == OTHERS
    assert winreg.written == []


def test_on_off_and_on_again_ends_on_with_the_command_back(winreg):
    assert startup.start_at_login(AT_LOGIN) is True
    assert startup.stop_at_login() is True
    assert startup.starts_at_login() is False
    assert startup.start_at_login(AT_LOGIN) is True
    assert startup.starts_at_login() is True
    assert winreg.run == {"DeskCat": (AT_LOGIN, REG_SZ)}
    assert winreg.left_open() == 0


def test_off_twice_is_a_yes_both_times_and_windows_is_asked_both_times(winreg):
    assert startup.stop_at_login() is True
    assert startup.stop_at_login() is True
    assert len(winreg.opened) == 2 and winreg.deleted == ["DeskCat", "DeskCat"]
    assert len(winreg.handles) == 2 and winreg.left_open() == 0


def test_no_value_is_off_already_and_nothing_is_deleted(winreg):
    del winreg.run["DeskCat"]
    winreg.run.update(OTHERS)
    assert startup.stop_at_login() is True
    assert winreg.run == OTHERS
    assert len(winreg.handles) == 1 and winreg.left_open() == 0


def test_no_key_is_off_already_and_no_key_is_made(winreg):
    winreg.keys.clear()
    assert startup.stop_at_login() is True
    assert winreg.keys == {} and winreg.created == []
    assert len(winreg.opened) == 1 and winreg.deleted == [] and winreg.handles == []


@pytest.mark.parametrize("error", ERRORS)
def test_a_refusal_from_opening_the_key_is_a_no_and_the_value_stays(winreg, error):
    winreg.open_error = error
    assert startup.stop_at_login() is False
    assert winreg.run == {"DeskCat": (COMMAND, REG_SZ)}
    assert len(winreg.opened) == 1 and winreg.deleted == [] and winreg.handles == []


@pytest.mark.parametrize("error", ERRORS)
def test_a_refusal_from_the_delete_is_a_no_the_value_stays_and_the_key_is_closed(winreg, error):
    winreg.delete_error = error
    assert startup.stop_at_login() is False
    assert winreg.run == {"DeskCat": (COMMAND, REG_SZ)}
    assert winreg.deleted == ["DeskCat"]
    assert len(winreg.handles) == 1 and winreg.left_open() == 0


def test_a_refusal_to_switch_off_is_not_remembered(winreg):
    winreg.delete_error = PermissionError(5, "Access is denied")
    assert startup.stop_at_login() is False
    assert startup.starts_at_login() is True
    winreg.delete_error = None
    assert startup.stop_at_login() is True
    assert startup.starts_at_login() is False
    assert winreg.left_open() == 0


def test_no_winreg_at_all_cannot_be_switched_off(monkeypatch):
    monkeypatch.setitem(sys.modules, "winreg", None)  # the import fails, as on this Mac
    assert startup.stop_at_login() is False


NO_COMMAND = "/Users/me/cat_companion"  # not a whole Windows path: a Mac's


def switch_in(monkeypatch, folder=FOLDER):
    """The switch of a cat that lives in this folder."""
    monkeypatch.setattr(startup, "_own_folder", lambda: pathlib.PureWindowsPath(folder))
    return startup.LoginSwitch()


def test_the_switch_says_what_the_registry_says_on_every_call_and_keeps_nothing(winreg, monkeypatch):
    switch = switch_in(monkeypatch)
    assert switch.starts() is True
    del winreg.run["DeskCat"]  # switched off, in Task Manager for one
    assert switch.starts() is False
    winreg.run["DeskCat"] = OLD
    assert switch.starts() is True
    assert winreg.asked == ["DeskCat"] * 3 and winreg.left_open() == 0
    assert vars(switch) == {}


def test_the_switch_set_to_on_writes_the_login_command_and_set_to_off_deletes_it(winreg, monkeypatch):
    switch = switch_in(monkeypatch)
    del winreg.run["DeskCat"]
    assert switch.set(True) is True
    assert startup.login_command() == AT_LOGIN
    assert winreg.written == [("DeskCat", 0, winreg.REG_SZ, AT_LOGIN)] and winreg.deleted == []
    assert winreg.run == {"DeskCat": (AT_LOGIN, REG_SZ)} and switch.starts() is True
    assert switch.set(False) is True
    assert winreg.deleted == ["DeskCat"] and len(winreg.written) == 1
    assert winreg.run == {} and switch.starts() is False
    assert winreg.left_open() == 0


def test_with_no_good_command_set_to_on_writes_nothing_and_opens_no_key(winreg, monkeypatch):
    switch = switch_in(monkeypatch, NO_COMMAND)
    winreg.run["DeskCat"] = OLD
    assert startup.login_command() is None
    assert switch.set(True) is False
    assert winreg.created == [] and winreg.opened == [] and winreg.written == [] and winreg.handles == []
    assert winreg.run == {"DeskCat": OLD}


@pytest.mark.parametrize(
    "starts, folder, available",
    [(True, FOLDER, True), (True, NO_COMMAND, True), (False, FOLDER, True), (False, NO_COMMAND, False)],
)
def test_the_switch_can_be_turned_off_whenever_it_is_on_and_on_only_with_a_good_command(
    winreg, monkeypatch, starts, folder, available
):
    switch = switch_in(monkeypatch, folder)
    if not starts:
        del winreg.run["DeskCat"]
    assert switch.available() is available
    assert winreg.written == [] and winreg.deleted == [] and winreg.left_open() == 0


@pytest.mark.parametrize("error", ERRORS)
@pytest.mark.parametrize(
    "refused, on",
    [("create_error", True), ("set_error", True), ("open_error", False), ("delete_error", False)],
)
def test_a_refusal_from_windows_is_a_no_from_the_switch_both_ways_and_no_error(winreg, monkeypatch, refused, on, error):
    switch = switch_in(monkeypatch)
    winreg.run["DeskCat"] = OLD
    setattr(winreg, refused, error)
    assert switch.set(on) is False
    assert winreg.run == {"DeskCat": OLD} and winreg.left_open() == 0


def test_no_winreg_at_all_is_a_switch_that_stands_at_off_and_cannot_be_set(monkeypatch):
    monkeypatch.setitem(sys.modules, "winreg", None)  # the import fails, as on this Mac
    switch = switch_in(monkeypatch)
    assert switch.starts() is False
    assert switch.set(True) is False
    assert switch.set(False) is False
    assert switch.starts() is False


class NoLoop:
    """In place of the loop, which Start at login never asks: a cat that has
    not started, and that cannot chase, so the menu holds no "Laser dot"."""

    cat = None
    can_chase = False


def unused(*asked):
    raise AssertionError("Start at login asks no name, no end and no time")


def test_the_real_menu_shows_the_tick_the_registry_says_and_a_choice_turns_it_over(winreg, monkeypatch):
    menu = Menu(NoLoop(), unused, unused, switch_in(monkeypatch))
    assert menu.entries[-2] == Entry("login", "Start at login", enabled=True, checked=True)
    menu.choose("login", unused)
    assert menu.entries[-2] == Entry("login", "Start at login", enabled=True, checked=False)
    assert winreg.run == {}
    menu.choose("login", unused)
    assert menu.entries[-2] == Entry("login", "Start at login", enabled=True, checked=True)
    assert winreg.run == {"DeskCat": (AT_LOGIN, REG_SZ)}
    assert winreg.left_open() == 0


def test_in_the_real_menu_a_cat_with_no_good_command_can_be_switched_off_and_then_no_more_on(winreg, monkeypatch):
    menu = Menu(NoLoop(), unused, unused, switch_in(monkeypatch, NO_COMMAND))
    assert menu.entries[-2] == Entry("login", "Start at login", enabled=True, checked=True)
    menu.choose("login", unused)
    assert menu.entries[-2] == Entry("login", "Start at login", enabled=False, checked=False)
    menu.choose("login", unused)  # greyed out: nothing is asked for
    assert winreg.run == {} and winreg.written == [] and winreg.created == []


def test_no_other_test_sees_the_fake_registry():
    assert "winreg" not in sys.modules or sys.platform == "win32"
