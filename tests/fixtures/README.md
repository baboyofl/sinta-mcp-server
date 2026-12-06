# Fixture

File `*.html` di folder ini adalah **fixture SINTETIS** yang dibuat tangan untuk menguji logika parser.
Struktur dan nama kelasnya mengikuti selector yang diwarisi dari rilis awal, **bukan** hasil rekaman dari SINTA.
Karena itu lulusnya tes ini tidak membuktikan parser cocok dengan SINTA asli.

Rekam HTML asli dengan `python scripts/record_fixtures.py` (lihat `docs/SUMBER-DATA.md`), simpan di
`tests/fixtures/recorded/`, lalu perbarui selector dan tes parser.
