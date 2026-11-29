
from pathlib import Path

import chromadb


COLLECTION_NAME = "LEARNLENS"

# Resolve the project root: Learnlens/
PROJECT_ROOT = Path(__file__).resolve().parents[2]
CHROMA_PATH = PROJECT_ROOT / "chroma_db"

# Always load the same persistent database, regardless
# of the directory from which Python is executed.
client = chromadb.PersistentClient(
    path=str(CHROMA_PATH)
)

collection = client.get_or_create_collection(
    name=COLLECTION_NAME
)


def add_docs(
    chunks: list[str],
    embeddings: list[list[float]],
    metadatas: list[dict],
    ids: list[str],
) -> None:
    """Store chunks, embeddings, and metadata in ChromaDB."""

    if not chunks:
        raise ValueError("Chunks cannot be empty.")

    if not (
        len(chunks)
        == len(embeddings)
        == len(metadatas)
        == len(ids)
    ):
        raise ValueError(
            "Chunks, embeddings, metadata, and IDs "
            "must have the same length."
        )

    collection.add(
        ids=ids,
        documents=chunks,
        embeddings=embeddings,
        metadatas=metadatas,
    )


def get_collection_count() -> int:
    """Return the number of stored documents."""
    return collection.count()


def delete_student_material() -> None:
    """Delete only student-material chunks."""

    student_ids = collection.get(
        where={"knowledge_scope": "student_material"},
        include=[],
    )["ids"]

    if student_ids:
        collection.delete(ids=student_ids)


def delete_built_in_topic(topic: str) -> None:
    """Delete built-in chunks for one topic only."""

    result = collection.get(
        where={
            "$and": [
                {"knowledge_scope": "built_in"},
                {"topic": topic},
            ]
        },
        include=[],
    )

    if result["ids"]:
        collection.delete(ids=result["ids"])
