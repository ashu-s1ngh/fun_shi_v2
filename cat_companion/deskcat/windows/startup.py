"""Windows starting the cat when the user logs in: the question whether it
does, the two hands that set the switch to on and to off, the command that is
written, and the switch for the menu that is made of these four.

Windows is told through one text value named DeskCat under the user's own Run
key in the registry, holding the command to run. It is for this user only,
needs no administrator rights, and Windows lists it under Task Manager's
"Startup apps".

On is the value written, off is the value deleted. The question, the
switching on, the switching off and the command's text are here; the script
the command names is start_cat.pyw in the cat's folder. LoginSwitch, at the
end, calls the four: it is the switch the menu takes (deskcat/menu.py).
The app (app.py) makes one and hands it to the menu. None of this has run on
a Windows PC yet.
"""

from pathlib import Path, PureWindowsPath

# Under HKEY_CURRENT_USER: what Windows runs when this user logs in, one value
# for each program.
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"

# The cat's own value there.
VALUE_NAME = "DeskCat"

# The longest command the Run key is known to take, in characters. From
# memory, not yet seen on a PC.
LONGEST_COMMAND = 260

# The script in the cat's folder that the command at login names. Named with
# its whole path, because Windows does not start a Run command in the cat's
# folder, where "-m deskcat" would have to be.
LOGIN_SCRIPT = "start_cat.pyw"

# The cat's own Python, from its folder: the one without a console, so no
# window opens at login (run_cat.bat would show its own for seconds).
_PYTHON = (".venv", "Scripts", "pythonw.exe")

_QUOTE = '"'  # around each of the command's two paths; a folder holding one would end the quoting early

_RESERVED = 0  # the argument winreg's calls keep for later: "must be zero"

_SPACE = 32  # every character below it is a control character
_DEL = 127  # and so is this one


def starts_at_login():
    """True when the user's Run key holds a value named DeskCat that is text
    and not empty. What the text says is not looked at.

    False when the value or the key is missing, when the value is empty or is
    not text, when Windows refuses, and when this is not Windows: a switch
    that cannot tell stands at off. Asked on every call and nothing is
    remembered, so the answer follows the registry (the user can switch the
    cat off in Task Manager too). Never raises.
    """
    try:
        # Here and not at the top: only Windows has winreg, and this module
        # must load anywhere.
        import winreg
    except ImportError:
        return False
    try:
        # For reading only: the question must not be able to change anything.
        # The with closes the key again, also when the value cannot be asked.
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, _RESERVED, winreg.KEY_READ) as key:
            value, _kind = winreg.QueryValueEx(key, VALUE_NAME)
    except OSError:
        # No such key or no such value (FileNotFoundError), or Windows said no.
        return False
    return isinstance(value, str) and value != ""


def _refuse_a_bad_command(command):
    """ValueError unless the command is text that is not blank, holds no
    control character (no line break, tab, NUL or DEL) and is no longer than
    LONGEST_COMMAND. Windows runs this text at every login, so only what the
    cat built goes in; anything else is a mistake in the cat's own code."""
    if not isinstance(command, str):
        raise ValueError(f"the command to start at login must be text, not {type(command).__name__}")
    if command.strip() == "":
        raise ValueError("the command to start at login is blank")
    if any(ord(character) < _SPACE or ord(character) == _DEL for character in command):
        raise ValueError("the command to start at login holds a control character")
    if len(command) > LONGEST_COMMAND:
        raise ValueError(f"the command to start at login is longer than {LONGEST_COMMAND} characters")


def _own_folder():
    """The cat's own folder: two above this file's, found from the file's own
    place as store.py finds the save file."""
    return Path(__file__).resolve().parent.parent.parent


def login_command(folder=None):
    """The command Windows is to run at login for the cat in this folder (its
    own when none is given): the cat's Python without a console, then the
    login script, both with their whole paths, each in double quote marks,
    one space between. Built as a Windows path, so the same text comes out on
    any system.

    None where no good command can be built, and the switch has nothing to
    write: the folder is not a whole Windows path (no drive or share, or not
    from the root, as on a Mac), it holds a double quote mark, or the
    finished text does not pass the look of start_at_login() (a control
    character, or longer than LONGEST_COMMAND).

    Only the text: nothing on the disk is looked at (not whether the Python
    or the script are there) and Windows is not asked. Never raises for a
    folder that is text or a path.
    """
    if folder is None:
        folder = _own_folder()
    folder = PureWindowsPath(folder)
    # A drive or share and from the root: anything less means another place
    # at every login, since Windows does not start the command in this folder.
    if not folder.is_absolute():
        return None
    if _QUOTE in str(folder):
        return None
    command = f"{_QUOTE}{folder.joinpath(*_PYTHON)}{_QUOTE} {_QUOTE}{folder / LOGIN_SCRIPT}{_QUOTE}"
    try:
        _refuse_a_bad_command(command)
    except ValueError:
        return None
    return command


def start_at_login(command):
    """Sets the switch to on: writes the command, exactly as given, as the
    text value DeskCat under the user's Run key. The key is made for a user
    who has none, and a value that is there already is written over. True
    when it was written.

    False when Windows refuses and when this is not Windows: a switch that
    could not be set stays where it was. Never raises for those, it runs
    inside the callbacks Tk calls.

    The command is looked at first, before Windows is touched at all: a bad
    one (see _refuse_a_bad_command) is a ValueError and nothing is written.
    """
    _refuse_a_bad_command(command)
    try:
        import winreg  # here and not at the top, as in starts_at_login()
    except ImportError:
        return False
    try:
        # The right to set a value and nothing more. The with closes the key
        # again, also when the write is refused.
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, RUN_KEY, _RESERVED, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, VALUE_NAME, _RESERVED, winreg.REG_SZ, command)
    except OSError:
        return False
    return True


def stop_at_login():
    """Sets the switch to off: deletes the value DeskCat from the user's Run
    key and touches nothing else in it. True when the value is not there
    afterwards: it was deleted, it was never there, or the user has no Run
    key at all (none is made). Off is off, however it came about.

    False when Windows refuses and when this is not Windows: a switch that
    could not be set stays where it was. Never raises, it runs inside the
    callbacks Tk calls.
    """
    try:
        import winreg  # here and not at the top, as in starts_at_login()
    except ImportError:
        return False
    try:
        # Opened and not made: switching off must not leave a key that was
        # not there. The right to set a value is the one deleting a value
        # needs, and nothing more is asked for. The with closes the key
        # again, also when the delete is refused.
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, _RESERVED, winreg.KEY_SET_VALUE) as key:
            winreg.DeleteValue(key, VALUE_NAME)
    except FileNotFoundError:
        # No such value or no such key. Before the OSError below, which it
        # is one of.
        return True
    except OSError:
        return False
    return True


class LoginSwitch:
    """The switch the menu takes for "Start at login", made of the four
    functions above.

    It keeps nothing between calls: every question goes to Windows again,
    since the user can switch the cat off in Task Manager too. None of the
    three raises, they run inside the callbacks Tk calls.
    """

    def starts(self):
        """True when the cat starts at login now: starts_at_login()."""
        return starts_at_login()

    def available(self):
        """True when the switch can be turned the way the menu would ask
        next. A cat that starts at login can always be switched off, also
        from a folder that gives no good command now: its value is still in
        the registry and must not be left there for good. A cat that does not
        start needs a good command to be switched on."""
        return starts_at_login() or login_command() is not None

    def set(self, on):
        """Turns the switch on or off. True when it now stands as asked,
        False when it could not be set and stays where it was.

        On writes the command for the cat's own folder. Where that folder
        gives no good command, nothing is written and Windows is not asked:
        start_at_login() would answer None with a ValueError, and no error
        may come out of here.
        """
        if not on:
            return stop_at_login()
        command = login_command()
        if command is None:
            return False
        return start_at_login(command)
