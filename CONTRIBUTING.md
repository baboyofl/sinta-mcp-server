# Contributing to SINTA MCP Server

Terima kasih ingin berkontribusi! 🎉

## Cara Berkontribusi

### 1. Laporkan Bug / Saran Fitur
Buka [Issues](https://github.com/lightnet19/sinta-mcp-server/issues) dan gunakan template yang tersedia.

### 2. Pull Request
```bash
# Fork repo
git clone https://github.com/[username]/sinta-mcp-server.git
cd sinta-mcp-server

# Buat branch baru
git checkout -b feat/fitur-baru

# Install dependencies
pip install -e .

# Buat perubahan
# ...

# Commit
git add .
git commit -m "feat: deskripsi perubahan"

# Push
git push origin feat/fitur-baru
```

Buat Pull Request ke branch `main`.

### 3. Development Setup
```bash
pip install -e .
python3 -m sinta_mcp_server
```

### Tes
```bash
pip install -e ".[dev]"
ruff check sinta_mcp_server tests scripts
mypy --strict --ignore-missing-imports sinta_mcp_server
pytest            # tanpa jaringan
pytest -m live    # canary ke SINTA asli (butuh akses)
```
Parser berada di `sinta_mcp_server/parsers/` (murni, tanpa I/O) dan diuji dengan fixture di `tests/fixtures/`.
Untuk merekam HTML asli dan memverifikasi selector, ikuti [`docs/SUMBER-DATA.md`](docs/SUMBER-DATA.md).

### Pedoman
- Ikuti struktur kode yang sudah ada
- Gunakan type hints Python
- Tambahkan docstring pada fungsi baru
- Test perubahan sebelum PR
- Gunakan Conventional Commits (`feat:`, `fix:`, `docs:`, dll)

## Lisensi
MIT - dengan berkontribusi, Anda setuju perubahan Anda dilisensikan MIT.
