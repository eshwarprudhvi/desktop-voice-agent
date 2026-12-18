"""Application management MCP tools."""

import subprocess
from server.config import APPROVED_APPLICATIONS


def open_application(app_name: str) -> dict:
    """Launch an approved Windows application by name."""
    key = app_name.strip().lower()
    command = APPROVED_APPLICATIONS.get(key)

    if command is None:
        return {
            "status": "error",
            "message": f"Application '{app_name}' is not in the approved list.",
            "approved_applications": sorted(APPROVED_APPLICATIONS.keys()),
        }

    try:
        process = subprocess.Popen(command)
        return {
            "status": "success",
            "application": key,
            "pid": process.pid,
        }
    except FileNotFoundError:
        # Not directly executable (e.g. code.cmd, chrome via App Paths):
        # let the Windows shell resolve it.
        try:
            subprocess.Popen(["cmd", "/c", "start", "", *command])
            return {"status": "success", "application": key}
        except OSError as exc:
            return {
                "status": "error",
                "message": f"Failed to launch '{key}': {exc}",
            }
    except OSError as exc:
        return {
            "status": "error",
            "message": f"Failed to launch '{key}': {exc}",
        }
