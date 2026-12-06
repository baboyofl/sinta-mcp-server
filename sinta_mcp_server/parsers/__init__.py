"""Parser murni: HTML (str) → data. Tanpa I/O sehingga mudah diuji dengan fixture.

PERINGATAN: selector di modul ini diwarisi dari rilis awal dan BELUM diverifikasi terhadap
HTML SINTA asli (lihat docs/SUMBER-DATA.md). Ganti setelah fixture asli direkam.
"""
from bs4 import BeautifulSoup
from bs4.element import Tag

SELECTORS_VERIFIED = False
UNVERIFIED_NOTE = (
    "Struktur halaman SINTA belum terverifikasi; hasil bisa tidak lengkap atau tidak relevan. "
    "Verifikasi di situs SINTA untuk keperluan resmi."
)


def make_soup(html: str) -> BeautifulSoup:
    """Parse HTML dengan lxml dan buang script/style agar tidak ikut sebagai 'teks'."""
    soup = BeautifulSoup(html, "lxml")
    for el in soup.select("script, style, noscript, template"):
        el.decompose()
    return soup


def strings(el: Tag | BeautifulSoup) -> list[str]:
    return [t.strip() for t in el.stripped_strings if t.strip()]
