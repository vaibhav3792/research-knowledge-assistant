from app.evaluation.judge import (
    judge_answer_relevance,
    judge_context_relevance,
    judge_faithfulness,
)


def _run_judge(function, **kwargs) -> dict:
    try:
        return {
            "status": "completed",
            "result": function(**kwargs),
            "error": None,
        }
    except Exception as exc:
        return {
            "status": "failed",
            "result": None,
            "error": f"{type(exc).__name__}: {exc}",
        }


def evaluate_answer_quality(
    question: str,
    answer: str,
    context: str,
    reference_answer: str,
) -> dict:
    """
    Evaluate faithfulness, answer relevance, and context relevance.

    Faithfulness does not receive the reference answer.
    """

    if not isinstance(question, str) or not question.strip():
        raise ValueError("question must be a non-empty string")

    if not isinstance(answer, str) or not answer.strip():
        raise ValueError("answer must be a non-empty string")

    if not isinstance(context, str):
        raise TypeError("context must be a string")

    if (
        not isinstance(reference_answer, str)
        or not reference_answer.strip()
    ):
        raise ValueError("reference_answer must be a non-empty string")

    if context.strip():
        faithfulness = _run_judge(
            judge_faithfulness,
            question=question,
            context=context,
            answer=answer,
        )
    else:
        faithfulness = {
            "status": "skipped",
            "result": None,
            "error": "No retrieved context was available.",
        }

    answer_relevance = _run_judge(
        judge_answer_relevance,
        question=question,
        answer=answer,
        reference_answer=reference_answer,
    )

    context_relevance = _run_judge(
        judge_context_relevance,
        question=question,
        context=context,
    )

    return {
        "faithfulness": faithfulness,
        "answer_relevance": answer_relevance,
        "context_relevance": context_relevance,
    }