import argparse
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from langchain_chroma import Chroma

from app.core.config import settings
from app.core.embeddings import get_embeddings
from app.evaluation.answer_metrics import evaluate_answer_quality
from app.evaluation.citation_metrics import evaluate_citations
from app.generation.context import format_context
from app.generation.generator import generate_answer
from scripts.evaluate_retrieval import (
    DEFAULT_DATASET_PATH,
    DEFAULT_REPORT_DIR,
    create_evaluation_documents,
    load_evaluation_dataset,
    save_evaluation_report,
)


def _average_successful_scores(
    query_results: list[dict],
    dimension: str,
    score_key: str,
) -> dict:
    scores = []

    for query_result in query_results:
        evaluation = query_result["answer_quality"][dimension]

        if evaluation["status"] != "completed":
            continue

        result = evaluation["result"]

        if result is None:
            continue

        score = result.get(score_key)

        if isinstance(score, (int, float)) and not isinstance(score, bool):
            scores.append(float(score))

    return {
        "score": sum(scores) / len(scores) if scores else None,
        "successful_queries": len(scores),
    }


def _count_statuses(
    query_results: list[dict],
    dimension: str,
) -> dict:
    counts = {
        "completed": 0,
        "failed": 0,
        "skipped": 0,
    }

    for query_result in query_results:
        status = query_result["answer_quality"][dimension]["status"]
        counts[status] += 1

    return counts

def _average_citation_metrics(query_results: list[dict]) -> dict:
    metric_names = [
        "citation_validity",
        "citation_precision",
        "citation_recall",
        "citation_coverage",
    ]

    return {
        metric: (
            sum(
                result["citation_metrics"][metric]
                for result in query_results
            ) / len(query_results)
        )
        for metric in metric_names
    }

def evaluate_answers(
    dataset_path: Path = DEFAULT_DATASET_PATH,
    top_k: int | None = None,
) -> dict:
    if top_k is None:
        top_k = settings.retrieval_top_k

    if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k <= 0:
        raise ValueError("top_k must be a positive integer.")

    dataset = load_evaluation_dataset(dataset_path)
    documents = create_evaluation_documents(dataset["chunks"])

    vector_store = Chroma(
        collection_name=f"answer_eval_{uuid4().hex}",
        embedding_function=get_embeddings(),
    )

    vector_store.add_documents(
        documents,
        ids=[
            document.metadata["chunk_id"]
            for document in documents
        ],
    )

    query_results = []

    for query_data in dataset["queries"]:
        question = query_data["query"]

        retrieved_documents = vector_store.similarity_search(
            question,
            k=top_k,
        )

        retrieved_chunk_ids = [
            document.metadata["chunk_id"]
            for document in retrieved_documents
        ]

        context = format_context(retrieved_documents)

        generated_response = generate_answer(
            question,
            retrieved_documents,
        )

        answer = generated_response.answer

        answer_quality = evaluate_answer_quality(
            question=question,
            answer=answer,
            context=context,
            reference_answer=query_data["reference_answer"],
        )

        citation_metrics = evaluate_citations(
            answer=answer,
            retrieved_chunk_ids=retrieved_chunk_ids,
            expected_supporting_chunk_ids=(
                query_data["expected_supporting_chunk_ids"]
            ),
        )

        query_results.append(
            {
                "query_id": query_data["query_id"],
                "query": question,
                "answer": answer,
                "retrieved_chunk_ids": retrieved_chunk_ids,
                "expected_supporting_chunk_ids": (
                    query_data["expected_supporting_chunk_ids"]
                ),
                "answer_quality": answer_quality,
                "citation_metrics": citation_metrics,
            }
        )

    dimensions = {
        "faithfulness": "faithfulness_score",
        "answer_relevance": "normalized_score",
        "context_relevance": "normalized_score",
    }

    aggregate_metrics = {
        dimension: _average_successful_scores(
            query_results,
            dimension,
            score_key,
        )
        for dimension, score_key in dimensions.items()
    }

    evaluation_status = {
        dimension: _count_statuses(query_results, dimension)
        for dimension in dimensions
    }
    aggregate_citation_metrics = _average_citation_metrics(
        query_results
    )

    report = {
        "metadata": {
            "dataset_name": Path(dataset_path).name,
            "dataset_description": dataset.get("description", ""),
            "evaluation_timestamp": (
                datetime.now(timezone.utc).isoformat()
            ),
            "generation_model": settings.llm_model,
            "judge_model": settings.judge_model,
            "embedding_model": settings.embedding_model,
            "top_k": top_k,
            "chunk_count": len(documents),
            "query_count": len(query_results),
            "judge_temperature": settings.judge_temperature,
            "judge_max_tokens": settings.judge_max_tokens,
        },
        "aggregate_metrics": aggregate_metrics,
        "aggregate_citation_metrics": aggregate_citation_metrics,
        "evaluation_status": evaluation_status,
        "query_results": query_results,
        "limitations": [
            "LLM judge scores are model-based estimates, not ground truth.",
            "Faithfulness is evaluated at the factual-claim level.",
            "Citation metrics check reference correctness, not semantic claim support.",
            "Failed and skipped judge evaluations are excluded from score averages.",
            "The evaluation dataset is a controlled benchmark and may not represent production queries.",
        ],
    }

    return report


def build_default_output_path() -> Path:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return DEFAULT_REPORT_DIR / f"answers_{timestamp}.json"


def print_answer_evaluation_report(report: dict) -> None:
    metadata = report["metadata"]

    print("\nAnswer Quality Evaluation")
    print("=" * 60)
    print(f"Dataset: {metadata['dataset_name']}")
    print(f"Generation model: {metadata['generation_model']}")
    print(f"Judge model: {metadata['judge_model']}")
    print(f"Embedding model: {metadata['embedding_model']}")
    print(f"Queries: {metadata['query_count']}")
    print(f"Top K: {metadata['top_k']}")

    print("\nAggregate Metrics")
    print("-" * 60)

    for dimension, result in report["aggregate_metrics"].items():
        score = result["score"]
        successful = result["successful_queries"]

        formatted_score = (
            f"{score:.3f}" if score is not None else "N/A"
        )

        print(
            f"{dimension}: {formatted_score} "
            f"({successful} successful evaluations)"
        )

    print("\nEvaluation Status")
    print("-" * 60)

    for dimension, counts in report["evaluation_status"].items():
        print(
            f"{dimension}: "
            f"{counts['completed']} completed, "
            f"{counts['failed']} failed, "
            f"{counts['skipped']} skipped"
        )

    print("\nAggregate Citation Metrics")
    print("-" * 60)

    for metric, score in report["aggregate_citation_metrics"].items():
        print(f"{metric}: {score:.3f}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Evaluate generated answer quality."
    )

    parser.add_argument(
        "--dataset",
        type=Path,
        default=DEFAULT_DATASET_PATH,
        help="Path to the evaluation dataset JSON file.",
    )

    parser.add_argument(
        "--top-k",
        type=int,
        default=None,
        help="Number of chunks to retrieve per query.",
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Path to save the evaluation report.",
    )

    args = parser.parse_args()

    report = evaluate_answers(
        dataset_path=args.dataset,
        top_k=args.top_k,
    )

    output_path = args.output or build_default_output_path()

    saved_path = save_evaluation_report(
        report,
        output_path,
    )

    print_answer_evaluation_report(report)
    print(f"\nReport saved to: {saved_path}")


if __name__ == "__main__":
    main()