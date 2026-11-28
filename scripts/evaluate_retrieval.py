
import argparse
from datetime import datetime, timezone
import json
import math
from pathlib import Path
from uuid import uuid4

from langchain_chroma import Chroma
from langchain_core.documents import Document

from app.core.config import settings
from app.core.embeddings import get_embeddings
from app.retrieval.evaluation import (
    calculate_average_metrics,
    calculate_retrieval_metrics,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DEFAULT_DATASET_PATH = (
    PROJECT_ROOT / "data" / "evaluation" / "retrieval_eval.json"
)

DEFAULT_REPORT_DIR = (
    PROJECT_ROOT / "data" / "evaluation" / "reports"
)


def _validate_answer_annotations(
    query_data: dict,
    query_id: str,
    chunk_ids: set[str],
) -> None:
    """Validate reference answers and expected supporting chunk IDs."""

    reference_answer = query_data.get("reference_answer")

    if (
        not isinstance(reference_answer, str)
        or not reference_answer.strip()
    ):
        raise ValueError(
            f"Query '{query_id}' must have a non-empty reference_answer."
        )

    supporting_ids = query_data.get("expected_supporting_chunk_ids")

    if not isinstance(supporting_ids, list) or not supporting_ids:
        raise ValueError(
            f"Query '{query_id}' must have a non-empty "
            "expected_supporting_chunk_ids list."
        )

    if any(
        not isinstance(chunk_id, str) or not chunk_id.strip()
        for chunk_id in supporting_ids
    ):
        raise ValueError(
            f"Query '{query_id}' contains an invalid expected supporting chunk ID."
        )

    if len(supporting_ids) != len(set(supporting_ids)):
        raise ValueError(
            f"Query '{query_id}' contains duplicate expected supporting chunk IDs."
        )

    unknown_ids = set(supporting_ids) - chunk_ids

    if unknown_ids:
        raise ValueError(
            f"Query '{query_id}' references unknown expected supporting "
            f"chunk IDs: {sorted(unknown_ids)}"
        )


def load_evaluation_dataset(dataset_path: Path) -> dict:
    """Load and validate the retrieval and answer evaluation dataset."""

    if not dataset_path.exists():
        raise FileNotFoundError(
            f"Evaluation dataset not found: {dataset_path}"
        )

    try:
        with dataset_path.open("r", encoding="utf-8") as file:
            dataset = json.load(file)
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"Invalid JSON in evaluation dataset: {exc}"
        ) from exc

    if not isinstance(dataset, dict):
        raise ValueError("Evaluation dataset must be a JSON object.")

    chunks = dataset.get("chunks")
    queries = dataset.get("queries")

    if not isinstance(chunks, list) or not chunks:
        raise ValueError(
            "Evaluation dataset must contain a non-empty chunks list."
        )

    if not isinstance(queries, list) or not queries:
        raise ValueError(
            "Evaluation dataset must contain a non-empty queries list."
        )

    chunk_ids = set()

    for index, chunk in enumerate(chunks):
        if not isinstance(chunk, dict):
            raise ValueError(
                f"Chunk at index {index} must be a JSON object."
            )

        chunk_id = chunk.get("chunk_id")

        if not isinstance(chunk_id, str) or not chunk_id.strip():
            raise ValueError(
                f"Chunk at index {index} must have a non-empty string chunk_id."
            )

        if chunk_id in chunk_ids:
            raise ValueError(f"Duplicate chunk ID found: {chunk_id}")

        chunk_ids.add(chunk_id)

        text = chunk.get("text")

        if not isinstance(text, str) or not text.strip():
            raise ValueError(
                f"Chunk '{chunk_id}' must have non-empty text."
            )

        metadata = chunk.get("metadata")

        if not isinstance(metadata, dict):
            raise ValueError(
                f"Chunk '{chunk_id}' must have metadata as a dictionary."
            )

        for key, value in metadata.items():
            if not isinstance(value, (str, int, float, bool)):
                raise ValueError(
                    f"Chunk '{chunk_id}' metadata value for '{key}' "
                    "must be a string, integer, float, or boolean."
                )

            if isinstance(value, float) and not math.isfinite(value):
                raise ValueError(
                    f"Chunk '{chunk_id}' metadata value for '{key}' "
                    "must be a finite number."
                )

    query_ids = set()

    for index, query_data in enumerate(queries):
        if not isinstance(query_data, dict):
            raise ValueError(
                f"Query at index {index} must be a JSON object."
            )

        query_id = query_data.get("query_id")

        if not isinstance(query_id, str) or not query_id.strip():
            raise ValueError(
                f"Query at index {index} must have a non-empty string query_id."
            )

        if query_id in query_ids:
            raise ValueError(f"Duplicate query ID found: {query_id}")

        query_ids.add(query_id)

        query = query_data.get("query")

        if not isinstance(query, str) or not query.strip():
            raise ValueError(
                f"Query '{query_id}' must have non-empty query text."
            )

        relevant_ids = query_data.get("relevant_chunk_ids")

        if not isinstance(relevant_ids, list) or not relevant_ids:
            raise ValueError(
                f"Query '{query_id}' must have a non-empty "
                "relevant_chunk_ids list."
            )

        if any(
            not isinstance(chunk_id, str) or not chunk_id.strip()
            for chunk_id in relevant_ids
        ):
            raise ValueError(
                f"Query '{query_id}' contains an invalid relevant chunk ID."
            )

        if len(relevant_ids) != len(set(relevant_ids)):
            raise ValueError(
                f"Query '{query_id}' contains duplicate relevant chunk IDs."
            )

        unknown_ids = set(relevant_ids) - chunk_ids

        if unknown_ids:
            raise ValueError(
                f"Query '{query_id}' references unknown chunk IDs: "
                f"{sorted(unknown_ids)}"
            )

        _validate_answer_annotations(
            query_data=query_data,
            query_id=query_id,
            chunk_ids=chunk_ids,
        )

    return dataset


def create_evaluation_documents(chunks: list[dict]) -> list[Document]:
    """Convert evaluation chunks into LangChain Documents."""

    documents = []

    for chunk in chunks:
        chunk_id = chunk["chunk_id"]

        metadata = dict(chunk["metadata"])
        metadata["chunk_id"] = chunk_id

        documents.append(
            Document(
                page_content=chunk["text"],
                metadata=metadata,
            )
        )

    return documents


def evaluate_retrieval(
    dataset_path: Path = DEFAULT_DATASET_PATH,
    top_k: int | None = None,
    strategy: str = "similarity",
    fetch_k: int | None = None,
    lambda_mult: float = 0.5,
) -> dict:
    """
    Run retrieval evaluation and return a structured report.

    This function does not print or save the report. Those responsibilities
    belong to the CLI/presentation and persistence functions.
    """

    if top_k is None:
        top_k = settings.retrieval_top_k

    if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k <= 0:
        raise ValueError("top_k must be a positive integer.")

    if strategy not in {"similarity", "mmr"}:
        raise ValueError("strategy must be 'similarity' or 'mmr'.")

    if fetch_k is None:
        fetch_k = max(top_k, 20)

    if (
        isinstance(fetch_k, bool)
        or not isinstance(fetch_k, int)
        or fetch_k < top_k
    ):
        raise ValueError("fetch_k must be an integer greater than or equal to top_k.")

    if (
        isinstance(lambda_mult, bool)
        or not isinstance(lambda_mult, (int, float))
        or not math.isfinite(lambda_mult)
        or not 0 <= lambda_mult <= 1
    ):
        raise ValueError("lambda_mult must be a finite number between 0 and 1.")

    dataset = load_evaluation_dataset(dataset_path)
    documents = create_evaluation_documents(dataset["chunks"])

    chunk_ids = [
        chunk["chunk_id"]
        for chunk in dataset["chunks"]
    ]

    embeddings = get_embeddings()

    vector_store = Chroma(
        collection_name=f"retrieval_eval_{uuid4().hex}",
        embedding_function=embeddings,
    )

    vector_store.add_documents(
        documents=documents,
        ids=chunk_ids,
    )

    query_results = []
    query_metrics = []

    for query_data in dataset["queries"]:
        query_id = query_data["query_id"]
        query = query_data["query"]
        relevant_ids = set(query_data["relevant_chunk_ids"])

        if strategy == "similarity":
            results = vector_store.similarity_search(
                query=query,
                k=top_k,
            )
        else:
            results = vector_store.max_marginal_relevance_search(
                query=query,
                k=top_k,
                fetch_k=fetch_k,
                lambda_mult=lambda_mult,
            )

        retrieved_ids = [
            result.metadata["chunk_id"]
            for result in results
        ]

        metrics = calculate_retrieval_metrics(
            retrieved_ids=retrieved_ids,
            relevant_ids=relevant_ids,
            k=top_k,
        )

        query_metrics.append(metrics)

        query_results.append(
            {
                "query_id": query_id,
                "query": query,
                "retrieved_chunk_ids": retrieved_ids,
                "relevant_chunk_ids": sorted(relevant_ids),
                "precision_at_k": metrics.precision_at_k,
                "recall_at_k": metrics.recall_at_k,
                "hit_rate_at_k": metrics.hit_rate_at_k,
                "reciprocal_rank": metrics.reciprocal_rank,
            }
        )

    average_metrics = calculate_average_metrics(query_metrics)

    return {
        "metadata": {
            "dataset_name": dataset_path.name,
            "dataset_description": dataset.get("description"),
            "embedding_model": settings.embedding_model,
            "top_k": top_k,
            "strategy": strategy,
            "fetch_k": fetch_k,
            "lambda_mult": lambda_mult,
            "chunk_count": len(documents),
            "query_count": len(dataset["queries"]),
            "evaluation_timestamp": datetime.now(
                timezone.utc
            ).isoformat(),
        },
        "aggregate_metrics": {
            "precision_at_k": average_metrics.precision_at_k,
            "recall_at_k": average_metrics.recall_at_k,
            "hit_rate_at_k": average_metrics.hit_rate_at_k,
            "mrr": average_metrics.reciprocal_rank,
        },
        "query_results": query_results,
    }


def save_evaluation_report(
    report: dict,
    output_path: Path,
) -> Path:
    """Save a structured evaluation report as JSON."""

    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("w", encoding="utf-8") as file:
        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False,
            allow_nan=False,
        )

    return output_path


def build_default_output_path() -> Path:
    """Create a timestamped report path using UTC time."""

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")

    return DEFAULT_REPORT_DIR / f"retrieval_{timestamp}.json"


def print_evaluation_report(report: dict) -> None:
    """Print a human-readable summary of an evaluation report."""

    metadata = report["metadata"]
    metrics = report["aggregate_metrics"]

    top_k = metadata["top_k"]

    print("\nRetrieval Evaluation")
    print("=" * 60)
    print(f"Dataset: {metadata['dataset_name']}")
    print(f"Embedding model: {metadata['embedding_model']}")
    print(f"Total chunks: {metadata['chunk_count']}")
    print(f"Total queries: {metadata['query_count']}")
    print(f"Evaluation K: {top_k}")
    print(f"Retrieval strategy: {metadata.get('strategy', 'similarity')}")
    print("=" * 60)

    for result in report["query_results"]:
        print(f"\nQuery: {result['query_id']}")
        print(f"Question: {result['query']}")
        print(f"Retrieved IDs: {result['retrieved_chunk_ids']}")
        print(f"Relevant IDs: {result['relevant_chunk_ids']}")
        print(
            f"Precision@{top_k}: {result['precision_at_k']:.3f}"
        )
        print(
            f"Recall@{top_k}: {result['recall_at_k']:.3f}"
        )
        print(
            f"Hit Rate@{top_k}: {result['hit_rate_at_k']:.3f}"
        )
        print(
            f"Reciprocal Rank: {result['reciprocal_rank']:.3f}"
        )

    print("\n" + "=" * 60)
    print("AGGREGATE RETRIEVAL RESULTS")
    print("=" * 60)
    print(f"Average Precision@{top_k}: {metrics['precision_at_k']:.3f}")
    print(f"Average Recall@{top_k}: {metrics['recall_at_k']:.3f}")
    print(f"Average Hit Rate@{top_k}: {metrics['hit_rate_at_k']:.3f}")
    print(f"Mean Reciprocal Rank: {metrics['mrr']:.3f}")
    print("=" * 60)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Evaluate semantic retrieval quality."
    )

    parser.add_argument(
        "--top-k",
        type=int,
        default=settings.retrieval_top_k,
        help="Number of chunks to retrieve per query.",
    )

    parser.add_argument(
        "--strategy",
        choices=["similarity", "mmr"],
        default="similarity",
        help="Retrieval strategy to evaluate.",
    )

    parser.add_argument(
        "--fetch-k",
        type=int,
        default=None,
        help="MMR candidate pool size. Must be greater than or equal to top-k.",
    )

    parser.add_argument(
        "--lambda-mult",
        type=float,
        default=0.5,
        help="MMR relevance/diversity balance between 0 and 1.",
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Optional path for the JSON evaluation report.",
    )

    args = parser.parse_args()

    report = evaluate_retrieval(
        top_k=args.top_k,
        strategy=args.strategy,
        fetch_k=args.fetch_k,
        lambda_mult=args.lambda_mult,
    )

    output_path = args.output or build_default_output_path()
    saved_path = save_evaluation_report(report, output_path)

    print_evaluation_report(report)
    print(f"\nJSON report saved to: {saved_path}")


if __name__ == "__main__":
    main()
