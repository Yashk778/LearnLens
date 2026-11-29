from backend.rag.embeddings import embed_texts
from backend.rag.vectorstore import collection


def retrieve(
    query: str,
    top_k: int = 3,
    knowledge_scope: str | None = None,
    source_type: str | None = None,
    topic: str | None = None,
    learner_id: str | None = None,
    source_id: str | None = None,
) -> list[dict]:
    """
    Retrieve relevant chunks with metadata filters.

    Built-in retrieval can use the global built-in corpus.

    Student-material retrieval is isolated by:
        learner_id + source_id

    This prevents one learner's different uploaded materials
    from being mixed into the same learning session.
    """

    if not query.strip():
        raise ValueError("Query cannot be empty.")

    if top_k < 1:
        raise ValueError("top_k must be at least 1.")

    if knowledge_scope == "student_material":
        if not learner_id or not learner_id.strip():
            raise ValueError(
                "learner_id is required for student-material retrieval."
            )

        if not source_id or not source_id.strip():
            raise ValueError(
                "source_id is required for student-material retrieval."
            )

    query_embedding = embed_texts([query])[0]

    filters = []

    if knowledge_scope:
        filters.append({"knowledge_scope": knowledge_scope})

    if source_type:
        filters.append({"source_type": source_type})

    if topic:
        filters.append({"topic": topic})

    if knowledge_scope == "student_material":
        filters.append({"learner_id": learner_id.strip()})
        filters.append({"source_id": source_id.strip()})

    if len(filters) > 1:
        where = {"$and": filters}
    elif filters:
        where = filters[0]
    else:
        where = None

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        where=where,
        include=["documents", "distances", "metadatas"],
    )

    documents = results["documents"][0]
    distances = results["distances"][0]
    metadatas = results["metadatas"][0]

    return [
        {
            "text": document,
            "distance": distance,
            "metadata": metadata,
        }
        for document, distance, metadata
        in zip(documents, distances, metadatas)
    ]