"""System control tools (volume, screen lock)."""

import ctypes

import pyautogui

def _endpoint():
    """Return the speaker volume interface (COM needs per-thread init)."""
    import comtypes
    from pycaw.pycaw import AudioUtilities

    comtypes.CoInitialize()
    return AudioUtilities.GetSpeakers().EndpointVolume


def _state(volume) -> dict:
    return {
        "volume_percent": round(volume.GetMasterVolumeLevelScalar() * 100),
        "muted": bool(volume.GetMute()),
    }


def change_volume(action: str, level: int = 10) -> dict:
    """Get, set, raise, lower or mute the system volume (exact percentages)."""

    action = action.strip().lower()
    if action not in {"get", "set", "up", "down", "mute", "unmute"}:
        return {
            "success": False,
            "message": "Action must be get, set, up, down, mute or unmute.",
        }

    try:
        volume = _endpoint()
        current = round(volume.GetMasterVolumeLevelScalar() * 100)
        level = max(0, min(int(level), 100))

        if action == "set":
            volume.SetMasterVolumeLevelScalar(level / 100, None)
            volume.SetMute(0, None)
        elif action == "up":
            volume.SetMasterVolumeLevelScalar(min(current + level, 100) / 100, None)
            volume.SetMute(0, None)
        elif action == "down":
            volume.SetMasterVolumeLevelScalar(max(current - level, 0) / 100, None)
        elif action == "mute":
            volume.SetMute(1, None)
        elif action == "unmute":
            volume.SetMute(0, None)

        return {"success": True, "action": action, **_state(volume)}
    except Exception as error:
        return {"success": False, "message": f"Volume control failed: {error}"}


def lock_workstation() -> dict:
    """Lock the Windows session."""

    if not ctypes.windll.user32.LockWorkStation():
        return {"success": False, "message": "Failed to lock the screen."}
    return {"success": True, "message": "Screen locked."}


_MEDIA_KEYS = {
    "play_pause": "playpause",
    "next": "nexttrack",
    "previous": "prevtrack",
    "stop": "stop",
}


def media_control(action: str) -> dict:
    """Send a media key: play_pause, next, previous or stop."""

    action = action.strip().lower().replace(" ", "_")
    if action not in _MEDIA_KEYS:
        return {
            "success": False,
            "message": f"Action must be one of {sorted(_MEDIA_KEYS)}.",
        }

    pyautogui.press(_MEDIA_KEYS[action])
    return {"success": True, "action": action}


def press_hotkey(keys: str) -> dict:
    """Press an allow-listed keyboard shortcut such as ctrl+c."""
    from server.config import ALLOWED_HOTKEYS

    combo = keys.strip().lower().replace(" ", "")
    combo = combo.replace("control", "ctrl").replace("windows", "win")
    if combo not in ALLOWED_HOTKEYS:
        return {
            "success": False,
            "message": f"Hotkey '{keys}' is not allowed.",
            "allowed_hotkeys": sorted(ALLOWED_HOTKEYS),
        }

    pyautogui.hotkey(*combo.split("+"))
    return {"success": True, "pressed": combo}
