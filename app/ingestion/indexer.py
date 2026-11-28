from langchain_core.documents import Document

from app.core.vector_store import get_vector_store
from app.core.observability import observe_operation


def index_chunks(
    chunks: list[Document],
) -> list[str]:
    """
    Store document chunks in the persistent vector database.

    Each chunk's deterministic chunk_id is used as its Chroma record ID.
    Re-indexing the same chunk therefore updates its existing record.
    """
    with observe_operation("chunk_indexing") as metrics:
        if not chunks:
            metrics["chunk_count"] = 0
            return []

        chunk_ids = []

        for index, chunk in enumerate(chunks):
            chunk_id = chunk.metadata.get("chunk_id")

            if not isinstance(chunk_id, str) or not chunk_id.strip():
                raise ValueError(
                    f"Chunk at position {index} has no valid chunk_id."
                )

            chunk_ids.append(chunk_id)

        if len(chunk_ids) != len(set(chunk_ids)):
            raise ValueError(
                "Duplicate chunk IDs found in the indexing batch."
            )

        vector_store = get_vector_store()

        indexed_ids = vector_store.add_documents(
            documents=chunks,
            ids=chunk_ids,
        )

        metrics["chunk_count"] = len(indexed_ids)

        return indexed_ids



def delete_chunks(chunk_ids: list[str]) -> None:
    """Delete indexed chunks by their deterministic Chroma IDs."""
    with observe_operation("chunk_deletion") as metrics:
        if not chunk_ids:
            metrics["chunk_count"] = 0
            return

        get_vector_store().delete(ids=chunk_ids)
        metrics["chunk_count"] = len(chunk_ids)
