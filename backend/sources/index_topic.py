
from uuid import uuid4

from backend.sources.curated_sources import CURATED_SOURCES
from backend.sources.official_docs import fetch_official_doc
from backend.sources.wikipedia import fetch_wikipedia_page
from backend.processing.cleaning import clean_text
from backend.rag.chunking import chunk_text
from backend.rag.embeddings import embed_texts
from backend.rag.vectorstore import add_docs, delete_built_in_topic


def index_topic(topic: str) -> None:

    # 1. Get the sources configured for this topic.

    sources = CURATED_SOURCES.get(topic)

    if not sources:
        raise ValueError(f"No curated sources found for topic: {topic}")

    # 2. Fetch and prepare the new content FIRST.
    # We prepare everything before deleting old chunks,
    # so a download or embedding failure won't erase old data.
    documents_to_index = []

    for source in sources:

        # Download and extract official documentation.
        if source["type"] == "official_docs":
            document = fetch_official_doc(
                url=source["url"],
                title=source["title"],
                topic=topic,
                source_name=source["source"],
            )

        # Fetch a Wikipedia article if the source is Wikipedia.
        elif source["type"] == "wikipedia":
            document = fetch_wikipedia_page(
                title=source["title"],
                topic=topic,
            )

        else:
            raise ValueError(
                f"Unsupported source type: {source['type']}"
            )

        # Clean the text and split it into smaller chunks.
        chunks = chunk_text(clean_text(document.text))

        if not chunks:
            raise ValueError(
                f"No chunks generated for {source['title']}"
            )

        # Convert each chunk into a vector embedding.
        embeddings = embed_texts(chunks)

        # Attach metadata so we can filter by topic and source later.
        metadatas = [
            {
                "knowledge_scope": "built_in",
                "source_type": document.source_type,
                "source_name": source["source"],
                "title": document.title,
                "url": document.url,
                "topic": topic,
                "license": document.metadata.get("license", ""),
                "license_url": document.metadata.get("license_url", ""),
                "revision_id": str(document.metadata.get("revision_id", "")),
                "revision_timestamp": document.metadata.get(
                    "revision_timestamp", ""
                ),
            }
            for _ in chunks
        ]

        # Keep the prepared data ready for indexing.
        documents_to_index.append((chunks, embeddings, metadatas))

    # 3. Delete ONLY existing built-in chunks for this topic.
    # Other topics and student-uploaded material remain untouched.
    delete_built_in_topic(topic)

    # 4. Insert the new chunks, embeddings, and metadata into ChromaDB.
    for chunks, embeddings, metadatas in documents_to_index:
        add_docs(
            chunks=chunks,
            embeddings=embeddings,
            metadatas=metadatas,
            ids=[str(uuid4()) for _ in chunks],
        )

        print(f"Indexed {len(chunks)} chunks for {topic}")


if __name__ == "__main__":
    # Run this script for the RAG topic only.
    index_topic("rag")
