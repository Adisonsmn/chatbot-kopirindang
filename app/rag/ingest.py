"""Ingest PDF di data/pdf ke pgvector.

Jalankan: python -m app.rag.ingest
"""

import argparse
import re
from pathlib import Path
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

PDF_DIR = Path(__file__).resolve().parents[2] / "data" / "pdf"
COLLECTION_NAME = "kopi_rindang_docs"
CHUNK_SIZE = 800
CHUNK_OVERLAP = 100


def parse_filename(pdf: Path) -> tuple[str, str]:
    m = re.match(r"RDG-?(\d{2})[_\s-]*(.*)", pdf.stem, flags=re.IGNORECASE)
    if not m:
        raise ValueError(f"Nama file harus diawali kode RDG-0X: {pdf.name}")
    return f"RDG-{m.group(1)}", m.group(2).replace("_", " ").strip()


# 1. Load
def load_pdfs(pdfs: list[Path]) -> list:
    all_docs = []
    for pdf in pdfs:
        doc_code, title = parse_filename(pdf)
        docs = PyPDFLoader(str(pdf)).load()

        for doc in docs:
            doc.metadata = {
                "doc_code": doc_code,
                "title": title,
                "page": doc.metadata["page"] + 1,
            }

        all_docs.extend(docs)
        print(f"Loaded: {pdf.name} ({len(docs)} halaman)")

    print(f"\nTotal dokumen: {len(all_docs)} halaman dari semua PDF")
    return all_docs


# 2. Split (Chunking)
def split_docs(all_docs: list) -> list:
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
    )
    splits = text_splitter.split_documents(all_docs)
    print(f"Total chunk (Recursive Character): {len(splits)}")
    return splits


def ingest(dry_run: bool = False) -> None:
    pdfs = sorted(PDF_DIR.glob("*.pdf"))
    if not pdfs:
        print(f"Belum ada PDF di {PDF_DIR}")
        return

    all_docs = load_pdfs(pdfs)
    splits = split_docs(all_docs)

    for i, split in enumerate(splits[:3], 1):
        print("=" * 80)
        print(f"Chunk {i}: {split.metadata}")
        print(split.page_content)

    if dry_run:
        print("\n[dry-run] Selesai, tidak ada yang disimpan.")
        return

    from langchain_postgres import PGVector

    from app.agent.llm import get_embeddings
    from app.config import get_settings

    # 3. Embed + 4. Vector Database
    embd = get_embeddings()
    PGVector.from_documents(
        documents=splits,
        embedding=embd,
        collection_name=COLLECTION_NAME,
        connection=get_settings().database_url,
        use_jsonb=True,
        pre_delete_collection=True,
    )
    print(f"\nTersimpan {len(splits)} chunk ke collection '{COLLECTION_NAME}'.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    ingest(dry_run=args.dry_run)
