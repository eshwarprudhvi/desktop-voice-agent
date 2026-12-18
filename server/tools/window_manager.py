import ctypes
import time
from ctypes import wintypes

import psutil
import pyautogui
import pygetwindow as gw


def get_open_windows() -> list:
    """Retrieve titles of currently open desktop windows."""

    windows = gw.getAllWindows()

    return [
        {
            "title": window.title,
            "is_active": window.isActive,
            "is_minimized": window.isMinimized,
        }
        for window in windows
        if window.title.strip()
    ]


_user32 = ctypes.windll.user32
_SW_RESTORE = 9
_VK_MENU = 0x12
_KEYEVENTF_KEYUP = 0x0002


def _windows() -> list[tuple[int, str, str]]:
    """(hwnd, title, process name) for every visible top-level window with a title."""
    found: list[tuple[int, str, str]] = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def callback(hwnd, _lparam):
        if _user32.IsWindowVisible(hwnd):
            length = _user32.GetWindowTextLengthW(hwnd)
            if length:
                buffer = ctypes.create_unicode_buffer(length + 1)
                _user32.GetWindowTextW(hwnd, buffer, length + 1)
                pid = wintypes.DWORD()
                _user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                try:
                    exe = psutil.Process(pid.value).name().lower().removesuffix(".exe")
                except psutil.Error:
                    exe = ""
                found.append((hwnd, buffer.value, exe))
        return True

    _user32.EnumWindows(callback, 0)
    return found


def _focus(hwnd: int) -> bool:
    """Bring a window to the foreground, working around Windows' focus lock."""
    if _user32.IsIconic(hwnd):
        _user32.ShowWindow(hwnd, _SW_RESTORE)

    # A synthetic Alt press lets this process take the foreground
    _user32.keybd_event(_VK_MENU, 0, 0, 0)
    _user32.keybd_event(_VK_MENU, 0, _KEYEVENTF_KEYUP, 0)
    _user32.SetForegroundWindow(hwnd)

    time.sleep(0.2)
    return _user32.GetForegroundWindow() == hwnd


def activate_window(window_title: str) -> dict:
    """Switch to a window by title or program name (empty = Alt+Tab to previous)."""

    query = window_title.strip().lower()
    if not query:
        pyautogui.hotkey("alt", "tab")
        return {"success": True, "message": "Switched to the previous window."}

    windows = [w for w in _windows() if w[1].strip()]

    by_title = [w for w in windows if query in w[1].lower()]
    by_process = [w for w in windows if query in w[2]]
    matches = by_title or by_process

    if not matches:
        return {
            "success": False,
            "message": f"No window found matching '{window_title}'.",
            "open_windows": [w[1] for w in windows][:15],
        }

    hwnd, title, _exe = matches[0]
    if _focus(hwnd):
        return {"success": True, "message": f"Switched to: {title}"}

    return {
        "success": False,
        "message": f"Found '{title}' but Windows would not give it focus.",
    }
