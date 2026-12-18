"""Find a file in the approved folders and open it (optionally in a chosen app)."""

import os
import re
import shutil
import subprocess
import winreg
from pathlib import Path

from server.config import APPROVED_FOLDERS

# Folders searched for files (the project folder is excluded)
SEARCH_FOLDERS = ["videos", "downloads", "desktop", "documents", "music", "pictures"]
MAX_DEPTH = 4
MAX_FILES_SCANNED = 30000

MEDIA_EXTENSIONS = {
    ".mp4", ".mkv", ".avi", ".mov", ".webm", ".wmv", ".flv", ".m4v", ".mpg", ".mpeg",
    ".mp3", ".wav", ".flac", ".m4a", ".aac", ".ogg",
}

# Never open anything that can run code
BLOCKED_EXTENSIONS = {
    ".exe", ".bat", ".cmd", ".com", ".msi", ".ps1", ".vbs", ".vbe", ".js", ".jse",
    ".wsf", ".scr", ".lnk", ".reg", ".dll", ".jar", ".hta", ".cpl", ".msc",
}

LATEST_WORDS = {"", "latest", "recent", "newest", "last", "any", "video", "movie"}


def _words(text: str) -> list[str]:
    return [w for w in re.split(r"[^a-z0-9]+", text.lower()) if w]


def _scan(root: Path) -> list[Path]:
    """Collect files under root, limited in depth and count."""
    files: list[Path] = []
    stack = [(root, 0)]
    while stack and len(files) < MAX_FILES_SCANNED:
        folder, depth = stack.pop()
        try:
            with os.scandir(folder) as entries:
                for entry in entries:
                    if entry.is_file(follow_symlinks=False):
                        files.append(Path(entry.path))
                    elif depth < MAX_DEPTH and not entry.name.startswith("."):
                        stack.append((Path(entry.path), depth + 1))
        except OSError:
            continue
    return files


def find_executable(app: str) -> str | None:
    """Locate an application's .exe from its name (PATH, App Paths, Program Files)."""
    name = app.strip().lower().removesuffix(".exe")
    if not name:
        return None

    found = shutil.which(name)
    if found:
        return found

    for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        try:
            with winreg.OpenKey(
                hive,
                rf"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\{name}.exe",
            ) as key:
                path = winreg.QueryValue(key, None)
                if path and Path(path.strip('"')).is_file():
                    return path.strip('"')
        except OSError:
            continue

    for base in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)")):
        if not base:
            continue
        for candidate in Path(base).glob(f"*/{name}.exe"):
            return str(candidate)
        for candidate in Path(base).glob(f"*/*/{name}.exe"):
            return str(candidate)
    return None


def open_file(query: str = "", app: str = "") -> dict:
    """Find a file by name words in the user's folders and open it."""
    words = _words(query)
    latest_mode = (not words) or set(words) <= LATEST_WORDS

    candidates: list[Path] = []
    for key in SEARCH_FOLDERS:
        raw = APPROVED_FOLDERS.get(key)
        root = Path(raw).expanduser() if raw else None
        if root and root.is_dir():
            candidates.extend(_scan(root))

    candidates = [f for f in candidates if f.suffix.lower() not in BLOCKED_EXTENSIONS]

    if latest_mode:
        matches = [f for f in candidates if f.suffix.lower() in MEDIA_EXTENSIONS]
        matches.sort(key=lambda f: f.stat().st_mtime, reverse=True)
    else:
        matches = [
            f for f in candidates
            if all(w in " ".join(_words(f.stem)) for w in words)
        ]
        # Prefer media files, then the most recently modified
        matches.sort(
            key=lambda f: (f.suffix.lower() not in MEDIA_EXTENSIONS, -f.stat().st_mtime)
        )

    if not matches:
        return {
            "success": False,
            "message": f"No file matching '{query}' found in Videos, Downloads, "
                       "Desktop, Documents, Music or Pictures.",
        }

    target = matches[0]
    try:
        if app.strip():
            exe = find_executable(app)
            if exe is None:
                return {"success": False, "message": f"Could not find an installed program named '{app}'."}
            subprocess.Popen([exe, str(target)])
            opened_with = Path(exe).stem
        else:
            os.startfile(target)
            opened_with = "default app"
    except OSError as error:
        return {"success": False, "message": f"Failed to open '{target.name}': {error}"}

    result = {"success": True, "opened": target.name, "folder": str(target.parent), "opened_with": opened_with}
    others = [f.name for f in matches[1:4]]
    if others:
        result["other_matches"] = others
    return result
