from sinta_mcp_server.parsers import make_soup
from sinta_mcp_server.parsers.authors import parse_author_profile, parse_author_search
from sinta_mcp_server.parsers.journals import (
    parse_journal_detail,
    parse_journal_search,
    parse_publications,
)

from .conftest import fixture_html


def test_make_soup_drops_script_and_style():
    soup = make_soup(fixture_html("empty.html"))
    assert "JS only" not in soup.get_text()


def test_author_search():
    res = parse_author_search(fixture_html("author_search.html"))
    assert [r["nama"] for r in res] == ["Dr. Contoh Satu", "Penyusup", "Dr. Contoh Dua"]
    assert res[0]["link"] == "https://sinta.kemdiktisaintek.go.id/authors/profile/111"
    assert res[0]["afiliasi"] == "Universitas Contoh" and res[0]["skor"] == "1234"
    assert res[1]["link"] is None  # tautan di luar SINTA dibuang
    assert res[2]["afiliasi"] == "-"


def test_author_search_no_text_fallback():
    assert parse_author_search(fixture_html("empty.html")) == []


def test_author_profile_scores_do_not_overwrite_keys():
    data = parse_author_profile(fixture_html("author_profile.html"))
    assert data["nama"] == "Dr. Contoh Satu"
    assert data["skor"] == {"SINTA Score Overall": "1.234", "url": "tidak menimpa kunci"}
    assert data["publikasi"][1] == {"judul": "Artikel Kedua", "tahun": "-"}


def test_author_profile_empty():
    assert parse_author_profile(fixture_html("empty.html")) == {}


def test_journal_search_filters_and_links():
    res = parse_journal_search(fixture_html("journal_search.html"))
    assert len(res) == 2  # baris menu pendek ("Menu") disaring
    assert res[0]["link"].endswith("/journals/profile/9")
    assert "link" not in res[1]


def test_journal_detail_and_publications():
    assert parse_journal_detail("<p>Jurnal Contoh</p><p>ab</p><script>x</script>") == ["Jurnal Contoh"]
    pubs = parse_publications(fixture_html("publications.html"))
    assert len(pubs) == 2 and pubs[0]["link"].endswith("/p/1")
    assert parse_publications(fixture_html("empty.html")) == []
