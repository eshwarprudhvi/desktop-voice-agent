AUTO_APPROVED_TOOLS = {
    "system_information",
    "cpu_usage",
    "memory_usage",
    "list_open_windows",
    "mouse_position",
    "switch_window",
    "launch_application",
    "close_app",
    "disk_usage",
    "battery_status",
    "network_status",
    "system_uptime",
    "top_processes",
    "current_datetime",
    "volume_control",
    "type_into_active_window",
    "open_website_or_search",
    "open_folder_in_explorer",
    "open_file_or_video",
    "media_playback",
    "press_keyboard_shortcut",
    "click_mouse_button",
    "scroll_wheel",
    "move_mouse_cursor",
    "screen_size",
}

EXPLICIT_REQUEST_TOOLS = {
    "take_screenshot",
}

CONFIRMATION_REQUIRED_TOOLS = {
    "lock_screen",
}

ALLOWED_TOOLS = (
    AUTO_APPROVED_TOOLS
    | EXPLICIT_REQUEST_TOOLS
    | CONFIRMATION_REQUIRED_TOOLS
)


def check_permission(
    tool_name: str,
    arguments: dict,
    user_input: str,
) -> tuple[bool, str]:
    """Check whether a tool call is permitted."""
    if tool_name in AUTO_APPROVED_TOOLS:
        return True, "Auto-approved."

    if tool_name in EXPLICIT_REQUEST_TOOLS:
        if "screenshot" not in user_input.lower() and "screen" not in user_input.lower():
            return False, "Screenshot was not explicitly requested by the user."
        return True, "Explicitly requested by the user."

    if tool_name in CONFIRMATION_REQUIRED_TOOLS:
        print(f"\nAction requested: {tool_name}")
        print(f"Arguments: {arguments}")
        approval = input("Approve this action? (yes/no): ").strip().lower()
        if approval in {"yes", "y"}:
            return True, "Approved by user."
        return False, "User declined the action. Nothing was executed."

    return False, f"Tool '{tool_name}' is not permitted."
