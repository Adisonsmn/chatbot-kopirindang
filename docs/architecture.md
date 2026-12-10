# Arsitektur

## Gambaran umum

```mermaid
flowchart LR
    U[Karyawan via Telegram] -->|HTTPS webhook + secret token| C[Caddy :443\nLet's Encrypt]
    C --> API[FastAPI /telegram/webhook]
    API -->|/start /bantuan /contoh /reset| CMD[Balasan command]
    API -->|pertanyaan| G[LangGraph agent]
    G --> R{Router LLM\n+ cadangan kata kunci}
    R -->|rag| RAG[Retriever\nquery rewriting + top-k]
    R -->|sql| SQL[Node SQL\nLLM tool calling]
    R -->|both| RAG & SQL
    R -->|none| ANS
    RAG --> V[(pgvector\n61 potongan PDF RDG-01..05)]
    SQL --> DB[(PostgreSQL read-only\nproduk, pelanggan, transaksi)]
    RAG --> ANS[Node answer\nLLM + sitasi tervalidasi]
    SQL --> ANS
    G <--> M[(PostgresSaver\nriwayat per chat_id)]
    ANS --> API --> U
```

Semua komponen berjalan di satu VM Azure (Ubuntu 24.04, `Standard_B2als_v2`, region East Asia) dengan `docker compose`:
`caddy` (reverse proxy HTTPS), `app` (FastAPI + agent), dan `db` (PostgreSQL 16 + pgvector). Hanya port 80/443
yang terbuka ke internet; Caddy hanya meneruskan `/health` dan `/telegram/webhook`.

## Workflow agent (`app/agent/graph.py`)

`START → router → {rag | sql | rag+sql paralel | none} → answer → END`

| Node | Tugas |
|---|---|
| `router` | LLM structured output memilih `rag` / `sql` / `both` / `none` dengan melihat riwayat chat (pertanyaan lanjutan ikut topik sebelumnya). Kata kunci di luar cakupan (stok, laba, gaji, franchise) langsung `none`; bila LLM gagal, dipakai router kata kunci. Konteks giliran sebelumnya dikosongkan. |
| `rag` | `retrieve(pertanyaan, k=6)` dari modul A: query rewriting oleh LLM, lalu similarity search di pgvector. Potongan diberi label `[RDG-0X, hal. N]`. |
| `sql` | LLM memilih tool dan mengisi parameter (bulan, outlet, member) dari pertanyaan + riwayat, lalu memanggil fungsi modul B: `rekap_penjualan`, `penjualan_per_outlet`, `riwayat_member`, `produk_terlaris`. Hasil berupa JSON angka mentah. |
| `answer` | LLM menyusun jawaban dari `SYSTEM_PROMPT` + konteks + riwayat. Bila ada dokumen, keluaran terstruktur (jawaban + sumber); sumber dicek terhadap label potongan yang benar-benar diambil lalu ditulis sebagai `Sumber: (RDG-0X, hal. N)`. Untuk pertanyaan penukaran poin, tabel hadiah diekstrak LLM dari dokumen lalu jumlah hadiah dan sisa poin dihitung di Python. Sisa Markdown dibuang karena Telegram dikirim sebagai teks biasa. Route `none` dijawab dengan pesan tetap "tidak tersedia". |

## Memory

`PostgresSaver` (langgraph-checkpoint-postgres) menyimpan state per `thread_id` = `chat_id` Telegram di PostgreSQL,
jadi riwayat tetap ada setelah container restart. Ke LLM hanya dikirim 10 pesan terakhir. `/reset` menghapus thread
chat tersebut. Bila database tidak bisa dihubungi saat start, agent jatuh ke `MemorySaver` (in-process).

## Keamanan

- Webhook memeriksa header `X-Telegram-Bot-Api-Secret-Token`; tanpa secret yang benar → 403.
- Tool SQL memakai user `chatbot_ro` (hanya `SELECT` pada 3 tabel), transaksi `READ ONLY`, dan query berparameter.
- Log `httpx` dibatasi ke WARNING supaya URL Bot API (berisi token) tidak tercatat.
- `.env` tidak masuk git maupun image Docker; image hanya berisi PDF, bukan dataset SQL/CSV.
