import uuid
from functools import lru_cache
from pathlib import Path
from typing import Any

import fitz
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import get_settings
from app.database import create_material

SEED_DIR = Path(__file__).resolve().parent.parent / "seed_materials"


@lru_cache(maxsize=1)
def get_embeddings() -> HuggingFaceEmbeddings:
    settings = get_settings()
    return HuggingFaceEmbeddings(
        model_name=settings.embedding_model,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )


@lru_cache(maxsize=1)
def get_vectorstore() -> Chroma:
    settings = get_settings()
    settings.prepare_directories()
    return Chroma(
        collection_name="preppilot_knowledge",
        persist_directory=str(settings.chroma_path),
        embedding_function=get_embeddings(),
    )


def _split_documents(documents: list[Document]) -> list[Document]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=900,
        chunk_overlap=140,
        add_start_index=True,
        separators=["\n## ", "\n### ", "\n\n", "\n", ". ", " ", ""],
    )
    return splitter.split_documents(documents)


def _source_documents(filename: str, raw: bytes, topic: str, material_id: str) -> list[Document]:
    suffix = Path(filename).suffix.lower()
    pages: list[Document] = []
    if suffix == ".pdf":
        pdf = fitz.open(stream=raw, filetype="pdf")
        try:
            for index, page in enumerate(pdf):
                text = page.get_text("text").strip()
                if text:
                    pages.append(Document(
                        page_content=text,
                        metadata={"source_name": filename, "page": index + 1, "topic": topic, "material_id": material_id},
                    ))
        finally:
            pdf.close()
    elif suffix in {".txt", ".md", ".markdown"}:
        text = raw.decode("utf-8", errors="replace").strip()
        if text:
            pages.append(Document(
                page_content=text,
                metadata={"source_name": filename, "page": 1, "topic": topic, "material_id": material_id},
            ))
    else:
        raise ValueError("Only PDF, TXT, Markdown files are supported.")
    return pages


def _index_documents(filename: str, topic: str, source_docs: list[Document], material_id: str, stored_filename: str | None = None) -> dict[str, Any]:
    chunks = _split_documents(source_docs)
    if not chunks:
        raise ValueError("No readable text was found in this file.")
    for chunk in chunks:
        chunk.metadata["source_name"] = filename
        chunk.metadata["topic"] = topic
        chunk.metadata["material_id"] = material_id
    ids = [str(uuid.uuid4()) for _ in chunks]
    get_vectorstore().add_documents(chunks, ids=ids)
    return create_material(material_id, filename, topic, len(chunks), stored_filename)


def ingest_upload(filename: str, raw: bytes, topic: str, stored_filename: str | None = None) -> dict[str, Any]:
    if not raw:
        raise ValueError("The uploaded file is empty.")
    material_id = str(uuid.uuid4())
    docs = _source_documents(filename, raw, topic, material_id)
    return _index_documents(filename, topic, docs, material_id, stored_filename)


def ensure_seed_materials() -> None:
    """Index bundled study notes once per topic; persistent Chroma metadata prevents repeat indexing on restart."""
    store = get_vectorstore()
    seed_map = {
        "operating-systems.md": "Operating Systems",
        "computer-networks.md": "Computer Networks",
        "dbms.md": "DBMS",
        "data-structures-algorithms.md": "Data Structures & Algorithms",
    }
    for filename, topic in seed_map.items():
        material_id = f"seed-{Path(filename).stem}"
        try:
            existing = store.get(where={"material_id": material_id}, limit=1)
            if existing and existing.get("ids"):
                continue
        except Exception:
            # If a store version cannot query the collection, proceed with the seed ingestion.
            pass
        path = SEED_DIR / filename
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        docs = [Document(page_content=text, metadata={"source_name": filename, "page": 1, "topic": topic, "material_id": material_id})]
        chunks = _split_documents(docs)
        for chunk in chunks:
            chunk.metadata.update({"source_name": filename, "page": 1, "topic": topic, "material_id": material_id})
        store.add_documents(chunks, ids=[f"{material_id}-{i}" for i in range(len(chunks))])


def retrieve_context(topic: str, query: str, k: int = 4) -> list[Document]:
    ensure_seed_materials()
    store = get_vectorstore()
    try:
        results = store.similarity_search(query, k=k, filter={"topic": topic})
    except Exception:
        results = []
    if not results:
        results = store.similarity_search(query, k=k)
    # Remove duplicate source/page pairs while preserving ranking order.
    unique: list[Document] = []
    seen: set[tuple[str, int | None, str]] = set()
    for doc in results:
        key = (str(doc.metadata.get("source_name", "unknown")), doc.metadata.get("page"), doc.page_content[:90])
        if key not in seen:
            seen.add(key)
            unique.append(doc)
    return unique[:k]


def source_references(docs: list[Document]) -> list[dict[str, Any]]:
    references = []
    seen: set[tuple[str, int | None]] = set()
    for doc in docs:
        source = str(doc.metadata.get("source_name", "Unknown source"))
        page = doc.metadata.get("page")
        key = (source, page)
        if key in seen:
            continue
        seen.add(key)
        snippet = " ".join(doc.page_content.split())[:320]
        references.append({"source": source, "page": page, "snippet": snippet})
    return references
