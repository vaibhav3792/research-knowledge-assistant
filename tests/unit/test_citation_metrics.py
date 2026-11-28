
import pytest

from app.evaluation.citation_metrics import evaluate_citations


def test_evaluate_citations_returns_perfect_scores():
    result = evaluate_citations(
        answer="RAG retrieves documents. [SOURCE: rag-001]",
        retrieved_chunk_ids=["rag-001", "rag-002"],
        expected_supporting_chunk_ids=["rag-001"],
    )

    assert result["cited_chunk_ids"] == ["rag-001"]
    assert result["valid_cited_chunk_ids"] == ["rag-001"]
    assert result["invalid_citation_ids"] == []
    assert result["citation_validity"] == 1.0
    assert result["citation_precision"] == 1.0
    assert result["citation_recall"] == 1.0
    assert result["citation_coverage"] == 1.0


def test_evaluate_citations_calculates_partial_precision_and_recall():
    result = evaluate_citations(
        answer=(
            "RAG retrieves documents. [SOURCE: rag-001] "
            "Vector databases store embeddings. [SOURCE: vector-001] "
            "Another claim. [SOURCE: fabricated-001]"
        ),
        retrieved_chunk_ids=[
            "rag-001",
            "vector-001",
            "rag-002",
        ],
        expected_supporting_chunk_ids=["rag-001", "rag-002"],
    )

    assert result["citation_validity"] == pytest.approx(2 / 3)
    assert result["citation_precision"] == pytest.approx(1 / 3)
    assert result["citation_recall"] == pytest.approx(1 / 2)
    assert result["invalid_citation_ids"] == ["fabricated-001"]
    assert result["missing_expected_chunk_ids"] == ["rag-002"]


def test_evaluate_citations_deduplicates_repeated_citations():
    result = evaluate_citations(
        answer=(
            "First claim. [SOURCE: rag-001] "
            "Second claim. [SOURCE: rag-001]"
        ),
        retrieved_chunk_ids=["rag-001"],
        expected_supporting_chunk_ids=["rag-001"],
    )

    assert result["cited_chunk_ids"] == ["rag-001"]
    assert result["duplicate_citation_count"] == 1
    assert result["citation_precision"] == 1.0
    assert result["citation_recall"] == 1.0


def test_evaluate_citations_handles_no_citations():
    result = evaluate_citations(
        answer="RAG retrieves relevant documents.",
        retrieved_chunk_ids=["rag-001"],
        expected_supporting_chunk_ids=["rag-001"],
    )

    assert result["cited_chunk_ids"] == []
    assert result["citation_validity"] == 0.0
    assert result["citation_precision"] == 0.0
    assert result["citation_recall"] == 0.0
    assert result["citation_coverage"] == 0.0
    assert result["missing_expected_chunk_ids"] == ["rag-001"]


def test_evaluate_citations_detects_expected_evidence_not_retrieved():
    result = evaluate_citations(
        answer="RAG retrieves documents. [SOURCE: rag-001]",
        retrieved_chunk_ids=["rag-001"],
        expected_supporting_chunk_ids=["rag-001", "rag-002"],
    )

    assert result["citation_recall"] == 0.5
    assert result["missing_expected_chunk_ids"] == ["rag-002"]
    assert result["expected_not_retrieved_ids"] == ["rag-002"]


def test_evaluate_citations_rejects_non_string_answer():
    with pytest.raises(TypeError, match="answer must be a string"):
        evaluate_citations(
            answer=None,
            retrieved_chunk_ids=["rag-001"],
            expected_supporting_chunk_ids=["rag-001"],
        )


@pytest.mark.parametrize(
    "retrieved_ids",
    [
        None,
        "rag-001",
        ["rag-001", ""],
        ["rag-001", "   "],
        ["rag-001", None],
        ["rag-001", 123],
        ["rag-001", "rag-001"],
    ],
)
def test_evaluate_citations_rejects_invalid_retrieved_ids(
    retrieved_ids,
):
    with pytest.raises((TypeError, ValueError)):
        evaluate_citations(
            answer="Answer. [SOURCE: rag-001]",
            retrieved_chunk_ids=retrieved_ids,
            expected_supporting_chunk_ids=["rag-001"],
        )


@pytest.mark.parametrize(
    "expected_ids",
    [
        None,
        "rag-001",
        [],
        ["rag-001", ""],
        ["rag-001", "   "],
        ["rag-001", None],
        ["rag-001", 123],
        ["rag-001", "rag-001"],
    ],
)
def test_evaluate_citations_rejects_invalid_expected_supporting_ids(
    expected_ids,
):
    with pytest.raises((TypeError, ValueError)):
        evaluate_citations(
            answer="Answer. [SOURCE: rag-001]",
            retrieved_chunk_ids=["rag-001"],
            expected_supporting_chunk_ids=expected_ids,
        )


def test_evaluate_citations_does_not_credit_expected_but_unretrieved_citation():
    result = evaluate_citations(
        answer=(
            "RAG retrieves documents. [SOURCE: rag-001] "
            "Another claim. [SOURCE: rag-002]"
        ),
        retrieved_chunk_ids=["rag-001"],
        expected_supporting_chunk_ids=["rag-001", "rag-002"],
    )

    assert result["valid_cited_chunk_ids"] == ["rag-001"]
    assert result["invalid_citation_ids"] == ["rag-002"]
    assert result["citation_validity"] == 0.5
    assert result["citation_precision"] == 0.5
    assert result["citation_recall"] == 0.5
    assert result["expected_not_retrieved_ids"] == ["rag-002"]


@pytest.mark.parametrize(
    "answer",
    [
        "[SOURCE: ]",
        "[SOURCE:]",
        "[SOURCE rag-001]",
        "[SOURCE: rag-001",
        "[SOURCE: rag-001]]",
        "[source: rag-001]",
    ],
)
def test_evaluate_citations_detects_malformed_markers(answer):
    result = evaluate_citations(
        answer=answer,
        retrieved_chunk_ids=["rag-001"],
        expected_supporting_chunk_ids=["rag-001"],
    )

    assert result["cited_chunk_ids"] == []
    assert result["malformed_citation_count"] == 1
    assert len(result["malformed_citations"]) == 1
    assert result["citation_validity"] == 0.0
    assert result["citation_precision"] == 0.0
    assert result["citation_recall"] == 0.0


def test_evaluate_citations_extracts_valid_citation_alongside_malformed():
    result = evaluate_citations(
        answer=(
            "Valid evidence. [SOURCE: rag-001] "
            "Malformed evidence. [SOURCE:]"
        ),
        retrieved_chunk_ids=["rag-001"],
        expected_supporting_chunk_ids=["rag-001"],
    )

    assert result["cited_chunk_ids"] == ["rag-001"]
    assert result["valid_cited_chunk_ids"] == ["rag-001"]
    assert result["malformed_citation_count"] == 1
    assert result["citation_precision"] == 1.0
    assert result["citation_recall"] == 1.0


def test_evaluate_citations_keeps_fabricated_and_malformed_separate():
    result = evaluate_citations(
        answer=(
            "Fabricated citation. [SOURCE: fake-001] "
            "Malformed citation. [SOURCE:]"
        ),
        retrieved_chunk_ids=["rag-001"],
        expected_supporting_chunk_ids=["rag-001"],
    )

    assert result["cited_chunk_ids"] == ["fake-001"]
    assert result["invalid_citation_ids"] == ["fake-001"]
    assert result["malformed_citation_count"] == 1
    assert result["malformed_citations"] == ["[SOURCE:]"]


def test_evaluate_citations_accepts_opaque_chunk_ids():
    result = evaluate_citations(
        answer="[SOURCE: custom-chunk_identifier.123]",
        retrieved_chunk_ids=["custom-chunk_identifier.123"],
        expected_supporting_chunk_ids=["custom-chunk_identifier.123"],
    )

    assert result["cited_chunk_ids"] == [
        "custom-chunk_identifier.123"
    ]
    assert result["malformed_citation_count"] == 0
    assert result["citation_precision"] == 1.0


def test_evaluate_citations_handles_unclosed_marker_before_valid_marker():
    result = evaluate_citations(
        answer=(
            "[SOURCE: broken citation "
            "[SOURCE: rag-001]"
        ),
        retrieved_chunk_ids=["rag-001"],
        expected_supporting_chunk_ids=["rag-001"],
    )

    assert result["cited_chunk_ids"] == ["rag-001"]
    assert result["malformed_citation_count"] == 1
    assert result["citation_precision"] == 1.0


def test_evaluate_citations_accepts_full_width_source_format():
    result = evaluate_citations(
        answer="RAG retrieves documents. 【SOURCE: rag-001】",
        retrieved_chunk_ids=["rag-001"],
        expected_supporting_chunk_ids=["rag-001"],
    )

    assert result["cited_chunk_ids"] == ["rag-001"]
    assert result["citation_precision"] == 1.0
    assert result["citation_recall"] == 1.0
    assert result["malformed_citation_count"] == 0


def test_evaluate_citations_accepts_full_width_bare_chunk_id():
    result = evaluate_citations(
        answer="Metadata filtering is supported 【vector-002】",
        retrieved_chunk_ids=["vector-002"],
        expected_supporting_chunk_ids=["vector-002"],
    )

    assert result["cited_chunk_ids"] == ["vector-002"]
    assert result["citation_precision"] == 1.0
    assert result["citation_recall"] == 1.0


def test_evaluate_citations_detects_fabricated_full_width_citation():
    result = evaluate_citations(
        answer="Unsupported claim 【fake-001】",
        retrieved_chunk_ids=["rag-001"],
        expected_supporting_chunk_ids=["rag-001"],
    )

    assert result["cited_chunk_ids"] == ["fake-001"]
    assert result["invalid_citation_ids"] == ["fake-001"]
    assert result["citation_validity"] == 0.0


def test_evaluate_citations_detects_malformed_full_width_source():
    result = evaluate_citations(
        answer="Invalid reference 【SOURCE: 】",
        retrieved_chunk_ids=["rag-001"],
        expected_supporting_chunk_ids=["rag-001"],
    )

    assert result["cited_chunk_ids"] == []
    assert result["malformed_citation_count"] == 1
