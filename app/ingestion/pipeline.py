
from dataclasses import dataclass

from langchain_core.documents import Document

from app.ingestion.chunker import chunk_documents
from app.ingestion.document_identity import compute_file_hash
from app.ingestion.document_registry import DocumentRegistry
from app.ingestion.loader import load_document

from app.core.observability import observe_operation

@dataclass
class IngestionResult:
    document_id: str
    documents: list[Document]
    skipped: bool



def ingest_document(
    file_path: str,
    registry: DocumentRegistry,
    register: bool = True,
) -> IngestionResult:
    """Load and chunk a document, optionally registering its identity."""
    with observe_operation("document_ingestion") as metrics:
        document_id = compute_file_hash(file_path)

        if registry.is_registered(document_id):
            metrics["skipped"] = True
            metrics["chunk_count"] = 0

            return IngestionResult(
                document_id=document_id,
                documents=[],
                skipped=True,
            )

        page_documents = load_document(file_path)

        for document in page_documents:
            document.metadata["document_id"] = document_id

        chunks = chunk_documents(page_documents)

        if register:
            registry.register(document_id)

        metrics["skipped"] = False
        metrics["page_count"] = len(page_documents)
        metrics["chunk_count"] = len(chunks)

        return IngestionResult(
            document_id=document_id,
            documents=chunks,
            skipped=False,
        )
