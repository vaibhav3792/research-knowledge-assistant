
from dataclasses import dataclass


@dataclass(frozen=True)
class RetrievalMetrics:
    """Evaluation metrics for a single retrieval query."""

    precision_at_k: float
    recall_at_k: float
    hit_rate_at_k: float
    reciprocal_rank: float


def calculate_retrieval_metrics(
    retrieved_ids: list[str],
    relevant_ids: set[str],
    k: int,
) -> RetrievalMetrics:
    """
    Calculate retrieval metrics for a single query.

    Precision@K uses K as its denominator, even when fewer than K
    results are returned.

    Reciprocal rank is based on the position of the first relevant
    result within the top K retrieved results. It is zero when no
    relevant result appears in the top K.
    """
    if isinstance(k, bool) or not isinstance(k, int) or k <= 0:
        raise ValueError("k must be a positive integer.")

    if not relevant_ids:
        raise ValueError("relevant_ids must not be empty.")

    if len(retrieved_ids) != len(set(retrieved_ids)):
        raise ValueError("retrieved_ids must not contain duplicate IDs.")

    top_k_ids = retrieved_ids[:k]

    relevant_retrieved = len(set(top_k_ids) & relevant_ids)

    precision = relevant_retrieved / k
    recall = relevant_retrieved / len(relevant_ids)
    hit_rate = 1.0 if relevant_retrieved > 0 else 0.0

    reciprocal_rank = 0.0

    for rank, chunk_id in enumerate(top_k_ids, start=1):
        if chunk_id in relevant_ids:
            reciprocal_rank = 1.0 / rank
            break

    return RetrievalMetrics(
        precision_at_k=precision,
        recall_at_k=recall,
        hit_rate_at_k=hit_rate,
        reciprocal_rank=reciprocal_rank,
    )


def calculate_average_metrics(
    metrics: list[RetrievalMetrics],
) -> RetrievalMetrics:
    """
    Calculate macro-averaged retrieval metrics across queries.

    The average reciprocal rank is Mean Reciprocal Rank (MRR).
    """
    if not metrics:
        raise ValueError("metrics must contain at least one item.")

    count = len(metrics)

    return RetrievalMetrics(
        precision_at_k=sum(
            metric.precision_at_k for metric in metrics
        ) / count,
        recall_at_k=sum(
            metric.recall_at_k for metric in metrics
        ) / count,
        hit_rate_at_k=sum(
            metric.hit_rate_at_k for metric in metrics
        ) / count,
        reciprocal_rank=sum(
            metric.reciprocal_rank for metric in metrics
        ) / count,
    )
