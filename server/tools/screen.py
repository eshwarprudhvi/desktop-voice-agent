import io

import pyautogui
from mcp.server.mcpserver.utilities.types import Image


def capture_screenshot() -> Image:
    """Capture the current desktop and return it as an image."""

    screenshot = pyautogui.screenshot()

    buffer = io.BytesIO()
    screenshot.save(buffer, format="PNG")

    return Image(
        data=buffer.getvalue(),
        format="png"
    )
