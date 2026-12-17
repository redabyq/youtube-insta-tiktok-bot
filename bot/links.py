"""Recognize supported video links without accepting lookalike domains."""
from urllib.parse import urlparse

from yt_dlp.extractor.pinterest import PinterestIE


SUPPORTED_HOSTS = (
    "youtube.com", "youtu.be", "tiktok.com", "instagram.com",
    "instagr.am", "pornhub.com", "pornhub.org",
)


def is_pinterest_url(url: str) -> bool:
    try:
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https") or parsed.username or parsed.password:
            return False
        # yt-dlp follows pin.it redirects through its generic extractor.
        if parsed.hostname == "pin.it":
            return bool(parsed.path.strip("/"))
        return PinterestIE.suitable(url)
    except ValueError:
        return False


def is_supported_url(url: str) -> bool:
    try:
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https") or parsed.username or parsed.password:
            return False
        host = (parsed.hostname or "").lower()
        return any(host == domain or host.endswith("." + domain)
                   for domain in SUPPORTED_HOSTS) or is_pinterest_url(url)
    except ValueError:
        return False
