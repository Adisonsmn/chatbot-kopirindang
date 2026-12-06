# Arsitektur

> Placeholder. Ganti dengan diagram final (export PNG ke `docs/architecture.png` untuk README & laporan).

```mermaid
flowchart LR
    U[Karyawan via Telegram] -->|webhook| API[FastAPI /telegram/webhook]
    API --> G[LangGraph agent]
    G --> R{Router}
    R -->|rag| RAG[RAG retriever]
    R -->|sql| SQL[SQL tools]
    R -->|both| RAG & SQL
    R -->|none| ANS
    RAG --> V[(PostgreSQL + pgvector\nembedding PDF RDG-01..05)]
    SQL --> DB[(PostgreSQL\nproduk, pelanggan, transaksi)]
    RAG --> ANS[Answer node\nLLM Sumopod]
    SQL --> ANS
    G <--> M[(Memory per chat_id\ncheckpointer)]
    ANS --> API --> U
```
