import pytest

import app.evaluation.judge as judge_module


def test_extract_json_accepts_plain_json():
    result = judge_module._extract_json('{"score": 5}')

    assert result == {"score": 5}


def test_extract_json_accepts_markdown_fence():
    result = judge_module._extract_json(
        '```json\n{"score": 4}\n```'
    )

    assert result == {"score": 4}


@pytest.mark.parametrize(
    "response",
    [
        "",
        "not json",
        "[]",
        "null",
    ],
)
def test_extract_json_rejects_invalid_responses(response):
    with pytest.raises(ValueError):
        judge_module._extract_json(response)


def test_judge_faithfulness_calculates_claim_score(monkeypatch):
    monkeypatch.setattr(
        judge_module,
        "_invoke_judge",
        lambda prompt: {
            "claims": [
                {
                    "claim": "Claim one",
                    "verdict": "supported",
                    "explanation": "Supported by context.",
                },
                {
                    "claim": "Claim two",
                    "verdict": "unsupported",
                    "explanation": "Not present in context.",
                },
                {
                    "claim": "Claim three",
                    "verdict": "uncertain",
                    "explanation": "Evidence is ambiguous.",
                },
            ]
        },
    )

    result = judge_module.judge_faithfulness(
        question="Question?",
        context="Some context.",
        answer="Some answer.",
    )

    assert result["claim_count"] == 3
    assert result["supported_claim_count"] == 1
    assert result["unsupported_claim_count"] == 1
    assert result["uncertain_claim_count"] == 1
    assert result["faithfulness_score"] == pytest.approx(1 / 3)


@pytest.mark.parametrize(
    "score",
    [0, 6, 2.5, True, "5"],
)
def test_judge_rating_rejects_invalid_scores(monkeypatch, score):
    monkeypatch.setattr(
        judge_module,
        "_invoke_judge",
        lambda prompt: {
            "score": score,
            "reasoning": "Some reasoning.",
        },
    )

    with pytest.raises(ValueError, match="integer from 1 to 5"):
        judge_module.judge_answer_relevance(
            question="Question?",
            answer="Answer.",
            reference_answer="Reference.",
        )


def test_judge_rating_normalizes_score(monkeypatch):
    monkeypatch.setattr(
        judge_module,
        "_invoke_judge",
        lambda prompt: {
            "score": 4,
            "reasoning": "The answer covers most key points.",
        },
    )

    result = judge_module.judge_answer_relevance(
        question="Question?",
        answer="Answer.",
        reference_answer="Reference.",
    )

    assert result["score"] == 4
    assert result["normalized_score"] == pytest.approx(0.75)