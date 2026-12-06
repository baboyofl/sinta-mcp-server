from collections.abc import AsyncIterator
from pathlib import Path

import pytest

from sinta_mcp_server import http as http_mod
from sinta_mcp_server.config import Config

FIXTURES = Path(__file__).parent / "fixtures"


def fixture_html(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


class Sleeper:
    def __init__(self) -> None:
        self.calls: list[float] = []

    async def __call__(self, seconds: float) -> None:
        self.calls.append(seconds)


@pytest.fixture
def sleeper() -> Sleeper:
    return Sleeper()


@pytest.fixture(autouse=True)
async def _client(request: pytest.FixtureRequest, sleeper: Sleeper) -> AsyncIterator[None]:
    """Klien uji: tanpa jeda nyata. Tes 'live' memakai klien default sungguhan."""
    if request.node.get_closest_marker("live"):
        yield
        return
    client = http_mod.SintaClient(Config(min_interval=0.0, backoff=0.1), sleep=sleeper)
    http_mod.set_client(client)
    yield
    await client.aclose()
    http_mod.set_client(None)
