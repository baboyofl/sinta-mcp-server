"""Parser halaman dosen/penulis SINTA."""
from typing import Any

from ..urlguard import safe_link
from . import make_soup


def parse_author_search(html: str, limit: int = 10) -> list[dict[str, Any]]:
    soup = make_soup(html)
    results: list[dict[str, Any]] = []
    for item in soup.select(".author-item")[:limit]:
        name_el = item.select_one("h4 a")
        if not name_el:
            continue
        affil = item.select_one(".affil")
        score = item.select_one(".score")
        results.append({
            "nama": name_el.get_text(strip=True),
            "link": safe_link(str(name_el.get("href", ""))),
            "afiliasi": affil.get_text(strip=True) if affil else "-",
            "skor": score.get_text(strip=True) if score else "-",
        })
    return results


def parse_author_profile(html: str) -> dict[str, Any]:
    """Kembalikan {} bila tidak ada satu pun elemen yang dikenali."""
    soup = make_soup(html)
    data: dict[str, Any] = {}
    name = soup.select_one(".profile-name")
    if name:
        data["nama"] = name.get_text(strip=True)

    skor: dict[str, str] = {}
    for box in soup.select(".score-box"):
        label = box.select_one(".label")
        value = box.select_one(".value")
        if label and value:
            skor[label.get_text(strip=True)] = value.get_text(strip=True)
    if skor:
        data["skor"] = skor

    pubs = []
    for pub in soup.select(".pub-item")[:5]:
        title = pub.select_one("h5 a")
        if title:
            year = pub.select_one(".year")
            pubs.append({
                "judul": title.get_text(strip=True),
                "tahun": year.get_text(strip=True) if year else "-",
            })
    if pubs:
        data["publikasi"] = pubs
    return data
