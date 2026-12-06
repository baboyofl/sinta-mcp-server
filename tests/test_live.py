"""Canary terhadap SINTA asli. Dijalankan mingguan oleh canary.yml: `pytest -m live`.

Kegagalan di sini berarti struktur/endpoint SINTA berubah (atau jaringan bermasalah) dan parser
perlu ditinjau. Tes ini juga menjadi bukti pertama apakah selector warisan cocok dengan situs asli.
"""
import json

import pytest

from sinta_mcp_server.config import BASE
from sinta_mcp_server.http import get_client
from sinta_mcp_server.parsers.authors import parse_author_search
from sinta_mcp_server.parsers.journals import parse_journal_search

pytestmark = pytest.mark.live


async def test_authors_page_parses():
    html = await get_client().get_html(f"{BASE}/authors", {"q": "ahmad"})
    items = parse_author_search(html)
    assert items, "selector .author-item tidak cocok: struktur SINTA berubah atau selector tidak pernah benar"
    assert all(i["nama"] for i in items)


async def test_journals_page_parses():
    html = await get_client().get_html(f"{BASE}/journals", {"q": "pendidikan"})
    assert parse_journal_search(html), "daftar jurnal tidak dikenali"


async def test_tool_end_to_end():
    from fastmcp import Client

    from sinta_mcp_server.server import mcp

    async with Client(mcp) as c:
        r = await c.call_tool("sinta_search_dosen", {"query": "ahmad"})
    assert json.loads(r.content[0].text)["status"] == "ok"
