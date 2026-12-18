import time

import pyautogui


def get_mouse_position() -> dict:
    """Get the current mouse cursor position."""

    position = pyautogui.position()

    return {
        "x": position.x,
        "y": position.y
    }


def click_mouse(
    x: int | None = None,
    y: int | None = None,
    button: str = "left",
    double: bool = False,
) -> dict:
    """Click at screen coordinates, or at the current cursor if none given."""

    button = button.strip().lower()
    if button not in {"left", "right", "middle"}:
        return {"success": False, "message": "Button must be left, right or middle."}

    if (x is None) != (y is None):
        return {"success": False, "message": "Provide both x and y, or neither."}

    width, height = pyautogui.size()
    if x is not None and not (0 <= x < width and 0 <= y < height):
        return {
            "success": False,
            "message": f"Position is off-screen. Screen is {width}x{height}.",
        }

    if x is not None:
        # Glide to the target so apps register a hover before the click
        pyautogui.moveTo(x, y, duration=0.25)
        time.sleep(0.1)

    pyautogui.click(clicks=2 if double else 1, button=button, interval=0.1)
    position = pyautogui.position()
    return {"success": True, "clicked_at": {"x": position.x, "y": position.y}}


def scroll_mouse(amount: int) -> dict:
    """Scroll the mouse wheel: positive scrolls up, negative scrolls down."""

    amount = max(-2000, min(int(amount), 2000))
    pyautogui.scroll(amount)
    return {"success": True, "scrolled": amount}


def get_screen_size() -> dict:
    """Return the screen resolution in pixels."""

    width, height = pyautogui.size()
    return {"width": width, "height": height}


def move_mouse(
    x: int | None = None,
    y: int | None = None,
    dx: int = 0,
    dy: int = 0,
) -> dict:
    """Move the cursor to x,y, or by dx,dy pixels relative to where it is."""

    width, height = pyautogui.size()
    if x is not None and y is not None:
        target_x, target_y = x, y
    elif x is None and y is None:
        current = pyautogui.position()
        target_x, target_y = current.x + dx, current.y + dy
    else:
        return {"success": False, "message": "Provide both x and y, or use dx and dy."}

    # Clamp to the screen (a small margin keeps it off the extreme edges)
    target_x = max(5, min(int(target_x), width - 6))
    target_y = max(5, min(int(target_y), height - 6))

    pyautogui.moveTo(target_x, target_y, duration=0.25)
    position = pyautogui.position()
    return {"success": True, "position": {"x": position.x, "y": position.y}}
