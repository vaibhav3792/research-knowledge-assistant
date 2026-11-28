import app.evaluation.answer_metrics as metrics_module


def test_evaluate_answer_quality_runs_all_three_judges(monkeypatch):
    monkeypatch.setattr(
        metrics_module,
        "judge_faithfulness",
        lambda **kwargs: {"faithfulness_score": 1.0},
    )
    monkeypatch.setattr(
        metrics_module,
        "judge_answer_relevance",
        lambda **kwargs: {"normalized_score": 0.75},
    )
    monkeypatch.setattr(
        metrics_module,
        "judge_context_relevance",
        lambda **kwargs: {"normalized_score": 1.0},
    )

    result = metrics_module.evaluate_answer_quality(
        question="What is RAG?",
        answer="RAG retrieves context. [SOURCE: rag-001]",
        context="RAG retrieves relevant context.",
        reference_answer="RAG retrieves context to ground generation.",
    )

    assert result["faithfulness"]["status"] == "completed"
    assert result["answer_relevance"]["status"] == "completed"
    assert result["context_relevance"]["status"] == "completed"
    assert result["faithfulness"]["result"]["faithfulness_score"] == 1.0


def test_evaluate_answer_quality_skips_faithfulness_without_context(
    monkeypatch,
):
    monkeypatch.setattr(
        metrics_module,
        "judge_faithfulness",
        lambda **kwargs: (_ for _ in ()).throw(
            AssertionError("Faithfulness judge should not run.")
        ),
    )
    monkeypatch.setattr(
        metrics_module,
        "judge_answer_relevance",
        lambda **kwargs: {"normalized_score": 0.75},
    )
    monkeypatch.setattr(
        metrics_module,
        "judge_context_relevance",
        lambda **kwargs: {"normalized_score": 0.0},
    )

    result = metrics_module.evaluate_answer_quality(
        question="What is RAG?",
        answer="The available documents do not provide a sufficient answer.",
        context="",
        reference_answer="RAG retrieves context to ground generation.",
    )

    assert result["faithfulness"]["status"] == "skipped"
    assert result["answer_relevance"]["status"] == "completed"
    assert result["context_relevance"]["status"] == "completed"


def test_evaluate_answer_quality_records_judge_failure(monkeypatch):
    def failing_judge(**kwargs):
        raise RuntimeError("Judge unavailable")

    monkeypatch.setattr(
        metrics_module,
        "judge_faithfulness",
        failing_judge,
    )
    monkeypatch.setattr(
        metrics_module,
        "judge_answer_relevance",
        lambda **kwargs: {"normalized_score": 0.75},
    )
    monkeypatch.setattr(
        metrics_module,
        "judge_context_relevance",
        lambda **kwargs: {"normalized_score": 1.0},
    )

    result = metrics_module.evaluate_answer_quality(
        question="What is RAG?",
        answer="RAG retrieves context.",
        context="RAG retrieves relevant context.",
        reference_answer="RAG retrieves context to ground generation.",
    )

    assert result["faithfulness"]["status"] == "failed"
    assert "Judge unavailable" in result["faithfulness"]["error"]
    assert result["answer_relevance"]["status"] == "completed"
    assert result["context_relevance"]["status"] == "completed"