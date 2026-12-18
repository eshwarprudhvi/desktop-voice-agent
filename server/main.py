import pyautogui
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.utilities.types import Image
from server.tools.system_info import (
    get_system_info,
    get_cpu_usage,
    get_memory_usage,
    get_disk_usage,
    get_battery_status,
    get_network_status,
    get_uptime,
    get_top_processes,
    get_current_datetime,
)
from server.tools.controls import change_volume, lock_workstation, media_control, press_hotkey
from server.tools.browser import open_website, open_folder
from server.tools.files import open_file
from server.tools.application import open_application, close_application
from server.tools.window_manager import get_open_windows, activate_window
from server.tools.screen import capture_screenshot
from server.tools.keyboard import type_text
from server.tools.mouse import get_mouse_position, click_mouse, scroll_mouse, move_mouse, get_screen_size

# pyautogui's corner fail-safe makes every mouse/keyboard call raise an error
# whenever the cursor rests in a screen corner. This server has no human
# mid-script to trigger it deliberately, so disable it and keep moves in-bounds.
pyautogui.FAILSAFE = False

mcp = MCPServer("System MCP Server")


@mcp.tool()
def system_information() -> dict:
    """Get basic information about the computer."""
    return get_system_info()


@mcp.tool()
def cpu_usage() -> dict:
    """Get current CPU usage and processor information."""
    return get_cpu_usage()


@mcp.tool()
def memory_usage() -> dict:
    """Get current RAM usage and memory information."""
    return get_memory_usage()


@mcp.tool()
def launch_application(app_name: str) -> dict:
    """Open any installed Windows application by name (e.g. notepad, calculator, spotify, word, settings)."""
    return open_application(app_name)


@mcp.tool()
def close_app(app_name: str) -> dict:
    """Close a running application by name (e.g. notepad, chrome, calculator, word). Closes gracefully, so apps may still ask to save changes."""
    return close_application(app_name)


@mcp.tool()
def list_open_windows() -> list:
    """List currently open desktop windows."""
    return get_open_windows()


@mcp.tool()
def switch_window(window_title: str = "") -> dict:
    """Switch to an open window by part of its title or program name (e.g. 'vlc', 'chrome', 'notepad'). Leave window_title empty to flip back to the previous window."""
    return activate_window(window_title)


@mcp.tool()
def take_screenshot() -> Image:
    """Capture the current desktop screen and return the image."""
    return capture_screenshot()


@mcp.tool()
def type_into_active_window(text: str, window_title: str = "") -> dict:
    """Type text into an application. Pass window_title (e.g. 'Notepad') to switch
    to that window first; leave it empty to type into whatever is focused.
    If the app isn't open yet, launch it first with launch_application."""
    return type_text(text, window_title)


@mcp.tool()
def mouse_position() -> dict:
    """Get the current mouse cursor position."""
    return get_mouse_position()


@mcp.tool()
def disk_usage() -> dict:
    """Get used and free space for each disk drive."""
    return get_disk_usage()


@mcp.tool()
def battery_status() -> dict:
    """Get battery percentage and whether the charger is plugged in."""
    return get_battery_status()


@mcp.tool()
def network_status() -> dict:
    """Get active network connections, local IP addresses and data usage."""
    return get_network_status()


@mcp.tool()
def system_uptime() -> dict:
    """Get how long the computer has been running since last boot."""
    return get_uptime()


@mcp.tool()
def top_processes(count: int = 5, sort_by: str = "memory") -> list:
    """List the programs using the most resources. sort_by is 'memory' or 'cpu'."""
    return get_top_processes(count, sort_by)


@mcp.tool()
def current_datetime() -> dict:
    """Get the current local date, time and day of the week."""
    return get_current_datetime()


@mcp.tool()
def volume_control(action: str, level: int = 10) -> dict:
    """Control the system volume. action: 'get' (read level and mute state), 'set' (to level percent, 0-100), 'up' or 'down' (by level percent, default 10), 'mute', 'unmute'. Always returns the resulting volume."""
    return change_volume(action, level)


@mcp.tool()
def lock_screen() -> dict:
    """Lock the computer screen."""
    return lock_workstation()


@mcp.tool()
def open_website_or_search(target: str) -> dict:
    """Open a website (e.g. youtube.com) or web-search the given words in the default browser."""
    return open_website(target)


@mcp.tool()
def open_folder_in_explorer(folder_name: str) -> dict:
    """Open an approved folder (downloads, documents, desktop, pictures, music, videos, project) in File Explorer."""
    return open_folder(folder_name)


@mcp.tool()
def open_file_or_video(query: str = "", app: str = "") -> dict:
    """Find a video, music or document by name in Videos, Downloads, Desktop, Documents, Music or Pictures and open it. query is words from the file name; leave it empty or say 'latest' to open the most recent video. app optionally names the program to open it with (e.g. 'vlc'); leave empty for the default app. Use this instead of launch_application when the user wants to play or open a specific file."""
    return open_file(query, app)


@mcp.tool()
def media_playback(action: str) -> dict:
    """Control media playback. action is 'play_pause', 'next', 'previous' or 'stop'."""
    return media_control(action)


@mcp.tool()
def press_keyboard_shortcut(keys: str) -> dict:
    """Press an approved shortcut such as 'ctrl+c', 'ctrl+v', 'ctrl+t', 'alt+tab', 'enter' or 'escape'."""
    return press_hotkey(keys)


@mcp.tool()
def click_mouse_button(x: int | None = None, y: int | None = None, button: str = "left", double: bool = False) -> dict:
    """Click the mouse at screen coordinates x,y (or at the current cursor if omitted). button is left, right or middle."""
    return click_mouse(x, y, button, double)


@mcp.tool()
def move_mouse_cursor(x: int | None = None, y: int | None = None, dx: int = 0, dy: int = 0) -> dict:
    """Move the mouse cursor without clicking. Use x and y for an absolute position, or dx and dy for a relative move (negative dx = left, negative dy = up)."""
    return move_mouse(x, y, dx, dy)


@mcp.tool()
def screen_size() -> dict:
    """Get the screen resolution in pixels (needed to pick click coordinates)."""
    return get_screen_size()


@mcp.tool()
def scroll_wheel(direction: str = "down", amount: int = 5, x: int | None = None, y: int | None = None) -> dict:
    """Scroll the window under the mouse cursor. direction: up, down, left, right, top or bottom. amount is in wheel notches (default 5, about 15 lines; use 10-20 for a big scroll). Optionally give x and y to move the cursor over the content first."""
    return scroll_mouse(direction, amount, x, y)


if __name__ == "__main__":
    mcp.run(transport="stdio")
