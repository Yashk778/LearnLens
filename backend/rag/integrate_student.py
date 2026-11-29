from uuid import uuid4

from backend.ingestion.base import Document
from backend.processing.cleaning import clean_text
from backend.rag.chunking import chunk_text
from backend.rag.embeddings import embed_texts
from backend.rag.vectorstore import add_docs


def index_student_document(
    document: Document,
    learner_id: str,
) -> dict:
    """
    Index one student-provided document into ChromaDB.

    All chunks from the same uploaded document share one source_id.
    This allows retrieval to isolate one material from another.
    """

    if not learner_id or not learner_id.strip():
        raise ValueError("learner_id cannot be empty.")

    if not document.text.strip():
        raise ValueError("Student document cannot be empty.")

    cleaned_text = clean_text(document.text)
    chunks = chunk_text(cleaned_text)

    if not chunks:
        raise ValueError("Student document produced no chunks.")

    embeddings = embed_texts(chunks)

    # One stable ID for this entire uploaded material.
    source_id = str(uuid4())

    metadatas = []

    for index, _ in enumerate(chunks, start=1):
        metadatas.append(
            {
                "knowledge_scope": "student_material",
                "learner_id": learner_id.strip(),
                "source_id": source_id,
                "source_type": document.source_type,
                "source_name": document.metadata.get(
                    "filename",
                    document.title,
                ),
                "title": document.title,
                "url": document.url or "",
                "chunk_index": index,
            }
        )

    ids = [str(uuid4()) for _ in chunks]

    add_docs(
        chunks=chunks,
        embeddings=embeddings,
        metadatas=metadatas,
        ids=ids,
    )

    return {
        "source_id": source_id,
        "title": document.title,
        "source_type": document.source_type,
        "chunks_indexed": len(chunks),
    }