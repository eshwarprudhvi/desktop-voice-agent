"""Application management MCP tools."""

import ctypes
import json
import subprocess
import time
from ctypes import wintypes

import psutil

from server.config import (
    APPROVED_APPLICATIONS,
    CLOSE_ALIASES,
    PROTECTED_PROCESSES,
)

_start_apps_cache: list[dict] | None = None


def _installed_apps() -> list[dict]:
    """Return installed apps (name + AppID) from the Windows Start Menu, cached."""
    global _start_apps_cache
    if _start_apps_cache is not None:
        return _start_apps_cache

    try:
        output = subprocess.run(
            [
                "powershell", "-NoProfile", "-Command",
                "Get-StartApps | ConvertTo-Json -Compress",
            ],
            capture_output=True, text=True, timeout=20,
        ).stdout.strip()
        data = json.loads(output) if output else []
        if isinstance(data, dict):
            data = [data]
        _start_apps_cache = [
            {"name": a["Name"], "app_id": a["AppID"]}
            for a in data
            if a.get("Name") and a.get("AppID")
        ]
    except (OSError, subprocess.SubprocessError, ValueError):
        _start_apps_cache = []

    return _start_apps_cache


def _find_installed_app(name: str) -> tuple[dict | None, list[str]]:
    """Best Start Menu match for name, plus close alternatives if ambiguous."""
    query = name.strip().lower()
    apps = _installed_apps()

    exact = [a for a in apps if a["name"].lower() == query]
    if exact:
        return exact[0], []

    starts = [a for a in apps if a["name"].lower().startswith(query)]
    contains = [a for a in apps if query in a["name"].lower()]
    words = [
        a for a in apps
        if all(w in a["name"].lower() for w in query.split())
    ]

    for group in (starts, contains, words):
        if group:
            group = sorted(group, key=lambda a: len(a["name"]))
            return group[0], [a["name"] for a in group[1:4]]

    return None, []


def open_application(app_name: str) -> dict:
    """Launch an application by name (approved list first, then any installed app)."""
    key = app_name.strip().lower()
    if not key:
        return {"status": "error", "message": "No application name given."}

    command = APPROVED_APPLICATIONS.get(key)

    if command is not None:
        try:
            process = subprocess.Popen(command)
            return {"status": "success", "application": key, "pid": process.pid}
        except FileNotFoundError:
            # Not directly executable (e.g. code.cmd): let the Windows shell resolve it.
            try:
                subprocess.Popen(["cmd", "/c", "start", "", *command])
                return {"status": "success", "application": key}
            except OSError as exc:
                return {"status": "error", "message": f"Failed to launch '{key}': {exc}"}
        except OSError as exc:
            return {"status": "error", "message": f"Failed to launch '{key}': {exc}"}

    # Fallback: any app installed in the Start Menu (classic and Store apps)
    app, alternatives = _find_installed_app(key)
    if app is None:
        return {
            "status": "error",
            "message": f"No installed application matches '{app_name}'.",
        }

    try:
        subprocess.Popen(["explorer.exe", f"shell:AppsFolder\\{app['app_id']}"])
    except OSError as exc:
        return {"status": "error", "message": f"Failed to launch '{app['name']}': {exc}"}

    result = {"status": "success", "application": app["name"]}
    if alternatives:
        result["other_matches"] = alternatives
    return result


_WM_CLOSE = 0x0010
_user32 = ctypes.windll.user32


def _protected_pids() -> set[int]:
    """This server's own process and every ancestor (agent, shell, terminal/IDE)."""
    pids = {0, 4}
    try:
        proc = psutil.Process()
        pids.add(proc.pid)
        pids.update(p.pid for p in proc.parents())
    except psutil.Error:
        pass
    return pids


def _visible_windows() -> list[tuple[int, int, str]]:
    """Return (hwnd, pid, title) for every visible top-level window with a title."""
    found: list[tuple[int, int, str]] = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def callback(hwnd, _lparam):
        if _user32.IsWindowVisible(hwnd):
            length = _user32.GetWindowTextLengthW(hwnd)
            if length:
                buffer = ctypes.create_unicode_buffer(length + 1)
                _user32.GetWindowTextW(hwnd, buffer, length + 1)
                pid = wintypes.DWORD()
                _user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                found.append((hwnd, pid.value, buffer.value))
        return True

    _user32.EnumWindows(callback, 0)
    return found


def close_application(app_name: str) -> dict:
    """Politely close an application's windows (apps may still ask to save)."""
    query = app_name.strip().lower()
    if len(query) < 3:
        return {"status": "error", "message": "Please give a longer application name."}

    prefix = CLOSE_ALIASES.get(query, query)
    if prefix.endswith(".exe"):
        prefix = prefix[:-4]

    protected = _protected_pids()
    if prefix in PROTECTED_PROCESSES:
        return {"status": "error", "message": f"'{app_name}' is protected and won't be closed."}

    # Processes whose name matches
    matched: dict[int, str] = {}
    for proc in psutil.process_iter(["pid", "name"]):
        name = (proc.info["name"] or "").lower().removesuffix(".exe")
        if name in PROTECTED_PROCESSES or proc.info["pid"] in protected:
            continue
        if name == prefix or name.startswith(prefix):
            matched[proc.info["pid"]] = name

    hosts = {
        proc.pid for proc in psutil.process_iter(["name"])
        if (proc.info["name"] or "").lower() == "applicationframehost.exe"
    }

    targets = []
    for hwnd, pid, title in _visible_windows():
        if pid in protected:
            continue
        by_process = pid in matched
        # Store apps (Calculator, Settings...) live inside ApplicationFrameHost
        by_title = pid in hosts and query in title.lower()
        if by_process or by_title:
            targets.append((hwnd, pid, title))

    if not targets:
        return {
            "status": "error",
            "message": f"No open window found for '{app_name}'.",
        }

    for hwnd, _pid, _title in targets:
        _user32.PostMessageW(hwnd, _WM_CLOSE, 0, 0)

    time.sleep(1.5)
    still_open = {hwnd for hwnd, _, _ in _visible_windows()}
    remaining = [title for hwnd, _, title in targets if hwnd in still_open]

    result = {
        "status": "success" if not remaining else "partial",
        "closed_windows": [t for h, _, t in targets if h not in still_open],
    }
    if remaining:
        result["still_open"] = remaining
        result["note"] = (
            "These windows did not close yet; the app may be asking to save "
            "changes or keeps running in the tray."
        )
    return result
