import json
import subprocess
import sys
from pathlib import Path

import httpx
import pytest
import respx
from fastmcp import Client
from fastmcp.exceptions import ToolError

from sinta_mcp_server import __version__
from sinta_mcp_server.server import BASE, main, mcp, resolve_sinta_url


def test_main_importable_and_module_entry():
    assert callable(main)
    out = subprocess.run([sys.executable, "-c", "import sinta_mcp_server.__main__"], check=False, capture_output=True, timeout=20)
    assert out.returncode == 0, out.stderr


def test_version_consistent():
    server_json = json.loads(Path("server.json").read_text())
    assert server_json["version"] == __version__
    assert server_json["packages"][0]["version"] == __version__


@pytest.mark.parametrize("bad", [
    "http://127.0.0.1:8000/x",
    "file:///etc/passwd",
    "https://evil.com/authors/1",
    "https://sinta.kemdiktisaintek.go.id.evil.com/x",
    "http://sinta.kemdiktisaintek.go.id/authors/1",
    "//evil.com/x",
    "https://sinta.kemdiktisaintek.go.id@evil.com/x",
    "authors/1",
])
def test_resolve_rejects(bad):
    with pytest.raises(ToolError):
        resolve_sinta_url(bad)


def test_resolve_accepts():
    assert resolve_sinta_url("/authors/1") == f"{BASE}/authors/1"
    assert resolve_sinta_url(f"{BASE}/journals/2") == f"{BASE}/journals/2"


@pytest.mark.parametrize("tool", ["sinta_detail_dosen", "sinta_detail_journal"])
async def test_tool_blocks_ssrf(tool):
    async with Client(mcp) as c:
        r = await c.call_tool(tool, {"url": "http://127.0.0.1:8765/x"}, raise_on_error=False)
    assert r.is_error


@respx.mock
async def test_http_500_is_error():
    respx.get(f"{BASE}/journals/9").mock(return_value=httpx.Response(500, text="<h1>boom</h1>"))
    async with Client(mcp) as c:
        r = await c.call_tool("sinta_detail_journal", {"url": "/journals/9"}, raise_on_error=False)
    assert r.is_error
    assert "boom" not in r.content[0].text


@respx.mock
async def test_404_is_error():
    respx.get(f"{BASE}/authors/9").mock(return_value=httpx.Response(404))
    async with Client(mcp) as c:
        r = await c.call_tool("sinta_detail_dosen", {"url": "/authors/9"}, raise_on_error=False)
    assert r.is_error and "404" in r.content[0].text


@respx.mock
async def test_redirect_to_other_host_blocked():
    respx.get(f"{BASE}/journals/1").mock(
        return_value=httpx.Response(302, headers={"location": "http://127.0.0.1:9/secret"}))
    async with Client(mcp) as c:
        r = await c.call_tool("sinta_detail_journal", {"url": "/journals/1"}, raise_on_error=False)
    assert r.is_error


@respx.mock
async def test_ok_path_and_annotations():
    respx.get(f"{BASE}/journals/1").mock(return_value=httpx.Response(200, text="<p>Jurnal Contoh Pendidikan</p>"))
    async with Client(mcp) as c:
        r = await c.call_tool("sinta_detail_journal", {"url": "/journals/1"})
        tools = await c.list_tools()
    assert "Jurnal Contoh Pendidikan" in r.content[0].text
    assert all(t.annotations and t.annotations.readOnlyHint for t in tools)
