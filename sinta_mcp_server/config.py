"""Konfigurasi runtime. Dapat diubah lewat variabel lingkungan SINTA_MCP_*."""
import os
from dataclasses import dataclass
from urllib.parse import urlparse

DEFAULT_BASE_URL = "https://sinta.kemdiktisaintek.go.id"


def _env_float(name: str, default: float) -> float:
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return default
    try:
        value = float(raw)
    except ValueError as e:
        raise ValueError(f"{name} harus berupa angka, bukan {raw!r}") from e
    if value < 0:
        raise ValueError(f"{name} tidak boleh negatif")
    return value


@dataclass(frozen=True)
class Config:
    base_url: str = DEFAULT_BASE_URL
    timeout: float = 30.0
    retries: int = 3  # percobaan ulang setelah percobaan pertama
    backoff: float = 0.5  # detik; eksponensial + jitter
    max_retry_after: float = 10.0
    min_interval: float = 1.0  # jeda minimal antar-permintaan (detik)
    concurrency: int = 2
    cache_ttl: float = 3600.0  # detik; 0 = cache nonaktif
    cache_size: int = 256
    max_bytes: int = 5_000_000

    @property
    def allowed_host(self) -> str:
        host = urlparse(self.base_url).hostname
        if not host:
            raise ValueError("base_url tidak valid")
        return host

    @classmethod
    def from_env(cls) -> "Config":
        base = os.environ.get("SINTA_MCP_BASE_URL", DEFAULT_BASE_URL).rstrip("/")
        if urlparse(base).scheme != "https":
            raise ValueError("SINTA_MCP_BASE_URL harus berskema https")
        d = cls()
        return cls(
            base_url=base,
            timeout=_env_float("SINTA_MCP_TIMEOUT", d.timeout),
            retries=int(_env_float("SINTA_MCP_RETRIES", d.retries)),
            backoff=_env_float("SINTA_MCP_BACKOFF", d.backoff),
            min_interval=_env_float("SINTA_MCP_MIN_INTERVAL", d.min_interval),
            concurrency=max(1, int(_env_float("SINTA_MCP_CONCURRENCY", d.concurrency))),
            cache_ttl=_env_float("SINTA_MCP_CACHE_TTL", d.cache_ttl),
            cache_size=int(_env_float("SINTA_MCP_CACHE_SIZE", d.cache_size)),
            max_bytes=int(_env_float("SINTA_MCP_MAX_BYTES", d.max_bytes)),
        )


settings = Config.from_env()
BASE = settings.base_url
ALLOWED_HOST = settings.allowed_host
