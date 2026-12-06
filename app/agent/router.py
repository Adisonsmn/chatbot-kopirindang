"""Router: memilih rag / sql / both / none.

Versi awal berbasis kata kunci supaya alur bisa dites tanpa LLM.
TODO (Anggota C): ganti/lengkapi dengan LLM structured output.
"""

from typing import Literal

Route = Literal["rag", "sql", "both", "none"]

_SQL_HINTS = ("omzet", "transaksi", "terlaris", "penjualan", "riwayat", "poin", "mbr-", "berapa")
_RAG_HINTS = ("sop", "jam", "buka", "tutup", "kebijakan", "refund", "promo", "member", "tukar", "katalog")
_OUT_OF_SCOPE = ("stok", "laba", "gaji", "franchise")


def route(question: str) -> Route:
    q = question.lower()
    if any(w in q for w in _OUT_OF_SCOPE):
        return "none"
    sql = any(w in q for w in _SQL_HINTS)
    rag = any(w in q for w in _RAG_HINTS)
    if sql and rag:
        return "both"
    if sql:
        return "sql"
    if rag:
        return "rag"
    return "rag"
