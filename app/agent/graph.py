"""Graph LangGraph: router -> (rag | sql | both | none) -> answer.

thread_id = chat_id Telegram; riwayat disimpan checkpointer (PostgresSaver), jadi
pertanyaan lanjutan ("Kalau outlet Dago saja?") memakai konteks pesan sebelumnya.
"""

import json
import logging
import re
from functools import lru_cache
from typing import Annotated, TypedDict

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from pydantic import BaseModel, Field

from app.agent.llm import get_llm
from app.agent.memory import get_checkpointer
from app.agent.prompts import SQL_PROMPT, SYSTEM_PROMPT
from app.agent.router import Route, route_llm
from app.agent.sql_tools import SQL_TOOLS, TOOLS_BY_NAME

log = logging.getLogger(__name__)

HISTORY_LIMIT = 10  # pesan terakhir yang dikirim ke LLM (hemat token)
RAG_K = 6  # RDG-02 hal. 2 (jam Dago) baru muncul di peringkat 4-5 dari similarity search

NOT_AVAILABLE = (
    "Maaf, informasi tersebut tidak tersedia di dokumen maupun data penjualan Kopi Rindang. "
    "Data penjualan hanya mencakup transaksi 1 Agustus - 31 Oktober 2026, tanpa data stok, "
    "biaya, laba, atau gaji."
)


class AgentState(TypedDict, total=False):
    messages: Annotated[list[AnyMessage], add_messages]
    route: Route
    rag_context: str
    sql_context: str


def _history(state: AgentState) -> list[AnyMessage]:
    return state["messages"][-HISTORY_LIMIT:]


def router_node(state: AgentState) -> AgentState:
    # konteks giliran sebelumnya dikosongkan supaya tidak terbawa ke jawaban baru
    return {"route": route_llm(_history(state)), "rag_context": "", "sql_context": ""}


def rag_node(state: AgentState) -> AgentState:
    from app.rag.retriever import retrieve

    question = state["messages"][-1].content
    evidence = retrieve(question, k=RAG_K)
    seen, parts = set(), []
    for e in evidence:
        key = (e.doc_code, e.page, e.text)
        if key in seen:
            continue
        seen.add(key)
        parts.append(f"[{e.doc_code}, hal. {e.page}] {e.title}\n{e.text}")
    return {"rag_context": "\n\n---\n\n".join(parts) or "(tidak ada potongan dokumen yang relevan)"}


def sql_node(state: AgentState) -> AgentState:
    llm = get_llm().bind_tools(SQL_TOOLS)
    msg = llm.invoke([SystemMessage(SQL_PROMPT), *_history(state)])
    results = []
    for call in msg.tool_calls:
        fn = TOOLS_BY_NAME.get(call["name"])
        try:
            out = fn.invoke(call["args"]) if fn else {"error": f"tool {call['name']} tidak dikenal"}
        except Exception as exc:  # jangan sampai satu query gagal menjatuhkan jawaban
            log.exception("Tool SQL %s gagal", call["name"])
            out = {"error": type(exc).__name__}
        results.append({"tool": call["name"], "argumen": call["args"], "hasil": out})
    if not results:
        return {"sql_context": "(tidak ada query database yang dijalankan)"}
    return {"sql_context": json.dumps(results, ensure_ascii=False, default=str)}


def answer_node(state: AgentState) -> AgentState:
    if state.get("route") == "none":
        return {"messages": [AIMessage(content=NOT_AVAILABLE)]}

    # dokumen ditaruh terakhir, dekat instruksi sitasi, supaya tidak tenggelam oleh JSON
    context = []
    if state.get("sql_context"):
        context.append(f"HASIL QUERY DATABASE (JSON):\n{state['sql_context']}")
    if state.get("rag_context"):
        context.append(f"POTONGAN DOKUMEN:\n{state['rag_context']}")
    if calc := _redemption_calc(state):
        context.append(calc)
    system = SYSTEM_PROMPT + "\n\nKONTEKS:\n" + ("\n\n".join(context) or "(kosong)")
    messages = [SystemMessage(system), *_history(state)]

    if not state.get("rag_context"):
        return {"messages": [AIMessage(content=to_plain(get_llm().invoke(messages).content))]}

    # Ada dokumen: minta jawaban + daftar sumber terstruktur, supaya sitasi selalu muncul
    # (LLM kadang lupa menulis sitasi di teks bebas). Sumber divalidasi terhadap label
    # potongan yang benar-benar diambil, jadi sitasi karangan dibuang.
    # json_schema (bukan function_calling): lewat Sumopod, function_calling sering
    # mengembalikan argumen kosong {} untuk jawaban panjang.
    try:
        out = get_llm().with_structured_output(AnswerWithSources, method="json_schema").invoke(messages)
        if not out.jawaban.strip():
            raise ValueError("jawaban terstruktur kosong")
        text = _with_sources(out.jawaban, out.sumber, state["rag_context"])
    except Exception:
        log.exception("Jawaban terstruktur gagal, pakai teks biasa")
        text = get_llm().invoke(messages).content
    return {"messages": [AIMessage(content=to_plain(_ensure_citation(text, state["rag_context"])))]}


_CITED = re.compile(r"RDG-0\d\D{1,8}?\d")
_WORD = re.compile(r"[a-z]{4,}|\d+")


def _ensure_citation(answer: str, rag_context: str) -> str:
    """Jawaban dokumen wajib bersitasi. Bila LLM tidak menulis sitasi (dan daftar sumber
    kosong/tidak valid), pakai label potongan yang isinya paling banyak sama dengan jawaban."""
    if _CITED.search(answer):
        return answer
    words = set(_WORD.findall(answer.lower()))
    best, score = None, 0
    for chunk in rag_context.split("\n\n---\n\n"):
        m = re.match(r"\[(RDG-0\d, hal\. \d+)\]", chunk)
        if not m:
            continue
        overlap = len(words & set(_WORD.findall(chunk.lower())))
        if overlap > score:
            best, score = m[1], overlap
    if best:
        log.warning("Jawaban tanpa sitasi, ditambahkan sumber %s", best)
        return f"{answer.rstrip()}\n\nSumber: ({best})"
    return answer


class RewardOption(BaseModel):
    hadiah: str = Field(description="Nama hadiah tanpa angka jumlah di depannya, mis. 'minuman kategori Kopi atau Non-Kopi'")
    poin: int = Field(description="Poin yang dibutuhkan untuk 1 hadiah")


class RewardTable(BaseModel):
    """Tabel penukaran poin yang tertulis di potongan dokumen."""

    pilihan: list[RewardOption] = Field(default_factory=list)


def _member_points(sql_context: str) -> tuple[str, int] | None:
    try:
        for r in json.loads(sql_context):
            member = (r.get("hasil") or {}).get("member") or {}
            if isinstance(member.get("poin"), int):
                return member.get("nama", "member"), member["poin"]
    except (ValueError, TypeError, AttributeError):
        pass
    return None


def _redemption_calc(state: AgentState) -> str:
    """Hitung penukaran poin di Python (LLM sesekali salah hitung, mis. memakai sisa poin).

    Hanya jalan bila ada saldo poin member (SQL) dan potongan dokumen (RAG) untuk
    pertanyaan tentang penukaran. LLM cukup mengekstrak tabel hadiah dari dokumen.
    """
    question = state["messages"][-1].content.lower()
    if not ("tukar" in question and state.get("rag_context") and state.get("sql_context")):
        return ""
    points = _member_points(state["sql_context"])
    if not points:
        return ""
    name, saldo = points
    try:
        table = get_llm().with_structured_output(RewardTable, method="json_schema").invoke(
            [SystemMessage("Ekstrak tabel penukaran poin (hadiah dan poin per hadiah) dari teks ini. "
                           "Kosongkan bila tidak ada.\n\n" + state["rag_context"])]
        )
    except Exception:
        log.exception("Ekstraksi tabel penukaran poin gagal")
        return ""
    lines = []
    for o in table.pilihan:
        if o.poin <= 0:
            continue
        n = saldo // o.poin
        lines.append(f"- {o.hadiah} ({o.poin} poin): "
                     + (f"cukup untuk {n}, total {n * o.poin} poin, sisa {saldo - n * o.poin} poin"
                        if n else "poin tidak cukup"))
    if not lines:
        return ""
    return (f"PERHITUNGAN PENUKARAN POIN (dihitung sistem, masing-masing dari saldo penuh "
            f"{saldo} poin milik {name}; pakai angka ini apa adanya, tulis dengan kalimat wajar):\n" + "\n".join(lines))


def to_plain(text: str) -> str:
    """Buang sisa Markdown (Telegram dikirim tanpa parse_mode, jadi ** dan # tampil apa adanya)."""
    text = re.sub(r"\*\*(.+?)\*\*|__(.+?)__", lambda m: m[1] or m[2], text)
    return re.sub(r"(?m)^#{1,6}\s+", "", text).strip()


class AnswerWithSources(BaseModel):
    """Jawaban untuk pengguna beserta sumber dokumen yang dipakai."""

    jawaban: str = Field(
        description="Jawaban lengkap untuk pengguna sesuai semua aturan di instruksi sistem: "
                    "sertakan detail terkait dari bagian dokumen yang sama (mis. jam buka, jam tutup, "
                    "dan last order; syarat dan batas waktu), dan sitasi (RDG-0X, hal. N). "
                    "Teks biasa tanpa Markdown."
    )
    sumber: list[str] = Field(
        default_factory=list,
        description='Label potongan dokumen yang dipakai untuk jawaban, format "RDG-03, hal. 3". '
                    "Kosongkan bila tidak memakai dokumen.",
    )


_LABEL = re.compile(r"RDG-0?(\d)\D+?(\d+)")


def _with_sources(answer: str, sources: list[str], rag_context: str) -> str:
    valid = {m.groups() for m in _LABEL.finditer(" ".join(re.findall(r"^\[(.+?)\]", rag_context, re.M)))}
    cited, seen = [], set()
    for s in sources:
        m = _LABEL.search(s)
        if m and m.groups() in valid and m.groups() not in seen:
            seen.add(m.groups())
            cited.append(f"RDG-0{m[1]}, hal. {m[2]}")
    missing = [c for c in cited if c.replace(" ", "") not in answer.replace(" ", "")]
    if missing:
        answer = f"{answer.rstrip()}\n\nSumber: " + "; ".join(f"({c})" for c in missing)
    return answer


def _after_router(state: AgentState) -> list[str] | str:
    r = state["route"]
    if r == "both":
        return ["rag", "sql"]
    if r == "none":
        return "answer"
    return r


@lru_cache
def build_graph():
    g = StateGraph(AgentState)
    g.add_node("router", router_node)
    g.add_node("rag", rag_node)
    g.add_node("sql", sql_node)
    g.add_node("answer", answer_node)

    g.add_edge(START, "router")
    g.add_conditional_edges("router", _after_router, ["rag", "sql", "answer"])
    g.add_edge("rag", "answer")
    g.add_edge("sql", "answer")
    g.add_edge("answer", END)
    return g.compile(checkpointer=get_checkpointer())


def ask(question: str, thread_id: str) -> str:
    """Satu giliran percakapan. Dipakai oleh webhook Telegram dan tes."""
    graph = build_graph()
    result = graph.invoke(
        {"messages": [HumanMessage(content=question)]},
        config={"configurable": {"thread_id": thread_id}},
    )
    return result["messages"][-1].content


def reset_thread(thread_id: str) -> None:
    """Hapus riwayat percakapan satu chat (/reset)."""
    build_graph().checkpointer.delete_thread(thread_id)
