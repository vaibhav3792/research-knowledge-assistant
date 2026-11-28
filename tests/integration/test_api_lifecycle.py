import gc

import pytest
from fastapi.testclient import TestClient
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings

from app.api import main
from app.ingestion.document_registry import DocumentRegistry
from app.schemas.answer import AnswerResponse, Source
from app.ingestion import indexer
from app.retrieval import retriever


class FakeEmbeddings(Embeddings):
    """Deterministic embeddings that avoid loading a real model."""

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [[1.0, 0.0, 0.0] for _ in texts]

    def embed_query(self, text: str) -> list[float]:
        return [1.0, 0.0, 0.0]


@pytest.fixture
def lifecycle_store(tmp_path, monkeypatch):
    store = Chroma(
        collection_name="test_api_lifecycle",
        embedding_function=FakeEmbeddings(),
        persist_directory=str(tmp_path / "chroma"),
    )

    monkeypatch.setattr(indexer, "get_vector_store", lambda: store)
    monkeypatch.setattr(retriever, "get_vector_store", lambda: store)

    yield store

    del store
    gc.collect()


def test_upload_to_retrieval_lifecycle(
    tmp_path,
    monkeypatch,
    lifecycle_store,
):
    """Exercise real TXT ingestion, chunking, indexing and retrieval."""

    documents_dir = tmp_path / "documents"
    registry_path = tmp_path / "registry.db"

    monkeypatch.setattr(
        main.settings,
        "documents_dir",
        documents_dir,
    )
    monkeypatch.setattr(
        main,
        "document_registry",
        DocumentRegistry(registry_path),
    )

    generation_calls = []

    def fake_generate_answer(question, documents):
        generation_calls.append((question, documents))

        assert documents
        source_document = documents[0]

        return AnswerResponse(
            answer=source_document.page_content,
            sources=[
                Source(
                    chunk_id=source_document.metadata["chunk_id"],
                    document_id=source_document.metadata["document_id"],
                    filename=source_document.metadata["filename"],
                    page_number=source_document.metadata.get("page_number"),
                )
            ],
        )

    monkeypatch.setattr(main, "generate_answer", fake_generate_answer)

    client = TestClient(main.app)

    file_content = (
        b"Retrieval augmented generation combines document retrieval "
        b"with language model generation. Persistent vector databases "
        b"store document embeddings for semantic search."
    )

    upload_response = client.post(
        "/api/v1/documents/upload",
        files={
            "file": (
                "lifecycle_research.txt",
                file_content,
                "text/plain",
            )
        },
    )

    assert upload_response.status_code == 201

    upload_data = upload_response.json()
    document_id = upload_data["document_id"]

    assert upload_data["chunk_count"] >= 1
    assert upload_data["skipped"] is False
    assert main.document_registry.is_registered(document_id)

    stored_file = documents_dir / f"{document_id}.txt"
    assert stored_file.exists()

    assert lifecycle_store._collection.count() == upload_data["chunk_count"]

    query_response = client.post(
        "/api/v1/query",
        json={
            "question": "How does retrieval augmented generation work?",
            "top_k": 4,
            "filters": {"document_id": document_id},
        },
    )

    assert query_response.status_code == 200

    answer_data = query_response.json()

    assert answer_data["answer"]
    assert answer_data["sources"]
    assert answer_data["sources"][0]["document_id"] == document_id
    assert answer_data["sources"][0]["filename"] == "lifecycle_research.txt"

    assert len(generation_calls) == 1
    assert generation_calls[0][0] == (
        "How does retrieval augmented generation work?"
    )
    assert generation_calls[0][1]
