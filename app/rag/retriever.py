"""Retrieval dokumen untuk dipakai node RAG di agent.

TODO (Anggota A): ganti stub dengan PGVector retriever + jawaban ber-sitasi.
"""

import sys
from dataclasses import dataclass
from functools import lru_cache
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_postgres import PGVector
from app.agent.llm import get_embeddings, get_llm
from app.config import get_settings
COLLECTION_NAME = "kopi_rindang_docs"


@dataclass
class Evidence:
    doc_code: str  # mis. "RDG-02"
    title: str
    page: int  # nomor halaman PDF (1-based)
    text: str


# Vector Database
@lru_cache
def get_vectorstore() -> PGVector:
    embd = get_embeddings()
    vectorstore = PGVector(
        embeddings=embd,
        collection_name=COLLECTION_NAME,
        connection=get_settings().database_url,
        use_jsonb=True,
    )
    return vectorstore

# Pre-Retrieval (Query Rewriting)
rewrite_template = """Kamu adalah asisten yang menulis ulang pertanyaan pelanggan kedai kopi
Kopi Rindang menjadi kueri pencarian yang jelas, spesifik, dan baku untuk sistem
retrieval vector database. Perbaiki singkatan dan bahasa tidak baku, pertahankan
maksud dan nama (outlet, produk, program). Jawab hanya dengan kueri hasil tulis ulang,
dalam bahasa Indonesia, tanpa penjelasan.

Original question: {question}
Rewritten question:"""

rewrite_prompt = ChatPromptTemplate.from_template(rewrite_template)


def rewrite_query(query: str) -> str:
    llm = get_llm()
    query_rewriter = rewrite_prompt | llm | StrOutputParser()
    rewritten_question = query_rewriter.invoke({"question": query})
    return rewritten_question.strip()

# Retrieval (Top-K)
def retrieve(query: str, k: int = 4) -> list[Evidence]:
    """Kembalikan potongan dokumen paling relevan beserta sumber & halaman."""
    rewritten_question = rewrite_query(query)

    vectorstore = get_vectorstore()
    retriever = vectorstore.as_retriever(search_kwargs={"k": k})
    docs = retriever.invoke(rewritten_question)

    return [
        Evidence(
            doc_code=d.metadata["doc_code"],
            title=d.metadata["title"],
            page=d.metadata["page"],
            text=d.page_content,
        )
        for d in docs
    ]


if __name__ == "__main__":
    question = " ".join(sys.argv[1:])
    docs = retrieve(question)

    print(f"Berhasil menemukan {len(docs)} dokumen!")
    for i, d in enumerate(docs):
        print(f"--- Dokumen {i+1}: {d.doc_code} hal. {d.page} ({d.title}) ---")
        print(d.text)
