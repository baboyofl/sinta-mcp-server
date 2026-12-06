# Sumber Data: SINTA

Server ini membaca halaman publik `https://sinta.kemdiktisaintek.go.id` (scraping). SINTA bukan API
publik yang stabil, sehingga parser harus selalu dicocokkan dengan HTML aslinya.

## Status verifikasi (per Fase 1)

| Item | Status |
|---|---|
| Selector `.author-item`, `.profile-name`, `.score-box`, `.pub-item`, `.journal-item` | **Belum terverifikasi** (warisan rilis awal) |
| Konten dirender JavaScript atau HTML statis | **Belum diketahui** (klaim di README belum dibuktikan) |
| Parameter `accreditation`, `year_from`, `year_to`, `search=article` | **Belum terverifikasi** |
| Endpoint `/publications` (pencarian artikel global) | **Belum terverifikasi** keberadaannya |
| Pola URL profil (`/authors/profile/{id}`, `/journals/profile/{id}`) | **Belum terverifikasi** |
| `robots.txt` dan ketentuan penggunaan | **Belum dibaca** |

Pengembangan di sandbox tanpa akses ke SINTA tidak bisa mengisi tabel ini. Lakukan prosedur berikut dari
mesin yang bisa mengakses SINTA.

## Prosedur verifikasi (tugas 1.1)

1. Baca `https://sinta.kemdiktisaintek.go.id/robots.txt` dan ketentuan penggunaan; catat di bawah.
2. Pasang proyek (`pip install -e ".[dev]"`) lalu rekam halaman:
   ```bash
   python scripts/record_fixtures.py \
     author_search "/authors?q=ahmad" \
     author_search_kosong "/authors?q=zzzzqqqq" \
     journal_search "/journals?q=pendidikan" \
     journal_search_s2 "/journals?q=pendidikan&accreditation=S2" \
     author_profile "/authors/profile/<SINTA_ID>" \
     journal_profile "/journals/profile/<ID>"
   ```
   Skrip mencetak ukuran halaman, jumlah `<script>`, teks terlihat, kelas CSS teratas, pola `href`, dan
   jumlah kecocokan selector warisan. Peringatan "teks sangat sedikit" berarti konten dirender JS.
3. Bila konten dirender JS, buka tab Network di browser dan cari endpoint XHR/JSON; endpoint JSON lebih stabil
   daripada DOM. Playwright hanya sebagai opsi terakhir (dependensi opsional).
4. Cek apakah filter akreditasi benar-benar menyempitkan hasil (bandingkan `journal_search` dan `journal_search_s2`).
5. Tinjau fixture rekaman, buang data pribadi yang tidak perlu, lalu commit ke `tests/fixtures/recorded/`.
6. Perbarui selector di `sinta_mcp_server/parsers/`, ubah `SELECTORS_VERIFIED = True`, ganti tes parser agar memakai
   fixture rekaman, dan perbarui tabel di atas.
7. Jalankan `pytest -m live`. Jika lulus, canary mingguan akan menjaga kecocokannya.

## Catatan robots.txt / ketentuan

_(isi setelah dibaca)_

## Perilaku server terhadap SINTA

- `User-Agent` jujur dengan tautan repositori.
- Jeda minimal 1 detik antar-permintaan (`SINTA_MCP_MIN_INTERVAL`), maksimal 2 permintaan paralel.
- Cache memori 1 jam (`SINTA_MCP_CACHE_TTL`); tidak ada penyimpanan ke disk.
- Retry maksimal 3 kali untuk 429/5xx/kegagalan koneksi, dengan backoff eksponensial dan hormat pada `Retry-After`.
- Batas ukuran respons 5 MB; hanya host SINTA yang boleh diakses, termasuk setelah redirect.
