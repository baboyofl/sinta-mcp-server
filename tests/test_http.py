import httpx
import pytest
import respx

from sinta_mcp_server import http as http_mod
from sinta_mcp_server.config import BASE, Config
from sinta_mcp_server.errors import (
    InvalidInput,
    NotFound,
    UpstreamRejected,
    UpstreamUnavailable,
)
from sinta_mcp_server.http import SintaClient, TTLCache

URL = f"{BASE}/journals/1"


@respx.mock
async def test_retry_then_success(sleeper):
    route = respx.get(URL).mock(side_effect=[httpx.Response(503), httpx.Response(200, text="ok")])
    assert await http_mod.get_client().get_html(URL) == "ok"
    assert route.call_count == 2 and len(sleeper.calls) == 1


@respx.mock
async def test_retry_exhausted(sleeper):
    route = respx.get(URL).mock(return_value=httpx.Response(500))
    with pytest.raises(UpstreamUnavailable, match="500"):
        await http_mod.get_client().get_html(URL)
    assert route.call_count == 4  # 1 + 3 retry
    assert sleeper.calls[0] < sleeper.calls[1] < sleeper.calls[2]  # backoff eksponensial


@respx.mock
async def test_retry_after_honored_and_capped(sleeper):
    respx.get(URL).mock(side_effect=[
        httpx.Response(429, headers={"Retry-After": "2"}),
        httpx.Response(429, headers={"Retry-After": "9999"}),
        httpx.Response(200, text="ok"),
    ])
    await http_mod.get_client().get_html(URL)
    assert sleeper.calls == [2.0, 10.0]


@respx.mock
async def test_transport_error_retried(sleeper):
    respx.get(URL).mock(side_effect=[httpx.ConnectError("x"), httpx.Response(200, text="ok")])
    assert await http_mod.get_client().get_html(URL) == "ok"


@respx.mock
async def test_404_no_retry():
    route = respx.get(URL).mock(return_value=httpx.Response(404))
    with pytest.raises(NotFound):
        await http_mod.get_client().get_html(URL)
    assert route.call_count == 1


@respx.mock
async def test_403_rejected_no_retry():
    route = respx.get(URL).mock(return_value=httpx.Response(403))
    with pytest.raises(UpstreamRejected):
        await http_mod.get_client().get_html(URL)
    assert route.call_count == 1


@respx.mock
async def test_cache_hit_and_bypass():
    route = respx.get(URL).mock(return_value=httpx.Response(200, text="a"))
    c = http_mod.get_client()
    await c.get_html(URL)
    await c.get_html(URL)
    assert route.call_count == 1
    await c.get_html(URL, use_cache=False)
    assert route.call_count == 2


@respx.mock
async def test_errors_not_cached():
    respx.get(URL).mock(side_effect=[httpx.Response(404), httpx.Response(200, text="ok")])
    c = http_mod.get_client()
    with pytest.raises(NotFound):
        await c.get_html(URL)
    assert await c.get_html(URL) == "ok"


@respx.mock
async def test_size_limit():
    c = SintaClient(Config(min_interval=0.0, max_bytes=100))
    respx.get(URL).mock(return_value=httpx.Response(200, text="x" * 500))
    with pytest.raises(UpstreamRejected, match="batas ukuran"):
        await c.get_html(URL)
    await c.aclose()


@respx.mock
async def test_params_in_cache_key():
    r1 = respx.get(f"{BASE}/authors", params={"q": "a"}).mock(return_value=httpx.Response(200, text="A"))
    r2 = respx.get(f"{BASE}/authors", params={"q": "b"}).mock(return_value=httpx.Response(200, text="B"))
    c = http_mod.get_client()
    assert await c.get_html(f"{BASE}/authors", {"q": "a"}) == "A"
    assert await c.get_html(f"{BASE}/authors", {"q": "b"}) == "B"
    assert r1.call_count == r2.call_count == 1


async def test_rejects_foreign_host():
    with pytest.raises(InvalidInput):
        await http_mod.get_client().get_html("https://evil.example/x")


async def test_rate_limit_spacing():
    now = [100.0]
    slept: list[float] = []

    async def fake_sleep(s: float) -> None:
        slept.append(s)
        now[0] += s

    c = SintaClient(Config(min_interval=1.0), sleep=fake_sleep, clock=lambda: now[0],
                    transport=httpx.MockTransport(lambda r: httpx.Response(200, text="ok")))
    await c.get_html(f"{BASE}/a")
    await c.get_html(f"{BASE}/b")
    assert slept == [pytest.approx(1.0)]
    await c.aclose()


def test_ttl_cache_expiry_and_eviction():
    t = [0.0]
    cache = TTLCache(ttl=10, maxsize=2, clock=lambda: t[0])
    cache.set("a", "1")
    cache.set("b", "2")
    cache.set("c", "3")
    assert cache.get("a") is None and cache.get("b") == "2"
    t[0] = 11
    assert cache.get("b") is None and cache.get("c") is None and len(cache) == 0
    assert TTLCache(ttl=0, maxsize=5).get("x") is None


def test_config_env(monkeypatch):
    monkeypatch.setenv("SINTA_MCP_MIN_INTERVAL", "2.5")
    monkeypatch.setenv("SINTA_MCP_BASE_URL", "https://sinta.example.go.id/")
    cfg = Config.from_env()
    assert cfg.min_interval == 2.5 and cfg.allowed_host == "sinta.example.go.id"
    monkeypatch.setenv("SINTA_MCP_BASE_URL", "http://sinta.example.go.id")
    with pytest.raises(ValueError, match="https"):
        Config.from_env()
    monkeypatch.undo()
    monkeypatch.setenv("SINTA_MCP_TIMEOUT", "abc")
    with pytest.raises(ValueError, match="angka"):
        Config.from_env()
