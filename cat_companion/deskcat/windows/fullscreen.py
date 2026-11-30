"""Two things asked of Windows itself, with the one number it has for both:
whether an app has the whole screen (a video, a game or a presentation is no
place for a cat), and whether the screen is locked (nobody is there to see
one).

Only the questions are here. The app hides the cat for the first; nothing
acts on the second yet. None of this has run on a Windows PC yet.
"""

import ctypes

# What SHQueryUserNotificationState (shell32) answers with. Microsoft Learn,
# "QUERY_USER_NOTIFICATION_STATE (shellapi.h)", read on 2026-11-30:
#   1 not present: a screen saver is displayed, the machine is locked, or a
#     nonactive Fast User Switching session is in progress
#   2 busy: a full-screen application is running or Presentation Settings are applied
#   3 a full-screen Direct3D application
#   4 presentation mode
#   5 accepts notifications
#   6 quiet time
#   7 a Windows Store app
_NOT_PRESENT = 1
_BUSY = 2
_DIRECT3D_FULL_SCREEN = 3
_PRESENTATION_MODE = 4

# Full screen for the cat: the spec's "video, games, presentations".
_FULL_SCREEN = frozenset({_BUSY, _DIRECT3D_FULL_SCREEN, _PRESENTATION_MODE})

_WORKED = 0  # the call's own result when the state was filled in


def _state():
    """The number Windows gives right now, or None when it cannot be asked or
    says the call failed. Asked on every call and nothing is remembered, so
    the answers follow the screen. Never raises: both questions run inside
    the callbacks Tk calls."""
    state = ctypes.c_int()
    try:
        result = ctypes.windll.shell32.SHQueryUserNotificationState(ctypes.byref(state))
    except (OSError, AttributeError):
        # No windll (not Windows), no shell32, no such call in it, or the call itself broke.
        return None
    # Checked and not left to the state: after a failed call the number in it means nothing.
    if result != _WORKED:
        return None
    return state.value


def app_is_full_screen():
    """True while Windows says an app has the whole screen.

    False when Windows cannot be asked or says the call failed: a cat that
    cannot tell stays on screen. Never raises.
    """
    return _state() in _FULL_SCREEN


def screen_is_locked():
    """True while Windows says nobody is at the screen: it is locked, a screen
    saver is on it, or another user has it. A question of its own beside
    app_is_full_screen(): no state is both.

    False when Windows cannot be asked or says the call failed: a cat that
    cannot tell goes on as if it were seen. Never raises.
    """
    return _state() == _NOT_PRESENT
