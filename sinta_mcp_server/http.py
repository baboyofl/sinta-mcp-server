"""Lapisan HTTP bersama: klien tunggal, retry/backoff, rate limit, cache TTL, batas ukuran."""
import asyncio
import random
import time
from collections import OrderedDict
from collections.abc import Awaitable, Callable
from typing import Any

import httpx

from . import __version__
from .config import Config, settings
from .errors import (
    InvalidInput,
    NotFound,
    SintaError,
    UpstreamRejected,
    UpstreamUnavailable,
)
from .urlguard import ensure_sinta

USER_AGENT = f"sinta-mcp-server/{__version__} (+https://github.com/lightnet19/sinta-mcp-server)"

Sleep = Callable[[float], Awaitable[None]]


class TTLCache:
    """Cache memori sederhana: TTL + batas entri (buang yang terlama)."""

    def __init__(self, ttl: float, maxsize: int, clock: Callable[[], float] = time.monotonic) -> None:
        self._ttl = ttl
        self._maxsize = maxsize
        self._clock = clock
        self._data: OrderedDict[str, tuple[float, str]] = OrderedDict()

    def get(self, key: str) -> str | None:
        item = self._data.get(key)
        if item is None:
            return None
        expires, value = item
        if self._clock() >= expires:
            del self._data[key]
            return None
        self._data.move_to_end(key)
        return value

    def set(self, key: str, value: str) -> None:
        if self._ttl <= 0 or self._maxsize <= 0:
            return
        self._data[key] = (self._clock() + self._ttl, value)
        self._data.move_to_end(key)
        while len(self._data) > self._maxsize:
            self._data.popitem(last=False)

    def clear(self) -> None:
        self._data.clear()

    def __len__(self) -> int:
        return len(self._data)


class _Retryable(Exception):
    def __init__(self, reason: str, status: int | None = None, retry_after: float | None = None) -> None:
        super().__init__(reason)
        self.reason = reason
        self.status = status
        self.retry_after = retry_after


async def _check_request(request: httpx.Request) -> None:
    # Dipanggil untuk setiap request termasuk redirect: redirect ke host lain ditolak.
    ensure_sinta(str(request.url))


def _parse_retry_after(value: str | None, cap: float) -> float | None:
    if not value:
        return None
    try:
        return min(max(float(value), 0.0), cap)
    except ValueError:
        return None


class SintaClient:
    def __init__(
        self,
        cfg: Config,
        *,
        sleep: Sleep = asyncio.sleep,
        clock: Callable[[], float] = time.monotonic,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.cfg = cfg
        self._sleep = sleep
        self._clock = clock
        self._transport = transport
        self.cache = TTLCache(cfg.cache_ttl, cfg.cache_size, clock)
        self._client: httpx.AsyncClient | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._sem: asyncio.Semaphore | None = None
        self._rate_lock: asyncio.Lock | None = None
        self._last_request = float("-inf")

    def _ensure_client(self) -> httpx.AsyncClient:
        loop = asyncio.get_running_loop()
        if self._client is None or self._loop is not loop:
            # Primitif asyncio terikat ke event loop; buat ulang bila loop berganti (mis. di tes).
            self._loop = loop
            self._sem = asyncio.Semaphore(self.cfg.concurrency)
            self._rate_lock = asyncio.Lock()
            self._client = httpx.AsyncClient(
                timeout=self.cfg.timeout,
                follow_redirects=True,
                headers={"User-Agent": USER_AGENT},
                event_hooks={"request": [_check_request]},
                transport=self._transport,
            )
        return self._client

    async def aclose(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    async def _throttle(self) -> None:
        assert self._rate_lock is not None
        async with self._rate_lock:
            wait = self._last_request + self.cfg.min_interval - self._clock()
            if wait > 0:
                await self._sleep(wait)
            self._last_request = self._clock()

    async def _once(self, client: httpx.AsyncClient, url: str) -> str:
        try:
            async with client.stream("GET", url) as r:
                status = r.status_code
                if status == 404:
                    raise NotFound("Halaman tidak ditemukan di SINTA (HTTP 404).")
                if status == 429 or status >= 500:
                    raise _Retryable(
                        f"HTTP {status}", status, _parse_retry_after(r.headers.get("retry-after"), self.cfg.max_retry_after)
                    )
                if status >= 400:
                    raise UpstreamRejected(f"SINTA menolak permintaan (HTTP {status}).")
                declared = r.headers.get("content-length")
                if declared and declared.isdigit() and int(declared) > self.cfg.max_bytes:
                    raise UpstreamRejected("Respons SINTA melebihi batas ukuran.")
                body = bytearray()
                async for chunk in r.aiter_bytes():
                    body.extend(chunk)
                    if len(body) > self.cfg.max_bytes:
                        raise UpstreamRejected("Respons SINTA melebihi batas ukuran.")
                return bytes(body).decode(r.encoding or "utf-8", errors="replace")
        except httpx.TransportError as e:
            raise _Retryable(type(e).__name__) from e

    async def get_html(self, url: str, params: dict[str, Any] | None = None, *, use_cache: bool = True) -> str:
        """Ambil HTML halaman SINTA. Semua kegagalan berupa SintaError (ToolError)."""
        final = str(httpx.URL(url, params=params)) if params else url
        ensure_sinta(final)
        if use_cache and (hit := self.cache.get(final)) is not None:
            return hit
        client = self._ensure_client()
        assert self._sem is not None
        last: _Retryable | None = None
        for attempt in range(self.cfg.retries + 1):
            try:
                async with self._sem:
                    await self._throttle()
                    html = await self._once(client, final)
            except _Retryable as e:
                last = e
                if attempt >= self.cfg.retries:
                    break
                delay = e.retry_after
                if delay is None:
                    delay = self.cfg.backoff * (2**attempt) * (1 + random.random() * 0.25)
                await self._sleep(delay)
                continue
            except SintaError:
                raise
            except httpx.HTTPError as e:  # mis. pelanggaran batas redirect
                raise UpstreamUnavailable(f"Gagal menghubungi SINTA: {type(e).__name__}.") from e
            if use_cache:
                self.cache.set(final, html)
            return html
        assert last is not None
        if last.status is not None:
            raise UpstreamUnavailable(
                f"SINTA sedang tidak tersedia atau membatasi permintaan ({last.reason}). Coba lagi nanti."
            )
        raise UpstreamUnavailable(f"Gagal menghubungi SINTA: {last.reason}.")


_default: SintaClient | None = None


def get_client() -> SintaClient:
    global _default
    if _default is None:
        _default = SintaClient(settings)
    return _default


def set_client(client: SintaClient | None) -> None:
    global _default
    _default = client


__all__ = [
    "USER_AGENT", "InvalidInput", "SintaClient", "TTLCache", "get_client", "set_client",
]
