"""Router: memilih rag / sql / both / none.

Utama: LLM structured output (melihat riwayat percakapan, jadi pertanyaan lanjutan
seperti "Kalau outlet Dago saja?" ikut topik sebelumnya).
Cadangan: kata kunci, dipakai bila LLM gagal. Kata kunci di luar cakupan (stok, laba,
gaji, franchise) selalu dicek lebih dulu supaya tidak pernah dijawab dengan karangan.
"""

import logging
from typing import Literal

from langchain_core.messages import AnyMessage, SystemMessage
from pydantic import BaseModel, Field

from app.agent.prompts import ROUTER_PROMPT

log = logging.getLogger(__name__)

Route = Literal["rag", "sql", "both", "none"]

_SQL_HINTS = ("omzet", "transaksi", "terlaris", "penjualan", "riwayat", "poin", "mbr-", "berapa")
_RAG_HINTS = ("sop", "jam", "buka", "tutup", "kebijakan", "refund", "promo", "member", "tukar", "katalog")
_OUT_OF_SCOPE = ("stok", "laba", "gaji", "franchise")


class RouteDecision(BaseModel):
    """Sumber data yang dipakai untuk menjawab."""

    route: Route = Field(description="rag, sql, both, atau none")


def is_out_of_scope(question: str) -> bool:
    q = question.lower()
    return any(w in q for w in _OUT_OF_SCOPE)


def route(question: str) -> Route:
    """Router kata kunci (cadangan, juga dipakai di tes tanpa LLM)."""
    q = question.lower()
    if is_out_of_scope(q):
        return "none"
    sql = any(w in q for w in _SQL_HINTS)
    rag = any(w in q for w in _RAG_HINTS)
    if sql and rag:
        return "both"
    if sql:
        return "sql"
    return "rag"


def route_llm(messages: list[AnyMessage]) -> Route:
    """Router LLM dengan riwayat percakapan; jatuh ke kata kunci bila gagal."""
    question = messages[-1].content
    if is_out_of_scope(question):
        return "none"
    try:
        from app.agent.llm import get_llm

        llm = get_llm().with_structured_output(RouteDecision, method="function_calling")
        decision = llm.invoke([SystemMessage(ROUTER_PROMPT), *messages])
        return decision.route
    except Exception:
        log.exception("Router LLM gagal, pakai kata kunci")
        return route(question)
