# Changelog

Format mengikuti [Keep a Changelog](https://keepachangelog.com/id-ID/1.1.0/) dan [SemVer](https://semver.org/lang/id/).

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
