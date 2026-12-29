"""What can be played: files in user_files, and YouTube links."""
from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import parse_qs, urlparse

VIDEO_DIR = Path(__file__).parent / "user_files"
VIDEO_TYPES = {".mp4", ".webm", ".mov", ".mkv", ".m4v"}
_ID = re.compile(r"[\w-]{11}")


def video_files() -> list[Path]:
    VIDEO_DIR.mkdir(exist_ok=True)
    return sorted(
        p
        for p in VIDEO_DIR.iterdir()
        if p.suffix.lower() in VIDEO_TYPES and not p.name.startswith(".")
    )


def youtube_id(url: str) -> str | None:
    """The video id in a YouTube link, or None if it isn't one."""
    url = url.strip()
    parts = urlparse(url if "://" in url else f"https://{url}")
    host = (parts.hostname or "").removeprefix("www.").removeprefix("m.")
    path = parts.path.strip("/").split("/")
    if host == "youtu.be":
        found = path[0]
    elif host in ("youtube.com", "youtube-nocookie.com"):
        if path[0] in ("shorts", "embed", "live") and len(path) > 1:
            found = path[1]
        else:
            found = parse_qs(parts.query).get("v", [""])[0]
    else:
        return None
    return found if _ID.fullmatch(found) else None


def is_short(url: str) -> bool:
    return "/shorts/" in url


def choices(config: dict) -> list[str]:
    """Every playable item: a file name or a YouTube link."""
    links = [u for u in config.get("youtube_urls", []) if youtube_id(u)]
    return [p.name for p in video_files()] + links
