"""Configuration for system-mcp-server."""

APPROVED_APPLICATIONS: dict[str, list[str]] = {
    "notepad": ["notepad.exe"],
    "calculator": ["calc.exe"],
    "paint": ["mspaint.exe"],
    "explorer": ["explorer.exe"],
    "cmd": ["cmd.exe"],
    "powershell": ["powershell.exe"],
    "vscode": ["code"],
    "chrome": ["chrome"],
}

# Folders the assistant may open (name -> path). "~" is the user's home.
APPROVED_FOLDERS: dict[str, str] = {
    "downloads": "~/Downloads",
    "documents": "~/Documents",
    "desktop": "~/Desktop",
    "pictures": "~/Pictures",
    "music": "~/Music",
    "videos": "~/Videos",
    "project": ".",
}

# Hotkeys the assistant may press. Deliberately excludes alt+f4, win+r,
# win+l and anything else that closes, runs or locks things.
ALLOWED_HOTKEYS: set[str] = {
    "ctrl+c", "ctrl+v", "ctrl+x", "ctrl+a", "ctrl+z", "ctrl+y", "ctrl+s",
    "ctrl+f", "ctrl+t", "ctrl+w", "ctrl+tab", "ctrl+shift+t", "ctrl+n",
    "ctrl+l", "ctrl+r", "f5", "f11", "alt+tab", "alt+left", "alt+right",
    "win+d", "win+tab", "enter", "escape", "tab", "space", "backspace",
    "delete", "up", "down", "left", "right", "pageup", "pagedown", "home", "end",
}

# Spoken names -> process-name prefix, for closing apps whose process name
# differs from what people say.
CLOSE_ALIASES: dict[str, str] = {
    "vscode": "code",
    "visual studio code": "code",
    "word": "winword",
    "microsoft word": "winword",
    "powerpoint": "powerpnt",
    "microsoft powerpoint": "powerpnt",
    "excel": "excel",
    "microsoft excel": "excel",
    "edge": "msedge",
    "microsoft edge": "msedge",
    "google chrome": "chrome",
    "file explorer": "explorer",
    "paint": "mspaint",
    "calculator": "calculator",
}

# Processes that must never be closed by the assistant.
PROTECTED_PROCESSES: set[str] = {
    "system", "idle", "registry", "smss", "csrss", "wininit", "winlogon",
    "services", "lsass", "svchost", "dwm", "fontdrvhost", "sihost",
    "taskhostw", "ctfmon", "runtimebroker", "searchhost", "startmenuexperiencehost",
    "shellexperiencehost", "textinputhost", "python", "pythonw", "uv", "claude",
}
