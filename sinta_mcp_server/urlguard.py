"""Penjaga URL: hanya host SINTA yang boleh diakses (anti-SSRF)."""
from urllib.parse import urljoin, urlparse

from .config import ALLOWED_HOST, BASE
from .errors import InvalidInput


def is_sinta_url(url: str) -> bool:
    try:
        parsed = urlparse(url)
        return parsed.scheme == "https" and parsed.hostname == ALLOWED_HOST
    except ValueError:
        return False


def ensure_sinta(url: str) -> None:
    if not is_sinta_url(url):
        raise InvalidInput(
            f"Hanya URL https://{ALLOWED_HOST} atau path relatif (diawali '/') yang diizinkan."
        )


def resolve_sinta_url(url_or_path: str) -> str:
    """Ubah path relatif menjadi URL SINTA lengkap; tolak host lain."""
    value = url_or_path.strip()
    if value.startswith("/") and not value.startswith("//"):
        value = f"{BASE}{value}"
    ensure_sinta(value)
    return value


def safe_link(href: str) -> str | None:
    """URL absolut SINTA dari href, atau None bila mengarah ke luar SINTA."""
    if not href:
        return None
    url = urljoin(f"{BASE}/", href)
    return url if is_sinta_url(url) else None
