"""Graph LangGraph: router -> (rag | sql | both | none) -> answer.

Semua node masih stub. thread_id = chat_id Telegram, jadi pertanyaan lanjutan
("Kalau outlet Dago saja?") bisa memakai konteks pesan sebelumnya.
"""

from functools import lru_cache
from typing import Annotated, TypedDict

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages

from app.agent.memory import get_checkpointer
from app.agent.router import Route, route


class AgentState(TypedDict, total=False):
    messages: Annotated[list[AnyMessage], add_messages]
    route: Route
    rag_context: str
    sql_context: str


def router_node(state: AgentState) -> AgentState:
    question = state["messages"][-1].content
    return {"route": route(question)}


def rag_node(state: AgentState) -> AgentState:
    # TODO (A): panggil app.rag.retriever.retrieve dan susun konteks + sitasi
    return {"rag_context": "[stub RAG]"}


def sql_node(state: AgentState) -> AgentState:
    # TODO (B): panggil tool di app.sql.tools
    return {"sql_context": "[stub SQL]"}


def answer_node(state: AgentState) -> AgentState:
    # TODO (C): panggil LLM dengan SYSTEM_PROMPT + konteks + riwayat pesan
    r = state.get("route")
    if r == "none":
        text = "Maaf, informasi tersebut tidak tersedia di dokumen maupun data penjualan Kopi Rindang."
    else:
        text = f"(stub) route={r}. Jawaban akan dibuat setelah modul RAG/SQL selesai."
    return {"messages": [AIMessage(content=text)]}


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
