# Changelog

Format mengikuti [Keep a Changelog](https://keepachangelog.com/id-ID/1.1.0/) dan [SemVer](https://semver.org/lang/id/).

## [Unreleased]
### Diubah
- Kode dipecah: `config`, `errors`, `urlguard`, `http`, `parsers/`, `tools/`. Parser murni (tanpa I/O).
- Lapisan HTTP bersama: satu klien, retry dengan backoff eksponensial + jitter (hormati `Retry-After`), jeda antar-permintaan, batas paralel, cache TTL memori, batas ukuran respons, `lxml` sebagai parser HTML.
- Output tool kini memuat `status` (`ok` / `tidak_ada_hasil_dikenali`) dan `catatan`; skor profil dosen dipindah ke objek `skor` agar label tidak menimpa kunci lain.
- Validasi input: panjang query, akreditasi `S1`–`S6`, rentang tahun; `parameter_dikirim` ditampilkan.
- Script/skrip `scripts/record_fixtures.py`, workflow `canary.yml`, `mypy --strict` di CI.
### Dihapus
- *Fallback* heuristik yang mengembalikan potongan teks halaman acak sebagai hasil (T-03).
### Catatan
- Selector parser **belum terverifikasi** terhadap SINTA asli; lihat `docs/SUMBER-DATA.md`.

## [0.1.2] - 2026-12-06
### Diperbaiki
- Entry point `python -m sinta_mcp_server` gagal dengan `ImportError` (fungsi `main` tidak ada). Rilis 0.1.1 terdampak.
- Celah SSRF pada `sinta_detail_dosen` dan `sinta_detail_journal`: hanya path relatif atau `https://sinta.kemdiktisaintek.go.id` yang diterima; redirect ke host lain ditolak.
- Status HTTP kini diperiksa; kegagalan dilaporkan sebagai error tool (`isError=true`), bukan data sukses.
- Metadata: jumlah tool di `server.json` (5, bukan 9), URL repositori, teks lisensi MIT lengkap.
### Ditambahkan
- Script konsol `sinta-mcp-server` (mendukung `uvx sinta-mcp-server`).
- `User-Agent` yang jujur dan anotasi tool read-only.
- Tes awal (`tests/`).

## [0.1.1] - 2026-08-07
- Rilis ke PyPI dan MCP Registry. **Tidak berfungsi** (entry point rusak); gunakan ≥ 0.1.2.

## [0.1.0] - 2026-07-15
- Rilis awal.
