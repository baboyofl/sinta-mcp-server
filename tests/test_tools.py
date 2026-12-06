import json

import httpx
import pytest
import respx
from fastmcp import Client

from sinta_mcp_server.config import BASE
from sinta_mcp_server.server import mcp

from .conftest import fixture_html


async def call(name: str, args: dict, *, raise_on_error: bool = True):
    async with Client(mcp) as c:
        return await c.call_tool(name, args, raise_on_error=raise_on_error)


def payload(r) -> dict:
    return json.loads(r.content[0].text)


@respx.mock
async def test_search_dosen_ok():
    respx.get(f"{BASE}/authors", params={"q": "contoh"}).mock(
        return_value=httpx.Response(200, text=fixture_html("author_search.html")))
    d = payload(await call("sinta_search_dosen", {"query": "  contoh "}))
    assert d["status"] == "ok" and d["pencarian"] == "contoh" and len(d["hasil"]) == 3
    assert "belum terverifikasi" in d["catatan"]


@respx.mock
async def test_search_dosen_no_fallback_text():
    respx.get(f"{BASE}/authors").mock(return_value=httpx.Response(200, text=fixture_html("empty.html")))
    d = payload(await call("sinta_search_dosen", {"query": "contoh"}))
    assert d["status"] == "tidak_ada_hasil_dikenali" and d["hasil"] == []


@respx.mock
async def test_detail_dosen():
    respx.get(f"{BASE}/authors/profile/1").mock(
        return_value=httpx.Response(200, text=fixture_html("author_profile.html")))
    d = payload(await call("sinta_detail_dosen", {"url": "/authors/profile/1"}))
    assert d["status"] == "ok" and d["nama"] == "Dr. Contoh Satu" and d["url"].endswith("/authors/profile/1")


@respx.mock
async def test_search_jurnal_params_echo():
    route = respx.get(f"{BASE}/journals", params={"q": "pendidikan", "accreditation": "S2"}).mock(
        return_value=httpx.Response(200, text=fixture_html("journal_search.html")))
    d = payload(await call("sinta_search_jurnal", {"query": "pendidikan", "akreditasi": "s2"}))
    assert route.called and d["akreditasi"] == "S2"
    assert d["parameter_dikirim"] == {"q": "pendidikan", "accreditation": "S2"}


@respx.mock
async def test_search_artikel():
    respx.get(f"{BASE}/publications").mock(return_value=httpx.Response(200, text=fixture_html("publications.html")))
    d = payload(await call("sinta_search_artikel", {"query": "metakognisi", "tahun_from": 2020, "tahun_to": 2024}))
    assert d["jumlah"] == 2 and d["parameter_dikirim"]["year_from"] == 2020


@pytest.mark.parametrize(("tool", "args"), [
    ("sinta_search_dosen", {"query": "a"}),
    ("sinta_search_dosen", {"query": "x" * 201}),
    ("sinta_search_jurnal", {"akreditasi": "S9"}),
    ("sinta_search_artikel", {"query": "ok", "tahun_from": 1800}),
    ("sinta_search_artikel", {"query": "ok", "tahun_from": 2024, "tahun_to": 2020}),
])
async def test_input_validation(tool, args):
    r = await call(tool, args, raise_on_error=False)
    assert r.is_error
