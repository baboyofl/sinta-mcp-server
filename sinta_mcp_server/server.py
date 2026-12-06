"""
SINTA MCP Server — cek skor dan profil peneliti Indonesia.
Scraping dari sinta.kemdiktisaintek.go.id
"""
import json
from typing import Any
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup
from fastmcp import FastMCP
from fastmcp.exceptions import ToolError

from . import __version__

mcp = FastMCP("sinta")
BASE = "https://sinta.kemdiktisaintek.go.id"
ALLOWED_HOST = "sinta.kemdiktisaintek.go.id"
USER_AGENT = f"sinta-mcp-server/{__version__} (+https://github.com/lightnet19/sinta-mcp-server)"
READ_ONLY = {"readOnlyHint": True, "openWorldHint": True, "idempotentHint": True}


def _ensure_sinta(url: str) -> None:
    """Tolak URL yang bukan https://sinta.kemdiktisaintek.go.id (anti-SSRF)."""
    try:
        parsed = urlparse(url)
        host = parsed.hostname
    except ValueError as e:
        raise ToolError("URL tidak valid.") from e
    if parsed.scheme != "https" or host != ALLOWED_HOST:
        raise ToolError(
            f"Hanya URL https://{ALLOWED_HOST} atau path relatif (diawali '/') yang diizinkan."
        )


def resolve_sinta_url(url_or_path: str) -> str:
    """Ubah path relatif menjadi URL SINTA; tolak host lain."""
    value = url_or_path.strip()
    if value.startswith("/") and not value.startswith("//"):
        value = f"{BASE}{value}"
    _ensure_sinta(value)
    return value


async def _check_request(request: httpx.Request) -> None:
    # Dipanggil untuk setiap request, termasuk redirect: redirect ke host lain ditolak.
    _ensure_sinta(str(request.url))


async def _fetch(url: str, params: dict[str, Any] | None = None) -> BeautifulSoup:
    """GET halaman SINTA. Kegagalan jaringan/HTTP dilaporkan sebagai ToolError (isError=true)."""
    try:
        async with httpx.AsyncClient(
            timeout=30,
            follow_redirects=True,
            headers={"User-Agent": USER_AGENT},
            event_hooks={"request": [_check_request]},
        ) as c:
            r = await c.get(url, params=params)
            r.raise_for_status()
    except httpx.HTTPStatusError as e:
        code = e.response.status_code
        if code == 404:
            raise ToolError("Halaman tidak ditemukan di SINTA (HTTP 404).") from e
        if code == 429 or code >= 500:
            raise ToolError(
                f"SINTA sedang tidak tersedia atau membatasi permintaan (HTTP {code}). Coba lagi nanti."
            ) from e
        raise ToolError(f"SINTA menolak permintaan (HTTP {code}).") from e
    except httpx.HTTPError as e:
        raise ToolError(f"Gagal menghubungi SINTA: {type(e).__name__}.") from e
    return BeautifulSoup(r.text, "html.parser")


def _dump(obj: Any) -> str:
    return json.dumps(obj, indent=2, ensure_ascii=False)


@mcp.tool(annotations=READ_ONLY)
async def sinta_search_dosen(query: str) -> str:
    """Cari profil dosen di SINTA berdasarkan nama atau NIDN"""
    soup = await _fetch(f"{BASE}/authors", {"q": query})
    results = []
    for item in soup.select(".author-item")[:10]:
        name_el = item.select_one("h4 a")
        affil = item.select_one(".affil")
        score = item.select_one(".score")
        if name_el:
            results.append({
                "nama": name_el.text.strip(),
                "link": f"{BASE}{name_el.get('href', '')}",
                "afiliasi": affil.text.strip() if affil else "-",
                "skor": score.text.strip() if score else "-",
            })
    if not results:
        # Fallback: coba ambil dari teks biasa
        texts = [t.strip() for t in soup.text.split('\n') if query.lower() in t.lower()][:5]
        return _dump({"pencarian": query, "hasil": texts or ["Tidak ditemukan"]})
    return _dump({"pencarian": query, "hasil": results})


@mcp.tool(annotations=READ_ONLY)
async def sinta_detail_dosen(url: str) -> str:
    """Lihat detail profil dosen dari URL SINTA (contoh: /authors/123456)"""
    full_url = resolve_sinta_url(url)
    soup = await _fetch(full_url)
    data: dict[str, Any] = {"url": full_url}

    # Nama
    name = soup.select_one(".profile-name")
    if name:
        data["nama"] = name.text.strip()

    # Skor
    for s in soup.select(".score-box"):
        label = s.select_one(".label")
        value = s.select_one(".value")
        if label and value:
            data[label.text.strip()] = value.text.strip()

    # Publikasi terbaru
    pubs = []
    for pub in soup.select(".pub-item")[:5]:
        title = pub.select_one("h5 a")
        year = pub.select_one(".year")
        if title:
            pubs.append({
                "judul": title.text.strip(),
                "tahun": year.text.strip() if year else "-",
            })
    if pubs:
        data["publikasi"] = pubs

    return _dump(data)


@mcp.tool(annotations=READ_ONLY)
async def sinta_search_jurnal(query: str = "", akreditasi: str = "") -> str:
    """Cari jurnal terindeks SINTA berdasarkan nama atau tingkat akreditasi (S1-S6)"""
    params: dict[str, Any] = {}
    if query:
        params["q"] = query
    if akreditasi:
        params["accreditation"] = akreditasi
    soup = await _fetch(f"{BASE}/journals", params)
    results = []
    # Coba berbagai selector (SINTA pake JS, mungkin perlu fallback)
    for item in soup.select(".journal-item, .card-journal, tr")[:15]:
        texts = [t.strip() for t in item.stripped_strings if t.strip()]
        if texts and any(len(t) > 20 for t in texts):
            results.append({"konten": texts[:5]})
    if not results:
        # Fallback: ambil teks yang mengandung kata kunci
        texts = [t.strip() for t in soup.text.split('\n') if t.strip() and len(t.strip()) > 30][:10]
        hasil = [{"judul": t} for t in texts] if texts else [
            {"pesan": "Halaman menggunakan JavaScript. Coba buka langsung: https://sinta.kemdiktisaintek.go.id/journals"}
        ]
        return _dump({"pencarian": query, "akreditasi": akreditasi, "hasil": hasil})
    return _dump({"pencarian": query, "akreditasi": akreditasi, "hasil": results})


@mcp.tool(annotations=READ_ONLY)
async def sinta_detail_journal(url: str) -> str:
    """Lihat detail jurnal SINTA dari URL (contoh: /journals/123)"""
    full_url = resolve_sinta_url(url)
    soup = await _fetch(full_url)
    texts = [t.strip() for t in soup.stripped_strings if t.strip() and len(t.strip()) > 3][:30]
    return _dump({"url": full_url, "konten": texts})


@mcp.tool(annotations=READ_ONLY)
async def sinta_search_artikel(query: str, tahun_from: int = 0, tahun_to: int = 0) -> str:
    """Cari artikel/publikasi di SINTA berdasarkan judul atau kata kunci"""
    params: dict[str, Any] = {"q": query, "search": "article"}
    if tahun_from:
        params["year_from"] = tahun_from
    if tahun_to:
        params["year_to"] = tahun_to
    soup = await _fetch(f"{BASE}/publications", params)
    # Coba ambil artikel dari berbagai selector
    results: list[dict[str, Any]] = []
    for selector in [".pub-item", ".publication-item", ".article-item", "tr", ".card-item"]:
        items = soup.select(selector)
        if len(items) > 1:
            for item in items[:10]:
                texts = [t.strip() for t in item.stripped_strings if t.strip()]
                link = item.select_one("a[href]")
                data: dict[str, Any] = {"konten": texts[:5]}
                href = str(link.get("href", "")) if link else ""
                if href.startswith("/"):
                    data["link"] = f"{BASE}{href}"
                elif href.startswith("http"):
                    data["link"] = href
                if texts:
                    results.append(data)
            if results:
                break

    if not results:
        texts = [t.strip() for t in soup.text.split('\n') if t.strip() and len(t.strip()) > 40][:10]
        hasil = [{"judul": t} for t in texts] if texts else [
            {"pesan": "SINTA menggunakan JavaScript. Gunakan tool Semantic Scholar, OpenAlex, atau CrossRef untuk hasil lebih akurat"}
        ]
        return _dump({"pencarian": query, "catatan": "Hasil terbatas karena SINTA render JS", "hasil": hasil})

    return _dump({"pencarian": query, "jumlah": len(results), "hasil": results})


def main() -> None:
    """Jalankan server MCP lewat stdio."""
    mcp.run()


if __name__ == "__main__":
    main()
