import time

import pyautogui

from server.tools.window_manager import activate_window


def type_text(text: str, window_title: str = "") -> dict:
    """Type text into the focused app, optionally focusing a window first."""

    if not text or len(text) > 1000:
        return {
            "success": False,
            "message": "Text must contain between 1 and 1000 characters."
        }

    try:
        if window_title and window_title.strip():
            result = activate_window(window_title.strip())
            if not result.get("success"):
                return {
                    "success": False,
                    "message": f"Could not focus '{window_title}': {result.get('message')}",
                }
            time.sleep(0.6)  # let the window take focus

        pyautogui.write(text, interval=0.03)

        return {
            "success": True,
            "message": "Text typed successfully."
        }

    except Exception as error:
        return {
            "success": False,
            "message": str(error)
        }
