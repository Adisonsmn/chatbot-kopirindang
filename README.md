# Kopi Rindang Business & Data Assistant

Chatbot Telegram untuk karyawan dan pengelola Kopi Rindang (jaringan kedai kopi fiktif, 3 outlet di Bandung). Bot menjawab pertanyaan dari dokumen internal perusahaan (RAG) dan merangkum data penjualan dari PostgreSQL (SQL).

Final Project AI Engineering Study Group, Big Data Lab Telkom University. Study Case 2, Kelompok 2.

## Anggota

| Nama | Peran |
|---|---|
| Adison Simanullang | _TBD_ |
| Nahdah Runa Musyaffa | _TBD_ |
| Nadya Aliyya Azahra | _TBD_ |

Pembagian modul: **A** RAG (`app/rag`), **B** SQL (`app/sql`), **C** agent, Telegram, deploy (`app/agent`, `app/telegram`).

## Gambaran proyek

_TODO: ringkasan masalah, pengguna, tujuan._

## Fitur

- [ ] RAG: jawaban dari 5 PDF (RDG-01 s.d. RDG-05) dengan sumber dan nomor halaman
- [ ] SQL: riwayat member, omzet per bulan, transaksi per outlet, produk terlaris
- [ ] Prompt engineering: peran, aturan sumber, format jawaban
- [ ] Memory: pertanyaan lanjutan dalam chat yang sama
- [ ] Router: RAG, SQL, atau keduanya
- [ ] Telegram + deployment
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

Tanpa Docker (development):

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
docker compose up -d db       # hanya database; set POSTGRES_HOST=localhost di .env
uvicorn app.main:app --reload
pytest
```

## Cara mencoba bot

_TODO: username bot, contoh pertanyaan. Lihat `tests/scenarios.md`._

## Keterbatasan

- Data simulasi: periode transaksi 1 Agustus – 31 Oktober 2026 saja.
- Database tidak punya data stok, biaya, atau laba; bot tidak bisa menjawab sisa stok maupun laba.
- Informasi di luar dokumen (mis. gaji karyawan, franchise) tidak tersedia.
- Tidak ada login / role pengguna (kecuali dikerjakan sebagai fitur opsional).
- _TODO: tambahkan keterbatasan dari hasil pengujian._

## Keamanan

Jangan commit `.env`, API key, token, atau password. Semua kredensial lewat environment variable; contoh ada di `.env.example`.
