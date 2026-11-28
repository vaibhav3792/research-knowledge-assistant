
import logging
import os
import uuid
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, Response, UploadFile, status

from app.core.config import settings
from app.generation.generator import generate_answer
from app.ingestion.document_registry import DocumentRegistry
from app.ingestion.indexer import delete_chunks, index_chunks
from app.ingestion.pipeline import ingest_document
from app.retrieval.retriever import retrieve_documents
from app.schemas.answer import AnswerResponse
from app.schemas.query import QueryRequest
from app.schemas.upload import UploadResponse

from app.core.observability import (
    observe_operation,
    reset_request_id,
    set_request_id,
)


logger = logging.getLogger(__name__)

document_registry = DocumentRegistry()

app = FastAPI(
    title=settings.app_name,
    description="A research assistant powered by Retrieval-Augmented Generation.",
    version="0.1.0",
)

@app.middleware("http")
async def observe_http_request(request, call_next):
    request_id = uuid.uuid4().hex
    token = set_request_id(request_id)

    try:
        with observe_operation("http_request") as metrics:
            metrics["method"] = request.method
            metrics["path"] = request.url.path

            response = await call_next(request)

            metrics["status_code"] = response.status_code
            response.headers["X-Request-ID"] = request_id

            return response
    finally:
        reset_request_id(token)

@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "healthy"}


@app.post("/api/v1/query", response_model=AnswerResponse)
def query_documents(request: QueryRequest) -> AnswerResponse:
    try:
        documents = retrieve_documents(
            query=request.question,
            top_k=request.top_k,
            filters=request.filters,
        )
    except ValueError as exc:
        logger.warning(
            "Invalid retrieval request. error_type=%s",
            type(exc).__name__,
        )
        raise HTTPException(
            status_code=400,
            detail="Invalid query or retrieval filters.",
        ) from None
    except Exception as exc:
        logger.error(
            "Unexpected error during document retrieval. error_type=%s",
            type(exc).__name__,
        )
        raise HTTPException(
            status_code=500,
            detail="An internal error occurred during document retrieval.",
        ) from None

    try:
        return generate_answer(
            question=request.question,
            documents=documents,
        )
    except Exception as exc:
        logger.error(
            "Unexpected error during answer generation. error_type=%s",
            type(exc).__name__,
        )
        raise HTTPException(
            status_code=500,
            detail="An internal error occurred during answer generation.",
        ) from None


@app.post(
    "/api/v1/documents/upload",
    response_model=UploadResponse,
    status_code=status.HTTP_201_CREATED,
)
def upload_document(
    response: Response,
    file: UploadFile = File(...),
) -> UploadResponse:
    """Upload, ingest, and index a PDF or TXT document."""

    temporary_path = None
    stored_path = None

    try:
        original_filename = (file.filename or "").replace("\\", "/")
        original_filename = Path(original_filename).name

        if not original_filename:
            raise HTTPException(
                status_code=400,
                detail="A valid filename is required.",
            )

        extension = Path(original_filename).suffix.lower()

        if extension not in {".pdf", ".txt"}:
            raise HTTPException(
                status_code=400,
                detail="Only PDF and TXT files are supported.",
            )

        documents_dir = settings.documents_dir
        documents_dir.mkdir(parents=True, exist_ok=True)

        # Generate an unpredictable temporary filename.
        temporary_path = documents_dir / f".{uuid.uuid4().hex}{extension}"

        # Stream the upload to disk while enforcing the size limit.
        total_size = 0

        with temporary_path.open("wb") as destination:
            while True:
                chunk = file.file.read(64 * 1024)

                if not chunk:
                    break

                total_size += len(chunk)

                if total_size > settings.max_upload_size_bytes:
                    raise HTTPException(
                        status_code=413,
                        detail="Uploaded file exceeds the maximum allowed size.",
                    )

                destination.write(chunk)

        if total_size == 0:
            raise HTTPException(
                status_code=400,
                detail="Uploaded file is empty.",
            )

        from app.ingestion.document_identity import compute_file_hash

        document_id = compute_file_hash(temporary_path)

        if document_registry.is_registered(document_id):
            response.status_code = status.HTTP_200_OK
            return UploadResponse(
                document_id=document_id,
                filename=original_filename,
                chunk_count=0,
                skipped=True,
                message="Document has already been uploaded.",
            )

        stored_path = documents_dir / f"{document_id}{extension}"
        os.replace(temporary_path, stored_path)

        try:
            result = ingest_document(
                str(stored_path),
                document_registry,
                register=False,
            )
        except ValueError as exc:
            logger.warning(
                "Invalid uploaded document. error_type=%s",
                type(exc).__name__,
            )
            raise HTTPException(
                status_code=400,
                detail="Uploaded document is invalid or could not be read.",
            ) from None
        except Exception as exc:
            logger.error(
                "Unexpected error during document ingestion. error_type=%s",
                type(exc).__name__,
            )
            raise HTTPException(
                status_code=500,
                detail="An internal error occurred during document ingestion.",
            ) from None

        if result.skipped:
            # The file may already have been moved before ingestion
            # discovers that another request registered this document.
            if stored_path is not None and stored_path.exists():
                stored_path.unlink()
                stored_path = None

            response.status_code = status.HTTP_200_OK
            return UploadResponse(
                document_id=result.document_id,
                filename=original_filename,
                chunk_count=0,
                skipped=True,
                message="Document has already been uploaded.",
            )

        if not result.documents:
            raise HTTPException(
                status_code=422,
                detail="No extractable text was found in the uploaded document.",
            )

        for document in result.documents:
            document.metadata["filename"] = original_filename

        try:
            indexed_ids = index_chunks(result.documents)
        except Exception as exc:
            logger.error(
                "Unexpected error during document indexing. error_type=%s",
                type(exc).__name__,
            )
            raise HTTPException(
                status_code=500,
                detail="An internal error occurred during document indexing.",
            ) from None

        # Register only after successful indexing.
        # If registration fails, compensate by deleting the indexed chunks.
        try:
            document_registry.register(result.document_id)
        except Exception as exc:
            logger.error(
                "Document registration failed after indexing. error_type=%s",
                type(exc).__name__,
            )

            try:
                delete_chunks(indexed_ids)
            except Exception as rollback_exc:
                logger.critical(
                    "Failed to roll back indexed chunks after registration failure. "
                    "error_type=%s",
                    type(rollback_exc).__name__,
                )

            raise HTTPException(
                status_code=500,
                detail="An internal error occurred during document registration.",
            ) from None

        return UploadResponse(
            document_id=result.document_id,
            filename=original_filename,
            chunk_count=len(indexed_ids),
            skipped=False,
            message="Document uploaded and indexed successfully.",
        )

    except HTTPException:
        if stored_path is not None and stored_path.exists():
            stored_path.unlink()
        raise

    except Exception as exc:
        logger.error(
            "Unexpected error during document upload. error_type=%s",
            type(exc).__name__,
        )

        if stored_path is not None and stored_path.exists():
            stored_path.unlink()

        raise HTTPException(
            status_code=500,
            detail="An internal error occurred during document upload.",
        ) from None

    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()

        file.file.close()
