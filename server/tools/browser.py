"""Open websites and folders."""

import os
import re
import webbrowser
from pathlib import Path
from urllib.parse import quote_plus

from server.config import APPROVED_FOLDERS

_DOMAIN = re.compile(r"^[a-z0-9-]+(\.[a-z0-9-]+)+(/\S*)?$", re.IGNORECASE)


def build_url(target: str) -> str | None:
    """Turn a URL, domain or search words into a safe http(s) URL."""
    target = target.strip()
    if not target:
        return None

    if "://" in target:
        return target if target.lower().startswith(("http://", "https://")) else None

    if _DOMAIN.match(target):
        return "https://" + target

    if re.match(r"^[a-z]+:", target, re.IGNORECASE) and " " not in target:
        return None  # javascript:, file:, etc.

    return "https://www.google.com/search?q=" + quote_plus(target)


def open_website(target: str) -> dict:
    """Open a website, or web-search the given words, in the default browser."""
    url = build_url(target)
    if url is None:
        return {"success": False, "message": "Only http and https links are allowed."}

    webbrowser.open(url)
    return {"success": True, "opened": url}


def open_folder(name: str) -> dict:
    """Open an approved folder in File Explorer."""
    key = name.strip().lower()
    raw = APPROVED_FOLDERS.get(key)
    if raw is None:
        return {
            "success": False,
            "message": f"'{name}' is not an approved folder.",
            "approved_folders": sorted(APPROVED_FOLDERS),
        }

    path = Path(raw).expanduser().resolve()
    if not path.is_dir():
        return {"success": False, "message": f"Folder not found: {path}"}

    os.startfile(path)
    return {"success": True, "opened": str(path)}
