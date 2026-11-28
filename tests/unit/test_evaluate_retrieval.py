
import json
from datetime import datetime
from types import SimpleNamespace

import pytest

import scripts.evaluate_retrieval as evaluation_module

from scripts.evaluate_retrieval import (
    create_evaluation_documents,
    load_evaluation_dataset,
)


@pytest.fixture
def valid_dataset():
    return {
        "description": "Test evaluation dataset",
        "chunks": [
            {
                "chunk_id": "chunk-1",
                "text": "Retrieval augmented generation combines retrieval and generation.",
                "metadata": {
                    "document_id": "doc-1",
                    "filename": "rag.txt",
                },
            },
            {
                "chunk_id": "chunk-2",
                "text": "Vector databases support semantic similarity search.",
                "metadata": {
                    "document_id": "doc-2",
                    "filename": "vectors.txt",
                },
            },
        ],
        "queries": [
            {
                "query_id": "q1",
                "query": "How does RAG work?",
                "relevant_chunk_ids": ["chunk-1"],
                "reference_answer": (
                    "RAG retrieves relevant context and uses it "
                    "to generate a grounded answer."
                ),
                "expected_supporting_chunk_ids": ["chunk-1"],
            }
        ],
    }


def write_dataset(tmp_path, dataset):
    dataset_path = tmp_path / "evaluation.json"
    dataset_path.write_text(
        json.dumps(dataset),
        encoding="utf-8",
    )
    return dataset_path


# ---------------------------------------------------------------------
# Dataset loading and general validation
# ---------------------------------------------------------------------


def test_load_evaluation_dataset_accepts_valid_dataset(
    tmp_path, valid_dataset
):
    dataset_path = write_dataset(tmp_path, valid_dataset)

    result = load_evaluation_dataset(dataset_path)

    assert result == valid_dataset


def test_load_evaluation_dataset_rejects_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError, match="not found"):
        load_evaluation_dataset(tmp_path / "missing.json")


def test_load_evaluation_dataset_rejects_invalid_json(tmp_path):
    dataset_path = tmp_path / "invalid.json"
    dataset_path.write_text("{invalid json", encoding="utf-8")

    with pytest.raises(ValueError, match="Invalid JSON"):
        load_evaluation_dataset(dataset_path)


def test_load_evaluation_dataset_rejects_non_object_root(tmp_path):
    dataset_path = write_dataset(tmp_path, [])

    with pytest.raises(ValueError, match="JSON object"):
        load_evaluation_dataset(dataset_path)


@pytest.mark.parametrize("field", ["chunks", "queries"])
def test_load_evaluation_dataset_rejects_empty_or_missing_sections(
    tmp_path, valid_dataset, field
):
    valid_dataset[field] = []

    with pytest.raises(ValueError, match="non-empty"):
        load_evaluation_dataset(
            write_dataset(tmp_path, valid_dataset)
        )


# ---------------------------------------------------------------------
# Chunk validation
# ---------------------------------------------------------------------


def test_load_evaluation_dataset_rejects_non_object_chunk(
    tmp_path, valid_dataset
):
    valid_dataset["chunks"][0] = "invalid"

    with pytest.raises(ValueError, match="Chunk at index 0"):
        load_evaluation_dataset(
            write_dataset(tmp_path, valid_dataset)
        )


@pytest.mark.parametrize("chunk_id", ["", "   ", None, 123])
def test_load_evaluation_dataset_rejects_invalid_chunk_id(
    tmp_path, valid_dataset, chunk_id
):
    valid_dataset["chunks"][0]["chunk_id"] = chunk_id

    with pytest.raises(ValueError, match="chunk_id"):
        load_evaluation_dataset(
            write_dataset(tmp_path, valid_dataset)
        )


def test_load_evaluation_dataset_rejects_duplicate_chunk_ids(
    tmp_path, valid_dataset
):
    valid_dataset["chunks"][1]["chunk_id"] = "chunk-1"

    with pytest.raises(ValueError, match="Duplicate chunk ID"):
        load_evaluation_dataset(
            write_dataset(tmp_path, valid_dataset)
        )


@pytest.mark.parametrize("text", ["", "   ", None, 123])
def test_load_evaluation_dataset_rejects_invalid_chunk_text(
    tmp_path, valid_dataset, text
):
    valid_dataset["chunks"][0]["text"] = text

    with pytest.raises(ValueError, match="non-empty text"):
        load_evaluation_dataset(
            write_dataset(tmp_path, valid_dataset)
        )


@pytest.mark.parametrize("metadata", [None, [], "invalid"])
def test_load_evaluation_dataset_rejects_invalid_metadata(
    tmp_path, valid_dataset, metadata
):
    valid_dataset["chunks"][0]["metadata"] = metadata

    with pytest.raises(ValueError, match="metadata as a dictionary"):
        load_evaluation_dataset(
            write_dataset(tmp_path, valid_dataset)
        )


@pytest.mark.parametrize(
    "metadata_value",
    [
        None,
        [],
        ["value"],
        {"nested": "value"},
    ],
)
def test_load_evaluation_dataset_rejects_unsupported_metadata_values(
    tmp_path, valid_dataset, metadata_value
):
    valid_dataset["chunks"][0]["metadata"]["extra"] = metadata_value

    with pytest.raises(ValueError, match="metadata"):
        load_evaluation_dataset(
            write_dataset(tmp_path, valid_dataset)
        )


@pytest.mark.parametrize(
    "metadata_value",
    [float("nan"), float("inf"), float("-inf")],
)
def test_load_evaluation_dataset_rejects_non_finite_metadata(
    tmp_path, valid_dataset, metadata_value
):
    valid_dataset["chunks"][0]["metadata"]["score"] = metadata_value

    with pytest.raises(ValueError, match="finite number"):
        load_evaluation_dataset(
            write_dataset(tmp_path, valid_dataset)
        )


# ---------------------------------------------------------------------
# Query structure and retrieval annotation validation
# ---------------------------------------------------------------------


def test_load_evaluation_dataset_rejects_non_object_query(
    tmp_path, valid_dataset
):
    valid_dataset["queries"][0] = "invalid"

    with pytest.raises(ValueError, match="Query at index 0"):
        load_evaluation_dataset(
            write_dataset(tmp_path, valid_dataset)
        )


@pytest.mark.parametrize("query_id", ["", "   ", None, 123])
def test_load_evaluation_dataset_rejects_invalid_query_id(
    tmp_path, valid_dataset, query_id
):
    valid_dataset["queries"][0]["query_id"] = query_id

    with pytest.raises(ValueError, match="query_id"):
        load_evaluation_dataset(
            write_dataset(tmp_path, valid_dataset)
        )


def test_load_evaluation_dataset_rejects_duplicate_query_ids(
    tmp_path, valid_dataset
):
    valid_dataset["queries"].append(
        {
            "query_id": "q1",
            "query": "Another question?",
            "relevant_chunk_ids": ["chunk-2"],
            "reference_answer": (
                "Vector databases enable semantic similarity search."
            ),
            "expected_supporting_chunk_ids": ["chunk-2"],
        }
    )

    with pytest.raises(ValueError, match="Duplicate query ID"):
        load_evaluation_dataset(
            write_dataset(tmp_path, valid_dataset)
        )


@pytest.mark.parametrize("query", ["", "   ", None, 123])
def test_load_evaluation_dataset_rejects_invalid_query_text(
    tmp_path, valid_dataset, query
):
    valid_dataset["queries"][0]["query"] = query

    with pytest.raises(ValueError, match="non-empty query text"):
        load_evaluation_dataset(
            write_dataset(tmp_path, valid_dataset)
        )


def test_load_evaluation_dataset_rejects_empty_relevant_ids(
    tmp_path, valid_dataset
):
    valid_dataset["queries"][0]["relevant_chunk_ids"] = []

    with pytest.raises(ValueError, match="relevant_chunk_ids"):
        load_evaluation_dataset(
            write_dataset(tmp_path, valid_dataset)
        )


def test_load_evaluation_dataset_rejects_invalid_relevant_id(
    tmp_path, valid_dataset
):
    valid_dataset["queries"][0]["relevant_chunk_ids"] = [""]

    with pytest.raises(ValueError, match="invalid relevant chunk ID"):
        load_evaluation_dataset(
            write_dataset(tmp_path, valid_dataset)
        )


def test_load_evaluation_dataset_rejects_duplicate_relevant_ids(
    tmp_path, valid_dataset
):
    valid_dataset["queries"][0]["relevant_chunk_ids"] = [
        "chunk-1",
        "chunk-1",
    ]

    with pytest.raises(ValueError, match="duplicate relevant chunk IDs"):
        load_evaluation_dataset(
            write_dataset(tmp_path, valid_dataset)
        )


def test_load_evaluation_dataset_rejects_unknown_chunk_references(
    tmp_path, valid_dataset
):
    valid_dataset["queries"][0]["relevant_chunk_ids"] = [
        "unknown-chunk"
    ]

    with pytest.raises(ValueError, match="unknown chunk IDs"):
        load_evaluation_dataset(
            write_dataset(tmp_path, valid_dataset)
        )


# ---------------------------------------------------------------------
# Answer evaluation annotation validation
# ---------------------------------------------------------------------


def test_load_evaluation_dataset_rejects_missing_reference_answer(
    tmp_path, valid_dataset
):
    del valid_dataset["queries"][0]["reference_answer"]

    with pytest.raises(
        ValueError,
        match="non-empty reference_answer",
    ):
        load_evaluation_dataset(
            write_dataset(tmp_path, valid_dataset)
        )


@pytest.mark.parametrize("reference_answer", ["", "   "])
def test_load_evaluation_dataset_rejects_empty_reference_answer(
    tmp_path, valid_dataset, reference_answer
):
    valid_dataset["queries"][0]["reference_answer"] = reference_answer

    with pytest.raises(
        ValueError,
        match="non-empty reference_answer",
    ):
        load_evaluation_dataset(
            write_dataset(tmp_path, valid_dataset)
        )


def test_load_evaluation_dataset_rejects_missing_supporting_ids(
    tmp_path, valid_dataset
):
    del valid_dataset["queries"][0]["expected_supporting_chunk_ids"]

    with pytest.raises(
        ValueError,
        match="expected_supporting_chunk_ids",
    ):
        load_evaluation_dataset(
            write_dataset(tmp_path, valid_dataset)
        )


def test_load_evaluation_dataset_rejects_empty_supporting_ids(
    tmp_path, valid_dataset
):
    valid_dataset["queries"][0]["expected_supporting_chunk_ids"] = []

    with pytest.raises(
        ValueError,
        match="expected_supporting_chunk_ids",
    ):
        load_evaluation_dataset(
            write_dataset(tmp_path, valid_dataset)
        )


@pytest.mark.parametrize(
    "supporting_ids",
    [
        [""],
        ["   "],
        [None],
        [123],
    ],
)
def test_load_evaluation_dataset_rejects_invalid_supporting_ids(
    tmp_path, valid_dataset, supporting_ids
):
    valid_dataset["queries"][0][
        "expected_supporting_chunk_ids"
    ] = supporting_ids

    with pytest.raises(
        ValueError,
        match="invalid expected supporting chunk ID",
    ):
        load_evaluation_dataset(
            write_dataset(tmp_path, valid_dataset)
        )


def test_load_evaluation_dataset_rejects_duplicate_supporting_ids(
    tmp_path, valid_dataset
):
    valid_dataset["queries"][0][
        "expected_supporting_chunk_ids"
    ] = ["chunk-1", "chunk-1"]

    with pytest.raises(
        ValueError,
        match="duplicate expected supporting chunk IDs",
    ):
        load_evaluation_dataset(
            write_dataset(tmp_path, valid_dataset)
        )


def test_load_evaluation_dataset_rejects_unknown_supporting_ids(
    tmp_path, valid_dataset
):
    valid_dataset["queries"][0][
        "expected_supporting_chunk_ids"
    ] = ["unknown-chunk"]

    with pytest.raises(
        ValueError,
        match="unknown expected supporting",
    ):
        load_evaluation_dataset(
            write_dataset(tmp_path, valid_dataset)
        )


# ---------------------------------------------------------------------
# Evaluation document creation
# ---------------------------------------------------------------------


def test_create_evaluation_documents_preserves_metadata(
    valid_dataset,
):
    documents = create_evaluation_documents(valid_dataset["chunks"])

    assert len(documents) == 2

    assert documents[0].page_content == (
        valid_dataset["chunks"][0]["text"]
    )

    assert documents[0].metadata == {
        "document_id": "doc-1",
        "filename": "rag.txt",
        "chunk_id": "chunk-1",
    }


# ---------------------------------------------------------------------
# Retrieval evaluation
# ---------------------------------------------------------------------


def test_evaluate_retrieval_returns_structured_report(
    tmp_path, valid_dataset, monkeypatch
):
    dataset_path = write_dataset(tmp_path, valid_dataset)

    class FakeVectorStore:
        def __init__(self, **kwargs):
            self.documents = []

        def add_documents(self, documents, ids):
            self.documents = documents

        def similarity_search(self, query, k):
            return [
                SimpleNamespace(
                    metadata={"chunk_id": "chunk-1"}
                )
            ]

    monkeypatch.setattr(
        evaluation_module,
        "get_embeddings",
        lambda: object(),
    )

    monkeypatch.setattr(
        evaluation_module,
        "Chroma",
        FakeVectorStore,
    )

    monkeypatch.setattr(
        evaluation_module.settings,
        "embedding_model",
        "test-embedding-model",
    )

    report = evaluation_module.evaluate_retrieval(
        dataset_path=dataset_path,
        top_k=2,
    )

    assert report["metadata"]["dataset_name"] == "evaluation.json"

    assert report["metadata"]["dataset_description"] == (
        "Test evaluation dataset"
    )

    assert report["metadata"]["embedding_model"] == (
        "test-embedding-model"
    )

    assert report["metadata"]["top_k"] == 2
    assert report["metadata"]["chunk_count"] == 2
    assert report["metadata"]["query_count"] == 1

    datetime.fromisoformat(
        report["metadata"]["evaluation_timestamp"]
    )

    assert report["aggregate_metrics"] == {
        "precision_at_k": 0.5,
        "recall_at_k": 1.0,
        "hit_rate_at_k": 1.0,
        "mrr": 1.0,
    }

    assert report["query_results"] == [
        {
            "query_id": "q1",
            "query": "How does RAG work?",
            "retrieved_chunk_ids": ["chunk-1"],
            "relevant_chunk_ids": ["chunk-1"],
            "precision_at_k": 0.5,
            "recall_at_k": 1.0,
            "hit_rate_at_k": 1.0,
            "reciprocal_rank": 1.0,
        }
    ]


def test_evaluate_retrieval_rejects_invalid_top_k(tmp_path):
    with pytest.raises(ValueError, match="positive integer"):
        evaluation_module.evaluate_retrieval(
            dataset_path=tmp_path / "unused.json",
            top_k=0,
        )


# ---------------------------------------------------------------------
# Report persistence and presentation
# ---------------------------------------------------------------------


def test_save_evaluation_report_creates_parent_directories(tmp_path):
    report = {
        "metadata": {"top_k": 3},
        "aggregate_metrics": {"mrr": 0.75},
        "query_results": [],
    }

    output_path = tmp_path / "nested" / "reports" / "report.json"

    saved_path = evaluation_module.save_evaluation_report(
        report,
        output_path,
    )

    assert saved_path == output_path
    assert output_path.exists()

    with output_path.open("r", encoding="utf-8") as file:
        saved_report = json.load(file)

    assert saved_report == report


def test_build_default_output_path_uses_reports_directory():
    output_path = evaluation_module.build_default_output_path()

    assert output_path.parent == evaluation_module.DEFAULT_REPORT_DIR
    assert output_path.name.startswith("retrieval_")
    assert output_path.suffix == ".json"


def test_print_evaluation_report_displays_aggregate_metrics(capsys):
    report = {
        "metadata": {
            "dataset_name": "evaluation.json",
            "embedding_model": "test-model",
            "chunk_count": 10,
            "query_count": 2,
            "top_k": 3,
        },
        "aggregate_metrics": {
            "precision_at_k": 0.5,
            "recall_at_k": 0.75,
            "hit_rate_at_k": 1.0,
            "mrr": 0.8,
        },
        "query_results": [],
    }

    evaluation_module.print_evaluation_report(report)

    output = capsys.readouterr().out

    assert "evaluation.json" in output
    assert "test-model" in output
    assert "Mean Reciprocal Rank: 0.800" in output
    assert "Average Precision@3: 0.500" in output


def test_evaluate_retrieval_supports_mmr(
    tmp_path, valid_dataset, monkeypatch
):
    dataset_path = write_dataset(tmp_path, valid_dataset)

    class FakeMMRVectorStore:
        last_arguments = None

        def __init__(self, **kwargs):
            pass

        def add_documents(self, documents, ids):
            pass

        def max_marginal_relevance_search(
            self, query, k, fetch_k, lambda_mult
        ):
            self.last_arguments = {
                "query": query,
                "k": k,
                "fetch_k": fetch_k,
                "lambda_mult": lambda_mult,
            }
            return [
                SimpleNamespace(metadata={"chunk_id": "chunk-1"})
            ]

    monkeypatch.setattr(
        evaluation_module,
        "get_embeddings",
        lambda: object(),
    )
    monkeypatch.setattr(
        evaluation_module,
        "Chroma",
        FakeMMRVectorStore,
    )

    report = evaluation_module.evaluate_retrieval(
        dataset_path=dataset_path,
        top_k=2,
        strategy="mmr",
        fetch_k=5,
        lambda_mult=0.3,
    )

    assert report["metadata"]["strategy"] == "mmr"
    assert report["metadata"]["fetch_k"] == 5
    assert report["metadata"]["lambda_mult"] == 0.3
    assert report["query_results"][0]["retrieved_chunk_ids"] == [
        "chunk-1"
    ]


@pytest.mark.parametrize(
    "strategy",
    ["invalid", "", None],
)
def test_evaluate_retrieval_rejects_invalid_strategy(strategy):
    with pytest.raises(ValueError, match="strategy"):
        evaluation_module.evaluate_retrieval(strategy=strategy)


@pytest.mark.parametrize(
    "fetch_k",
    [0, -1, 1, 2.5, "5", True],
)
def test_evaluate_retrieval_rejects_invalid_fetch_k(fetch_k):
    with pytest.raises(ValueError, match="fetch_k"):
        evaluation_module.evaluate_retrieval(
            top_k=2,
            strategy="mmr",
            fetch_k=fetch_k,
        )


@pytest.mark.parametrize(
    "lambda_mult",
    [-0.1, 1.1, float("nan"), float("inf"), True, "0.5"],
)
def test_evaluate_retrieval_rejects_invalid_lambda_mult(lambda_mult):
    with pytest.raises(ValueError, match="lambda_mult"):
        evaluation_module.evaluate_retrieval(
            strategy="mmr",
            lambda_mult=lambda_mult,
        )
