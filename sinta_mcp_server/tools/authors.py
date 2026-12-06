"""Tool dosen/penulis."""
from ..app import READ_ONLY, mcp
from ..config import BASE
from ..http import get_client
from ..parsers import UNVERIFIED_NOTE
from ..parsers.authors import parse_author_profile, parse_author_search
from ..urlguard import resolve_sinta_url
from . import clean_query, dump, no_match, ok


@mcp.tool(annotations=READ_ONLY)
async def sinta_search_dosen(query: str) -> str:
    """Cari profil dosen di SINTA berdasarkan nama atau NIDN"""
    q = clean_query(query)
    html = await get_client().get_html(f"{BASE}/authors", {"q": q})
    results = parse_author_search(html)
    if not results:
        return dump(no_match(pencarian=q))
    return dump(ok(results, pencarian=q))


@mcp.tool(annotations=READ_ONLY)
async def sinta_detail_dosen(url: str) -> str:
    """Lihat detail profil dosen dari URL SINTA (contoh: /authors/123456)"""
    full_url = resolve_sinta_url(url)
    html = await get_client().get_html(full_url)
    data = parse_author_profile(html)
    if not data:
        return dump(no_match(url=full_url))
    return dump({"status": "ok", "url": full_url, **data, "catatan": UNVERIFIED_NOTE})
