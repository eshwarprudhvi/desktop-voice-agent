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


def activate_window(window_title: str) -> dict:
    """Activate an existing window using its title."""

    windows = gw.getWindowsWithTitle(window_title)

    if not windows:
        return {
            "success": False,
            "message": f"No window found matching '{window_title}'."
        }

    window = windows[0]

    try:
        if window.isMinimized:
            window.restore()

        window.activate()

        return {
            "success": True,
            "message": f"Activated window: {window.title}"
        }

    except Exception as error:
        return {
            "success": False,
            "message": str(error)
        }
