"""Parser halaman jurnal dan publikasi SINTA."""
from typing import Any

from ..urlguard import safe_link
from . import make_soup, strings

PUBLICATION_SELECTORS = [".pub-item", ".publication-item", ".article-item", "tr", ".card-item"]


def parse_journal_search(html: str, limit: int = 15) -> list[dict[str, Any]]:
    soup = make_soup(html)
    results: list[dict[str, Any]] = []
    for item in soup.select(".journal-item, .card-journal, tr")[:limit]:
        texts = strings(item)
        if texts and any(len(t) > 20 for t in texts):
            entry: dict[str, Any] = {"konten": texts[:5]}
            a = item.select_one("a[href]")
            if a and (link := safe_link(str(a.get("href", "")))):
                entry["link"] = link
            results.append(entry)
    return results


def parse_journal_detail(html: str, limit: int = 30) -> list[str]:
    """Teks mentah halaman jurnal (belum terstruktur)."""
    soup = make_soup(html)
    return [t for t in strings(soup) if len(t) > 3][:limit]


def parse_publications(html: str, limit: int = 10) -> list[dict[str, Any]]:
    soup = make_soup(html)
    for selector in PUBLICATION_SELECTORS:
        items = soup.select(selector)
        if len(items) <= 1:
            continue
        results: list[dict[str, Any]] = []
        for item in items[:limit]:
            texts = strings(item)
            if not texts:
                continue
            entry: dict[str, Any] = {"konten": texts[:5]}
            a = item.select_one("a[href]")
            if a and (link := safe_link(str(a.get("href", "")))):
                entry["link"] = link
            results.append(entry)
        if results:
            return results
    return []
