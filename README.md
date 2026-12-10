# Kopi Rindang Business & Data Assistant

Chatbot Telegram untuk karyawan dan pengelola Kopi Rindang (jaringan kedai kopi fiktif, 3 outlet di Bandung). Bot menjawab pertanyaan dari dokumen internal perusahaan (RAG) dan merangkum data penjualan dari PostgreSQL (SQL).

Final Project AI Engineering Study Group, Big Data Lab Telkom University. Study Case 2, Kelompok 2.

## Anggota

| Nama | Peran |
|---|---|
| Adison Simanullang | C: agent LangGraph, Telegram, deploy, README |
| Nahdah Runa Musyaffa | A: RAG (ingest PDF, retrieval) |
| Nadya Aliyya Azahra | B: SQL (database, tool query) |

Pembagian modul: **A** RAG (`app/rag`), **B** SQL (`app/sql`), **C** agent, Telegram, deploy (`app/agent`, `app/telegram`).

## Gambaran proyek

Karyawan dan pengelola Kopi Rindang sering perlu mencari aturan di dokumen internal (SOP, membership, refund) dan
angka penjualan (omzet, transaksi per outlet, riwayat member). Informasi itu tersebar di 5 PDF dan database POS.
Bot ini menjawab keduanya lewat satu chat Telegram: jawaban dari dokumen selalu menyebut kode dokumen dan halaman,
angka dari database dihitung persis sesuai aturan bisnis (hanya transaksi selesai, nota unik), dan pertanyaan di luar
data dijawab "tidak tersedia" tanpa mengarang. Arsitektur lengkap: [`docs/architecture.md`](docs/architecture.md).

## Fitur

- [x] RAG: jawaban dari 5 PDF (RDG-01 s.d. RDG-05) dengan sumber dan nomor halaman
- [x] SQL: riwayat member, omzet per bulan, transaksi per outlet, produk terlaris
- [x] Prompt engineering: peran, aturan sumber, format jawaban
- [x] Memory: pertanyaan lanjutan dalam chat yang sama (PostgresSaver, tahan restart)
- [x] Router: RAG, SQL, atau keduanya (LLM + cadangan kata kunci)
- [x] Telegram + deployment (Azure VM, HTTPS)
- [ ] _(opsional)_ Google Drive / role akses / ekspor CSV atau grafik

## Teknologi & sumber data

- Python 3.12, FastAPI, Uvicorn
- LangChain, LangGraph
- PostgreSQL 16 + pgvector
- LLM & embedding: Sumopod (API OpenAI-compatible)
- Telegram Bot API (webhook)
- Data: 5 PDF internal Kopi Rindang (32 halaman) dan dataset PostgreSQL dummy (produk 30, pelanggan 60, transaksi 866 baris). Lihat `data/README.md`.

## Struktur

```
app/
  main.py          FastAPI: /health, router Telegram
  config.py        Settings dari .env
  agent/           LangGraph graph, router, memory, prompt, LLM Sumopod
  rag/             ingest PDF -> pgvector, retriever
  sql/             koneksi DB, tool query penjualan
  telegram/        webhook + klien Bot API
data/pdf, data/sql bahan RAG dan dataset (tidak di-commit)
db/init/           SQL init Postgres (pgvector, schema, seed)
docs/              diagram arsitektur
scripts/           set_webhook
tests/             tes + 10 skenario uji
```

## Cara menjalankan

```bash
cp .env.example .env          # isi SUMOPOD_API_KEY, TELEGRAM_BOT_TOKEN, dll.
# taruh PDF di data/pdf/ dan schema/seed di db/init/ (10_schema.sql, 20_seed.sql)
docker compose up -d --build
curl localhost:8000/health    # {"status":"ok"}

docker compose exec app python -m app.rag.ingest   # embed PDF ke pgvector
```

Hubungkan ke Telegram (butuh URL publik, mis. ngrok saat development):

```bash
ngrok http 8000               # isi PUBLIC_BASE_URL dengan URL https-nya
docker compose exec app python -m scripts.set_webhook
```

Produksi (server dengan domain publik; Caddy mengurus HTTPS):

```bash
# .env server: POSTGRES_HOST=db, PUBLIC_BASE_URL=https://<domain>, DOMAIN=<domain>
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.yml -f docker-compose.prod.yml exec app python -m app.rag.ingest
docker compose -f docker-compose.yml -f docker-compose.prod.yml exec app python -m scripts.set_webhook
```

`set_webhook` juga mendaftarkan menu command dan deskripsi bot dari `app/telegram/commands.py`.
User database read-only untuk bot dibuat dengan `db/readonly_user.sql`, lalu isi `POSTGRES_RO_USER` dan
`POSTGRES_RO_PASSWORD` di `.env`.

Tanpa Docker (development):

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
docker compose up -d db       # hanya database; set POSTGRES_HOST=localhost di .env
uvicorn app.main:app --reload
pytest
```

## Cara mencoba bot

Buka [@RindangOpsBot](https://t.me/RindangOpsBot) di Telegram, ketik `/start`.

| Command | Fungsi |
|---|---|
| `/start` | Sapaan dan ringkasan kemampuan bot |
| `/bantuan` | Cara bertanya, sumber data, dan batasan |
| `/contoh` | Contoh pertanyaan |
| `/reset` | Hapus konteks percakapan |

Contoh pertanyaan:

- Jam berapa outlet Dago tutup?
- Bagaimana kebijakan refund jika pesanan salah?
- Berapa omzet Oktober 2026? → lalu: Kalau outlet Dago saja?
- Apa 5 produk terlaris Agustus-Oktober 2026?
- Berapa poin Rina dan bisa ditukar apa saja?

Hasil 10 skenario uji ada di [`tests/scenarios.md`](tests/scenarios.md).

## Keterbatasan

- Data simulasi: periode transaksi 1 Agustus – 31 Oktober 2026 saja.
- Database tidak punya data stok, biaya, atau laba; bot tidak bisa menjawab sisa stok maupun laba.
- Informasi di luar dokumen (mis. gaji karyawan, franchise) tidak tersedia.
- Tidak ada login / role pengguna (kecuali dikerjakan sebagai fitur opsional).
- Jawaban bergantung pada LLM (`gpt-4o-mini`), jadi susunan kalimat bisa sedikit berbeda tiap kali; angka diambil langsung dari hasil query, dan sitasi dokumen divalidasi oleh kode.
- Retrieval memakai similarity search murni: untuk pertanyaan jam Dago, halaman yang benar baru di peringkat 4, sehingga agent mengambil 6 potongan. Pertanyaan yang sangat mirip dengan riwayat revisi dokumen bisa mengutip halaman revisi.
- Router di luar cakupan memakai daftar kata kunci (stok, laba, gaji, franchise) sebagai pengaman; topik di luar cakupan lain bergantung pada router LLM.
- Saldo poin member adalah posisi 31 Oktober 2026 (tidak diperbarui).
- Server demo berupa satu VM Azure; bila VM dimatikan untuk menghemat kredit, bot tidak membalas.

## Keamanan

Jangan commit `.env`, API key, token, atau password. Semua kredensial lewat environment variable; contoh ada di `.env.example`.
