"""System control tools (volume, screen lock)."""

import ctypes

import pyautogui

_VOLUME_KEYS = {
    "up": "volumeup",
    "down": "volumedown",
    "mute": "volumemute",
}


def change_volume(action: str, steps: int = 5) -> dict:
    """Raise, lower or toggle mute on the system volume (each step is ~2%)."""

    action = action.strip().lower()
    if action not in _VOLUME_KEYS:
        return {
            "success": False,
            "message": "Action must be 'up', 'down' or 'mute'.",
        }

    steps = 1 if action == "mute" else max(1, min(int(steps), 25))
    pyautogui.press(_VOLUME_KEYS[action], presses=steps)
    return {"success": True, "action": action, "steps": steps}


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
