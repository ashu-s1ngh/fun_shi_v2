import ctypes
import sys
import types

import pytest

from deskcat.windows import fullscreen

FAILED = -2147467259  # E_FAIL (0x80004005) as the signed number ctypes hands back


class Shell32:
    """Fills the caller's number the way Windows does: one int, by reference."""

    def __init__(self, state=5):
        self.state = state
        self.asked = 0
        self.answer = 0
        self.error = None

    def SHQueryUserNotificationState(self, pointer):
        self.asked += 1
        if self.error is not None:
            raise self.error
        assert isinstance(pointer._obj, ctypes.c_int)
        number = ctypes.c_int(self.state)
        ctypes.memmove(ctypes.addressof(pointer._obj), ctypes.addressof(number), ctypes.sizeof(number))
        return self.answer


@pytest.fixture
def shell32(monkeypatch):
    """A fake Windows in place of ctypes.windll, which a Mac does not have."""
    shell32 = Shell32()
    monkeypatch.setattr(ctypes, "windll", types.SimpleNamespace(shell32=shell32), raising=False)
    return shell32


# 1 to 7 are the states Windows has; the others are numbers it should never give.
@pytest.mark.parametrize("state", [1, 2, 3, 4, 5, 6, 7, 0, 8, -1])
def test_full_screen_is_busy_direct3d_and_presentation_and_nothing_else(shell32, state):
    shell32.state = state
    assert fullscreen.app_is_full_screen() is (state in (2, 3, 4))
    assert shell32.asked == 1


def test_the_states_have_names():
    assert (fullscreen._BUSY, fullscreen._DIRECT3D_FULL_SCREEN, fullscreen._PRESENTATION_MODE) == (2, 3, 4)
    assert fullscreen._FULL_SCREEN == {2, 3, 4}


@pytest.mark.parametrize("answer", [FAILED, 1])
def test_a_call_that_says_it_failed_is_not_full_screen_whatever_number_it_left(shell32, answer):
    shell32.state, shell32.answer = 2, answer
    assert fullscreen.app_is_full_screen() is False
    assert shell32.asked == 1


def test_a_call_that_worked_and_filled_nothing_in_is_not_full_screen(shell32, monkeypatch):
    monkeypatch.setattr(shell32, "SHQueryUserNotificationState", lambda pointer: 0)
    assert fullscreen.app_is_full_screen() is False


NO_SHELL32 = types.SimpleNamespace()
NO_SUCH_CALL = types.SimpleNamespace(shell32=types.SimpleNamespace())


@pytest.mark.parametrize("windows", [None, NO_SHELL32, NO_SUCH_CALL])
def test_no_windll_no_shell32_or_no_such_call_is_not_full_screen(monkeypatch, windows):
    if windows is None:
        monkeypatch.delattr(ctypes, "windll", raising=False)  # as on this Mac
        assert not hasattr(ctypes, "windll")
    else:
        monkeypatch.setattr(ctypes, "windll", windows, raising=False)
    assert fullscreen.app_is_full_screen() is False


@pytest.mark.parametrize("error", [OSError("exception: access violation"), FileNotFoundError("no shell32.dll")])
def test_a_call_that_raises_an_os_error_is_not_full_screen(shell32, error):
    shell32.state, shell32.error = 2, error
    assert fullscreen.app_is_full_screen() is False
    assert shell32.asked == 1


def test_windows_is_asked_again_on_every_call_and_nothing_is_remembered(shell32):
    answers = []
    for state in (2, 5, 3, 3, 1, 4):
        shell32.state = state
        answers.append(fullscreen.app_is_full_screen())
    assert answers == [True, False, True, True, False, True]
    assert shell32.asked == 6
    # A failure is not remembered either: the next call that works is believed.
    shell32.error = OSError("once")
    assert fullscreen.app_is_full_screen() is False
    shell32.error = None
    assert fullscreen.app_is_full_screen() is True


@pytest.mark.parametrize("state", [1, 2, 3, 4, 5, 6, 7, 0, 8, -1])
def test_locked_is_not_present_and_nothing_else(shell32, state):
    shell32.state = state
    assert fullscreen.screen_is_locked() is (state == 1)
    assert shell32.asked == 1  # the two questions share the asking, and each asks once
    assert fullscreen._NOT_PRESENT == 1


@pytest.mark.parametrize("state", [1, 2, 3, 4, 5, 6, 7, 0, 8, -1])
def test_no_state_is_both_locked_and_full_screen(shell32, state):
    shell32.state = state
    assert not (fullscreen.screen_is_locked() and fullscreen.app_is_full_screen())
    assert fullscreen._NOT_PRESENT not in fullscreen._FULL_SCREEN


@pytest.mark.parametrize("answer", [FAILED, 1])
def test_a_call_that_says_it_failed_is_not_locked_whatever_number_it_left(shell32, answer):
    shell32.state, shell32.answer = 1, answer
    assert fullscreen.screen_is_locked() is False
    assert shell32.asked == 1


def test_a_call_that_worked_and_filled_nothing_in_is_not_locked(shell32, monkeypatch):
    monkeypatch.setattr(shell32, "SHQueryUserNotificationState", lambda pointer: 0)
    assert fullscreen.screen_is_locked() is False


@pytest.mark.parametrize("windows", [None, NO_SHELL32, NO_SUCH_CALL])
def test_no_windll_no_shell32_or_no_such_call_is_not_locked(monkeypatch, windows):
    if windows is None:
        monkeypatch.delattr(ctypes, "windll", raising=False)  # as on this Mac
        assert not hasattr(ctypes, "windll")
    else:
        monkeypatch.setattr(ctypes, "windll", windows, raising=False)
    assert fullscreen.screen_is_locked() is False


@pytest.mark.parametrize("error", [OSError("exception: access violation"), FileNotFoundError("no shell32.dll")])
def test_a_call_that_raises_an_os_error_is_not_locked(shell32, error):
    shell32.state, shell32.error = 1, error
    assert fullscreen.screen_is_locked() is False
    assert shell32.asked == 1


def test_locked_is_asked_again_on_every_call_and_nothing_is_remembered(shell32):
    answers = []
    for state in (1, 5, 1, 1, 2, 1):
        shell32.state = state
        answers.append(fullscreen.screen_is_locked())
    assert answers == [True, False, True, True, False, True]
    assert shell32.asked == 6
    # Not between the two questions either: each asks for itself.
    assert fullscreen.app_is_full_screen() is False and shell32.asked == 7
    # A failure is not remembered: the next call that works is believed.
    shell32.error = OSError("once")
    assert fullscreen.screen_is_locked() is False
    shell32.error = None
    assert fullscreen.screen_is_locked() is True


def test_no_other_test_sees_the_fake_windows():
    assert not hasattr(ctypes, "windll") or sys.platform == "win32"
