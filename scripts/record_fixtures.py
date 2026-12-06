"""Rekam HTML asli SINTA sebagai fixture dan laporkan struktur DOM-nya (tugas 1.1).

Contoh (jalankan dari mesin yang punya akses ke SINTA):
    python scripts/record_fixtures.py author_search "/authors?q=ahmad"
    python scripts/record_fixtures.py journal_search "/journals?q=pendidikan"
    python scripts/record_fixtures.py journal_search_s2 "/journals?q=pendidikan&accreditation=S2"
    python scripts/record_fixtures.py author_profile "/authors/profile/<ID>"

Hasil disimpan di tests/fixtures/recorded/<nama>.html. Tinjau isinya dan buang data pribadi yang
tidak perlu sebelum di-commit. Skrip ini hanya membaca satu halaman per argumen (dengan jeda).
"""
import asyncio
import re
import sys
from collections import Counter
from pathlib import Path

from sinta_mcp_server.config import BASE
from sinta_mcp_server.http import get_client
from sinta_mcp_server.parsers import make_soup

OUT = Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "recorded"


def report(name: str, html: str) -> None:
    raw_scripts = len(re.findall(r"<script", html, flags=re.IGNORECASE))
    soup = make_soup(html)
    text_len = len(soup.get_text(strip=True))
    classes = Counter(c for el in soup.find_all(class_=True) for c in el.get("class", []))
    hrefs = Counter(re.sub(r"\d+", "{n}", a["href"]) for a in soup.find_all("a", href=True))
    print(f"\n=== {name}: {len(html)} byte, {raw_scripts} <script>, teks terlihat {text_len} karakter")
    if text_len < 500:
        print("  ! Teks sangat sedikit: kemungkinan konten dirender JavaScript (cari endpoint XHR/JSON).")
    print("  kelas teratas :", ", ".join(f"{c}({n})" for c, n in classes.most_common(15)))
    print("  pola href     :", ", ".join(f"{h}({n})" for h, n in hrefs.most_common(10)))
    for sel in (".author-item", ".profile-name", ".score-box", ".pub-item", ".journal-item", ".card-journal"):
        print(f"  selector warisan {sel:15} cocok: {len(soup.select(sel))}")


async def main(argv: list[str]) -> int:
    if len(argv) < 2 or len(argv) % 2:
        print(__doc__)
        return 2
    OUT.mkdir(parents=True, exist_ok=True)
    client = get_client()
    for name, path in zip(argv[::2], argv[1::2], strict=True):
        html = await client.get_html(f"{BASE}{path}" if path.startswith("/") else path, use_cache=False)
        (OUT / f"{name}.html").write_text(html, encoding="utf-8")
        report(name, html)
    await client.aclose()
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main(sys.argv[1:])))
