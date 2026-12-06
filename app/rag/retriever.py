"""Retrieval dokumen untuk dipakai node RAG di agent.

TODO (Anggota A): ganti stub dengan PGVector retriever + jawaban ber-sitasi.
"""

from dataclasses import dataclass


@dataclass
class Evidence:
    doc_code: str  # mis. "RDG-02"
    title: str
    page: int  # nomor halaman PDF (1-based)
    text: str


def retrieve(query: str, k: int = 4) -> list[Evidence]:
    """Kembalikan potongan dokumen paling relevan beserta sumber & halaman."""
    return []  # stub
