# Rencana Perbaikan dan Penyempurnaan `sinta-mcp-server`

Dokumen ini adalah tindak lanjut dari [Laporan Audit Desember 2026](./AUDIT-2026-12.md). Kode temuan (K-, T-, S-, R-) merujuk ke laporan tersebut.

## 0. Prinsip dan Sasaran

**Sasaran akhir (v1.0):** server MCP yang (1) bisa dipasang dan dijalankan dengan satu perintah, (2) hanya mengembalikan data yang benar-benar diekstrak dari SINTA dalam struktur yang tervalidasi, atau status kegagalan yang jujur, (3) aman dari penyalahgunaan sebagai proksi, dan (4) mampu mendeteksi perubahan struktur SINTA sebelum pengguna mengeluhkannya.

**Prinsip yang memandu keputusan:**

1. **Lebih baik kosong daripada keliru.** Untuk alat yang dikonsumsi LLM dan berpotensi dipakai dalam dokumen akademik resmi, data yang salah tetapi meyakinkan adalah kegagalan terburuk.
2. **Tes dulu, baru parser.** Setiap parser wajib punya fixture HTML asli dan tes unit.
3. **Perubahan kecil, rilis sering.** Patch keamanan dan fungsionalitas dirilis lebih dulu, sedangkan refaktor menyusul.
4. **Etika scraping.** Gunakan identitas yang jujur, beban minimal, dan cache.

### Peta fase

| Fase | Tujuan | Rilis | Estimasi | Menutup temuan |
|---|---|---|---|---|
| 0 | *Hotfix*: server bisa jalan dan aman | `0.1.2` | 1–2 hari | K-01, K-02, T-01, T-02, T-06, R-04 |
| 1 | Fondasi: verifikasi SINTA, arsitektur modular, tes, CI | `0.2.0` | 1–2 minggu | T-03, T-04, T-05, S-04, S-05, S-08, S-09, R-02, R-03 |
| 2 | Desain tool MCP kelas produksi | `0.3.0` | 1–2 minggu | S-01, S-02, S-03, S-06, S-07, R-01 |
| 3 | Fitur baru bernilai tinggi | `0.4.x` | 2–4 minggu | Penyempurnaan |
| 4 | Rilis dan tata kelola berkelanjutan | `1.0.0` | Berjalan paralel sejak Fase 1 | S-10, R-05, R-06, R-07, R-08 |

Estimasi mengasumsikan satu pengembang paruh waktu.

---

## Fase 0 — Hotfix `0.1.2` (prioritas mutlak)

| # | Tugas | Detail | Kriteria selesai |
|---|---|---|---|
| 0.1 | Perbaiki entry point (K-01) | Tambahkan `def main() -> None: mcp.run()` di `server.py`; `__main__.py` memanggil `main()` di bawah guard `if __name__ == "__main__":` | `python -m sinta_mcp_server` berjalan dan menunggu input stdio tanpa error |
| 0.2 | Script konsol | `pyproject.toml`: `[project.scripts] sinta-mcp-server = "sinta_mcp_server.server:main"` | `uvx sinta-mcp-server` berjalan |
| 0.3 | Tutup SSRF (K-02) | Fungsi `resolve_sinta_url()` dengan *allowlist* skema `https` dan host persis `sinta.kemdiktisaintek.go.id`; selain itu ditolak dengan `ToolError`. Periksa host akhir setelah *redirect* | Tes: `http://127.0.0.1`, `file://`, `https://evil.com`, dan `https://sinta.kemdiktisaintek.go.id.evil.com` semuanya ditolak |
| 0.4 | Cek status HTTP (T-01) | `r.raise_for_status()`; 404 → pesan "tidak ditemukan" | Respons 500 tidak lagi diparse |
| 0.5 | Error yang jujur (T-02) | Ganti `return json.dumps({"error": …})` dengan `raise ToolError(...)`; tangkap `httpx.HTTPError` secara spesifik | `isError == True` pada kegagalan jaringan |
| 0.6 | Metadata (T-06) | `server.json`: deskripsi "5 tools", tambah `repository`; `pyproject.toml`: URL `lightnet19`, `Repository`, `Issues`; versi satu sumber via `[tool.hatch.version]` | `hatch version` dan `server.json` konsisten |
| 0.7 | LISENSI (R-04) | Teks MIT lengkap | — |
| 0.8 | Rilis dan *yank* | Tag `v0.1.2`, terbitkan ke PyPI dan Registry, lakukan *yank* pada `0.1.1` dengan alasan "entry point rusak" | `pip install sinta-mcp-server` mendapat `0.1.2` |
| 0.9 | README | Konfigurasi utama memakai `uvx`; tambah bagian *Troubleshooting* (R-08) | — |

Sketsa kode inti Fase 0:

```python
# sinta_mcp_server/server.py
from urllib.parse import urlparse
from fastmcp.exceptions import ToolError

BASE = "https://sinta.kemdiktisaintek.go.id"
ALLOWED_HOST = "sinta.kemdiktisaintek.go.id"

def resolve_sinta_url(url_or_path: str) -> str:
    """Terima path relatif atau URL absolut SINTA; tolak host lain."""
    url = f"{BASE}{url_or_path}" if url_or_path.startswith("/") and not url_or_path.startswith("//") else url_or_path
    p = urlparse(url)
    if p.scheme != "https" or p.hostname != ALLOWED_HOST:
        raise ToolError("Hanya URL di https://sinta.kemdiktisaintek.go.id yang diizinkan.")
    return url

def main() -> None:
    mcp.run()

if __name__ == "__main__":
    main()
```

---

## Fase 1 — Fondasi (`0.2.0`)

### 1.1 Verifikasi empiris struktur SINTA (prasyarat semua tugas lain)

Lakukan di mesin yang punya akses ke SINTA.

1. Unduh dan simpan HTML untuk: pencarian dosen (ada hasil, nol hasil, banyak halaman), profil dosen (lengkap, minim publikasi), pencarian jurnal (dengan dan tanpa filter peringkat), profil jurnal, profil afiliasi, dan halaman error 404.
2. Catat untuk tiap halaman: apakah konten utama **ada di HTML awal** atau baru dimuat lewat XHR/JS. Bila ada XHR, catat endpoint JSON-nya, karena sumber itu lebih stabil daripada DOM.
3. Catat selector aktual, pola URL (`/authors/profile/{id}`, `/journals/profile/{id}`, dst.), serta nama parameter filter dan paginasi dari tautan di halaman.
4. Baca `robots.txt` dan ketentuan penggunaan situs, lalu dokumentasikan di `docs/SUMBER-DATA.md`.
5. **Keputusan arsitektur** (lihat Audit §4.2): jika konten utama tersedia di HTML statis, gunakan pendekatan A. Pendekatan B (Playwright) hanya untuk halaman yang benar-benar butuh JS, dan dijadikan dependensi opsional `pip install sinta-mcp-server[browser]`.
6. Untuk `sinta_search_artikel`: bila SINTA tidak menyediakan pencarian artikel global yang layak, **hentikan tool tersebut (deprecate)** dan alihkan ke pencarian publikasi per penulis (Fase 3). Jangan pertahankan tool yang dasarnya tidak ada.

Fixture disimpan di `tests/fixtures/*.html`. Hapus atau samarkan data yang tidak relevan bila diperlukan.

### 1.2 Arsitektur target

```
sinta_mcp_server/
├── __init__.py          # __version__ (satu sumber)
├── __main__.py          # if __name__ == "__main__": main()
├── server.py            # instans FastMCP, lifespan, registrasi tool, main()
├── config.py            # BASE_URL, timeout, rate limit, TTL cache (env override: SINTA_MCP_*)
├── http.py              # SintaClient: AsyncClient bersama, UA, retry/backoff, semaphore, guard URL, cache
├── models.py            # Pydantic: AuthorSummary, AuthorProfile, JournalSummary, JournalProfile, Page[T], ...
├── parsers/
│   ├── __init__.py
│   ├── authors.py       # parse_author_search(html) -> Page[AuthorSummary]; parse_author_profile(html) -> AuthorProfile
│   └── journals.py      # parse_journal_search(html) -> Page[JournalSummary]; parse_journal_profile(html) -> JournalProfile
├── errors.py            # NotFound, ParseError, UpstreamUnavailable → dipetakan ke ToolError
└── tools/
    ├── authors.py       # tool tipis: validasi input → SintaClient → parser → model
    └── journals.py
tests/
├── fixtures/            # HTML asli dari 1.1
├── test_parsers_*.py    # tes unit murni, tanpa jaringan
├── test_tools.py        # fastmcp.Client in-memory + respx (mock httpx)
├── test_security.py     # SSRF, validasi input
└── test_live.py         # @pytest.mark.live: canary terhadap SINTA asli (tidak jalan di CI biasa)
```

Pemisahan **parser murni ↔ I/O ↔ tool** adalah inti refaktor. Parser bisa dites cepat dan deterministik. Saat SINTA berubah, perbaikannya cukup di satu modul parser beserta fixture-nya.

### 1.3 Lapisan HTTP (`http.py`)

| Aspek | Spesifikasi |
|---|---|
| Klien | Satu `httpx.AsyncClient` yang dibuat di *lifespan* FastMCP dan ditutup saat shutdown |
| Identitas | `User-Agent: sinta-mcp-server/{versi} (+https://github.com/lightnet19/sinta-mcp-server)` (S-05) |
| Retry | Maksimal 3 kali untuk error koneksi, 429, dan 5xx, dengan *exponential backoff* plus jitter; hormati `Retry-After` |
| Batas beban | `asyncio.Semaphore(2)` dan jeda minimal ±1 detik antar-permintaan ke host yang sama |
| Cache | TTL di memori (mis. `cachetools.TTLCache`, 512 entri, 1–6 jam). Tanpa cache persisten ke disk secara default, karena menyangkut data pribadi (S-10) |
| Keamanan | `resolve_sinta_url` dari Fase 0; cek host setelah *redirect*; batas ukuran respons (mis. 5 MB) |
| Parser | `BeautifulSoup(html, "lxml")` (S-09) |

### 1.4 Pengujian dan CI

- **Dev dependencies** (`[project.optional-dependencies] dev` atau `[dependency-groups]`): `pytest`, `pytest-asyncio`, `respx`, `ruff`, `mypy`, `types-beautifulsoup4` bila perlu.
- **GitHub Actions `ci.yml`** (setiap push/PR): `ruff check`, `ruff format --check`, `mypy --strict sinta_mcp_server`, `pytest -m "not live"`, `python -m build`, lalu *smoke test* wheel (`pip install dist/*.whl && timeout 3 sinta-mcp-server < /dev/null`, dengan status keluar yang wajar).
- **Matriks:** Python 3.10–3.13 × versi mayor FastMCP yang didukung (S-08). Batasi `fastmcp>=3,<5` sampai matriks hijau.
- **`canary.yml`** (cron mingguan dan `workflow_dispatch`): jalankan `pytest -m live`. Bila gagal, otomatis buka issue berlabel `sinta-berubah`.
- **Target cakupan:** parser ≥ 90%, keseluruhan ≥ 80%.

### 1.5 Penghapusan *fallback* heuristik (T-03)

Ganti semua *fallback* teks acak dengan hasil berstatus:

```json
{"status": "parse_failed", "items": [], "message": "Struktur halaman SINTA tidak dikenali; kemungkinan situs berubah. Laporkan di https://github.com/lightnet19/sinta-mcp-server/issues"}
```

Status `not_found` dipakai bila halaman valid tetapi hasilnya nol. Penanda keduanya diambil dari fixture "nol hasil".

---

## Fase 2 — Desain Tool MCP (`0.3.0`)

### 2.1 Kontrak tool target

| Tool (baru) | Input | Output | Pengganti |
|---|---|---|---|
| `sinta_search_authors` | `query: str` (≥ 2 karakter; nama/NIDN/SINTA ID), `page: int = 1`, `limit: int = 10` (≤ 25) | `Page[AuthorSummary]` | `sinta_search_dosen` |
| `sinta_get_author` | `sinta_id: int` | `AuthorProfile` | `sinta_detail_dosen` |
| `sinta_search_journals` | `query: str = ""`, `accreditation: Literal["S1",…,"S6"] \| None`, `page`, `limit` | `Page[JournalSummary]` | `sinta_search_jurnal` |
| `sinta_get_journal` | `sinta_id: int` | `JournalProfile` | `sinta_detail_journal` |

Tool lama dipertahankan sebagai **alias yang deprecated** selama satu versi minor, dengan peringatan di deskripsinya, lalu dihapus di `1.0.0`. Menerima `sinta_id` alih-alih URL sekaligus menutup kelas masalah K-02 secara struktural.

### 2.2 Skema data (indikatif; finalisasi setelah Fase 1.1)

```python
class AuthorSummary(BaseModel):
    sinta_id: int
    name: str
    affiliation: str | None
    study_program: str | None
    sinta_score_overall: float | None
    sinta_score_3yr: float | None
    profile_url: HttpUrl

class AuthorProfile(AuthorSummary):
    subjects: list[str] = []
    scopus_h_index: int | None
    gscholar_h_index: int | None
    # skor per sumber (Scopus, GScholar, WoS, Garuda) bila tersedia
    metrics: dict[str, dict[str, float | int]] = {}
    retrieved_at: datetime          # stempel waktu: data SINTA berubah tiap pembaruan

class JournalSummary(BaseModel):
    sinta_id: int
    title: str
    accreditation: Literal["S1","S2","S3","S4","S5","S6"] | None
    p_issn: str | None
    e_issn: str | None
    affiliation: str | None
    profile_url: HttpUrl

class Page(BaseModel, Generic[T]):
    status: Literal["ok", "not_found", "parse_failed"]
    query: dict[str, Any]           # filter yang benar-benar diterapkan (T-05)
    page: int
    total: int | None
    items: list[T]
    source_url: HttpUrl
```

Kunci output memakai bahasa Inggris snake_case (R-01) agar konsisten dengan ekosistem MCP dan mudah digabung dengan OpenAlex/ORCID. Deskripsi tool dan pesan tetap berbahasa Indonesia, karena itulah bahasa pengguna sasaran.

### 2.3 Kualitas antarmuka bagi LLM

- **Deskripsi tool** (S-02) menjawab tiga hal: *kapan dipakai*, *apa yang dikembalikan*, dan *keterbatasannya*. Contoh untuk `sinta_get_author`: "Ambil profil lengkap dosen dari SINTA berdasarkan SINTA ID (angka dari hasil `sinta_search_authors`). Mengembalikan skor SINTA, h-index per sumber, dan bidang keilmuan. Data mengikuti pembaruan SINTA dan dapat tertinggal dari profil aslinya."
- **Annotations** (S-03): `readOnlyHint=True`, `openWorldHint=True`, `idempotentHint=True`.
- **Structured output** (S-01): kembalikan model Pydantic agar FastMCP menghasilkan `outputSchema` dan `structuredContent`.
- **Tes kontrak:** *snapshot* hasil `list_tools()` disimpan di repo agar perubahan skema tidak terjadi tanpa disadari.

---

## Fase 3 — Fitur Bernilai Tinggi (`0.4.x`)

Diurutkan menurut manfaat untuk pengguna sasaran (dosen, pengelola jurnal, prodi), dengan mempertimbangkan biaya.

| Prioritas | Fitur | Nilai guna | Catatan |
|---|---|---|---|
| 1 | `sinta_get_author_publications(sinta_id, source="scopus"\|"gscholar"\|"garuda"\|"wos", page)` | Bahan BKD, kenaikan jabatan, laporan akreditasi | Menggantikan `sinta_search_artikel` yang lemah dasarnya |
| 2 | `sinta_search_affiliations` dan `sinta_get_affiliation` | Profil institusi dan peringkat PT | Berguna untuk borang akreditasi |
| 3 | Daftar jurnal per peringkat dan subjek, dengan paginasi penuh | Pemilihan jurnal sasaran | Hormati batas beban |
| 4 | Penggabungan dengan OpenAlex/Crossref berdasarkan DOI (opsional) | Metadata publikasi yang lebih andal | Bisa sebagai tool terpisah `sinta_enrich_publication`; tetap opsional |
| 5 | MCP *resources* (`sinta://author/{id}`) dan *prompts* (mis. "ringkas profil untuk BKD") | Ergonomi di klien yang mendukung | Setelah tool stabil |
| 6 | Transport HTTP (streamable-http) untuk *deployment* jarak jauh | Pemakaian bersama di tingkat prodi | **Hanya** setelah guard SSRF, rate limit, dan autentikasi siap |

---

## Fase 4 — Rilis dan Tata Kelola (berjalan paralel)

| Tugas | Detail |
|---|---|
| CHANGELOG | Format *Keep a Changelog*; SemVer; entri untuk 0.1.0, 0.1.1 (catatan entry point rusak), dan 0.1.2 |
| Rilis otomatis | `release.yml` dipicu tag `v*`: build, terbit ke PyPI via **Trusted Publishing (OIDC)** tanpa token tersimpan, buat GitHub Release, lalu `mcp-publisher publish` ke Registry |
| Sinkronisasi versi | Tes CI yang memastikan versi di `__init__.py`, wheel, dan `server.json` sama |
| SECURITY.md | Kanal pelaporan kerentanan privat (GitHub Security Advisories) |
| CODE_OF_CONDUCT | Contributor Covenant 2.1 lengkap beserta atribusinya (R-05) |
| Identitas git | `git config user.name/email` yang benar; `.mailmap` untuk commit `Ubuntu <ubuntu@localhost…>` (R-06) |
| README | Tabel tool sesuai kontrak baru, contoh output nyata, keterbatasan data, bagian *Penggunaan yang bertanggung jawab* dan *disclaimer* (data mengikuti SINTA dan tidak resmi; S-10), serta troubleshooting |
| Repositori GitHub | Topik (`mcp`, `sinta`, `indonesia`, `scholarly`), deskripsi, *branch protection* untuk `main` (CI wajib hijau) |
| CONTRIBUTING | Cara menjalankan tes, merekam fixture baru, dan menangani issue `sinta-berubah` |
| `.gitignore` | Tambahkan `.venv/`, `.pytest_cache/`, `.mypy_cache/`, `.ruff_cache/`, `.coverage` |

---

## 5. Register Risiko

| Risiko | Kemungkinan | Dampak | Mitigasi |
|---|---|---|---|
| SINTA mengubah template atau domain | Tinggi | Tinggi | Parser modular, fixture, canary mingguan, `BASE_URL` bisa diatur lewat env |
| SINTA memblokir scraper (WAF, rate limit) | Sedang | Tinggi | UA jujur, cache, semaphore, jeda; komunikasikan dengan pengelola SINTA bila skala pemakaian membesar |
| Konten utama ternyata dirender JS | Sedang | Sedang | Cari endpoint XHR/JSON lebih dulu; Playwright sebagai opsi tambahan |
| *Breaking change* FastMCP/MCP SDK | Sedang | Sedang | Batas atas versi, matriks CI, Dependabot |
| Pengguna menganggap data sebagai sumber resmi | Sedang | Sedang | `retrieved_at`, `source_url`, dan disclaimer di README serta deskripsi tool |
| Perubahan nama tool memutus pengguna lama | Rendah | Rendah | Alias deprecated selama satu versi minor dan catatan migrasi di CHANGELOG |

## 6. Indikator Keberhasilan

| Indikator | Target `0.2.0` | Target `1.0.0` |
|---|---|---|
| Entry point berjalan di CI (smoke test wheel) | 100% | 100% |
| Cakupan tes parser | ≥ 90% | ≥ 90% |
| Temuan `ruff` / error `mypy --strict` | 0 / 0 | 0 / 0 |
| Tool yang mengembalikan *structured output* | — | 100% |
| Canary live hijau berturut-turut | 2 minggu | 8 minggu |
| Waktu deteksi perubahan SINTA → issue | ≤ 7 hari | ≤ 7 hari |
| Waktu rata-rata perbaikan parser setelah canary gagal | — | ≤ 7 hari |

## 7. Urutan Eksekusi yang Disarankan (ringkas)

1. **Hari 1–2:** Fase 0 lengkap, rilis `0.1.2`, lalu *yank* `0.1.1`.
2. **Minggu 1:** 1.1 (verifikasi SINTA dan fixture), lalu keputusan arsitektur.
3. **Minggu 1–2:** 1.2–1.5 (refaktor, tes, CI, canary), rilis `0.2.0`.
4. **Minggu 3–4:** Fase 2 (kontrak tool baru, structured output, alias deprecated), rilis `0.3.0`.
5. **Bulan 2:** Fase 3 secara bertahap; Fase 4 berjalan sejak minggu 1. Rilis `1.0.0` setelah canary hijau 8 minggu dan alias lama dihapus.
