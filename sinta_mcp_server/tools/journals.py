"""Tool jurnal dan publikasi."""
from typing import Any

from ..app import READ_ONLY, mcp
from ..config import BASE
from ..errors import InvalidInput
from ..http import get_client
from ..parsers import UNVERIFIED_NOTE
from ..parsers.journals import (
    parse_journal_detail,
    parse_journal_search,
    parse_publications,
)
from ..urlguard import resolve_sinta_url
from . import MAX_YEAR, MIN_YEAR, VALID_ACCREDITATIONS, clean_query, dump, no_match, ok


@mcp.tool(annotations=READ_ONLY)
async def sinta_search_jurnal(query: str = "", akreditasi: str = "") -> str:
    """Cari jurnal terindeks SINTA berdasarkan nama atau tingkat akreditasi (S1-S6)"""
    q = clean_query(query, required=False)
    akr = akreditasi.strip().upper()
    if akr and akr not in VALID_ACCREDITATIONS:
        raise InvalidInput(f"akreditasi harus salah satu dari {', '.join(VALID_ACCREDITATIONS)}.")
    params: dict[str, Any] = {}
    if q:
        params["q"] = q
    if akr:
        params["accreditation"] = akr
    html = await get_client().get_html(f"{BASE}/journals", params or None)
    results = parse_journal_search(html)
    # 'parameter_dikirim' = yang dikirim ke SINTA; belum terbukti SINTA menerapkannya.
    meta = {"pencarian": q, "akreditasi": akr, "parameter_dikirim": params}
    if not results:
        return dump(no_match(**meta))
    return dump(ok(results, **meta))


@mcp.tool(annotations=READ_ONLY)
async def sinta_detail_journal(url: str) -> str:
    """Lihat detail jurnal SINTA dari URL (contoh: /journals/123)"""
    full_url = resolve_sinta_url(url)
    html = await get_client().get_html(full_url)
    texts = parse_journal_detail(html)
    if not texts:
        return dump(no_match(url=full_url))
    return dump({
        "status": "ok",
        "url": full_url,
        "konten": texts,
        "catatan": "Teks mentah halaman (belum terstruktur). " + UNVERIFIED_NOTE,
    })


@mcp.tool(annotations=READ_ONLY)
async def sinta_search_artikel(query: str, tahun_from: int = 0, tahun_to: int = 0) -> str:
    """Cari artikel/publikasi di SINTA berdasarkan judul atau kata kunci"""
    q = clean_query(query)
    for name, val in (("tahun_from", tahun_from), ("tahun_to", tahun_to)):
        if val and not MIN_YEAR <= val <= MAX_YEAR:
            raise InvalidInput(f"{name} harus antara {MIN_YEAR} dan {MAX_YEAR} (atau 0 = tanpa batas).")
    if tahun_from and tahun_to and tahun_from > tahun_to:
        raise InvalidInput("tahun_from tidak boleh lebih besar dari tahun_to.")
    params: dict[str, Any] = {"q": q, "search": "article"}
    if tahun_from:
        params["year_from"] = tahun_from
    if tahun_to:
        params["year_to"] = tahun_to
    html = await get_client().get_html(f"{BASE}/publications", params)
    results = parse_publications(html)
    meta = {"pencarian": q, "parameter_dikirim": params}
    if not results:
        return dump(no_match(**meta))
    return dump(ok(results, jumlah=len(results), **meta))
