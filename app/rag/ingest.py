"""Ingest PDF di data/pdf ke pgvector.

Jalankan: python -m app.rag.ingest

TODO (Anggota A):
- Load PDF per halaman (PyPDFLoader) dan simpan metadata: kode dokumen (RDG-0x),
  judul, nomor halaman PDF (1-based).
- Tentukan strategi chunking (ukuran, overlap) dan catat alasannya untuk laporan.
- Embedding via Sumopod (OpenAIEmbeddings dengan base_url Sumopod).
- Simpan ke PGVector (langchain-postgres), collection mis. "kopi_rindang_docs".
"""

from pathlib import Path

PDF_DIR = Path(__file__).resolve().parents[2] / "data" / "pdf"
COLLECTION_NAME = "kopi_rindang_docs"


def ingest() -> None:
    pdfs = sorted(PDF_DIR.glob("*.pdf"))
    if not pdfs:
        print(f"Belum ada PDF di {PDF_DIR}")
        return
    raise NotImplementedError("TODO: implementasi ingest PDF ke pgvector")


if __name__ == "__main__":
    ingest()
