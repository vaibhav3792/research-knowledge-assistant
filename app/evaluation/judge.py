import json
import re
from functools import lru_cache

from langchain_groq import ChatGroq

from app.core.config import settings
from app.evaluation.prompts import (
    ANSWER_RELEVANCE_PROMPT,
    CONTEXT_RELEVANCE_PROMPT,
    FAITHFULNESS_PROMPT,
)


@lru_cache(maxsize=1)
def get_judge_llm() -> ChatGroq:
    if settings.groq_api_key is None:
        raise ValueError(
            "GROQ_API_KEY is not configured. "
            "Please set it in your .env file."
        )

    return ChatGroq(
        model=settings.judge_model,
        temperature=settings.judge_temperature,
        max_tokens=settings.judge_max_tokens,
        api_key=settings.groq_api_key.get_secret_value(),
    )


def _extract_json(response: str) -> dict:
    if not isinstance(response, str) or not response.strip():
        raise ValueError("Judge returned an empty response.")

    content = response.strip()

    # Accept a JSON object wrapped in a Markdown code fence.
    if content.startswith("```"):
        content = re.sub(
            r"^```(?:json)?\s*",
            "",
            content,
            count=1,
            flags=re.IGNORECASE,
        )
        content = re.sub(r"\s*```$", "", content, count=1)

    try:
        result = json.loads(content)
    except json.JSONDecodeError as exc:
        raise ValueError("Judge returned invalid JSON.") from exc

    if not isinstance(result, dict):
        raise ValueError("Judge response must be a JSON object.")

    return result


def _invoke_judge(prompt: str) -> dict:
    response = get_judge_llm().invoke(prompt)
    content = getattr(response, "content", response)

    # Some model integrations return content as text blocks.
    if isinstance(content, list):
        content = "".join(
            block.get("text", "")
            for block in content
            if isinstance(block, dict)
        )

    return _extract_json(content)


def judge_faithfulness(
    question: str,
    context: str,
    answer: str,
) -> dict:
    prompt = FAITHFULNESS_PROMPT.format(
        question=question,
        context=context,
        answer=answer,
    )

    result = _invoke_judge(prompt)
    claims = result.get("claims")

    if not isinstance(claims, list):
        raise ValueError("Faithfulness response must contain a claims list.")

    validated_claims = []

    for index, claim in enumerate(claims):
        if not isinstance(claim, dict):
            raise ValueError(
                f"Faithfulness claim at index {index} must be an object."
            )

        claim_text = claim.get("claim")
        verdict = claim.get("verdict")
        explanation = claim.get("explanation")

        if not isinstance(claim_text, str) or not claim_text.strip():
            raise ValueError(
                f"Faithfulness claim at index {index} has invalid text."
            )

        if verdict not in {"supported", "unsupported", "uncertain"}:
            raise ValueError(
                f"Faithfulness claim at index {index} has invalid verdict."
            )

        if not isinstance(explanation, str):
            raise ValueError(
                f"Faithfulness claim at index {index} has invalid explanation."
            )

        validated_claims.append(
            {
                "claim": claim_text.strip(),
                "verdict": verdict,
                "explanation": explanation.strip(),
            }
        )

    if not validated_claims:
        raise ValueError(
            "Faithfulness judge identified no factual claims."
        )

    supported = sum(
        claim["verdict"] == "supported"
        for claim in validated_claims
    )
    unsupported = sum(
        claim["verdict"] == "unsupported"
        for claim in validated_claims
    )
    uncertain = sum(
        claim["verdict"] == "uncertain"
        for claim in validated_claims
    )

    # Uncertain claims remain in the denominator. This avoids
    # inflating faithfulness when the judge cannot verify a claim.
    score = supported / len(validated_claims)

    return {
        "claims": validated_claims,
        "claim_count": len(validated_claims),
        "supported_claim_count": supported,
        "unsupported_claim_count": unsupported,
        "uncertain_claim_count": uncertain,
        "faithfulness_score": score,
    }


def _judge_rating(prompt: str) -> dict:
    result = _invoke_judge(prompt)

    score = result.get("score")
    reasoning = result.get("reasoning")

    if (
        isinstance(score, bool)
        or not isinstance(score, int)
        or not 1 <= score <= 5
    ):
        raise ValueError("Judge score must be an integer from 1 to 5.")

    if not isinstance(reasoning, str) or not reasoning.strip():
        raise ValueError("Judge reasoning must be a non-empty string.")

    return {
        "score": score,
        "normalized_score": (score - 1) / 4,
        "reasoning": reasoning.strip(),
    }


def judge_answer_relevance(
    question: str,
    answer: str,
    reference_answer: str,
) -> dict:
    prompt = ANSWER_RELEVANCE_PROMPT.format(
        question=question,
        answer=answer,
        reference_answer=reference_answer,
    )
    return _judge_rating(prompt)


def judge_context_relevance(
    question: str,
    context: str,
) -> dict:
    prompt = CONTEXT_RELEVANCE_PROMPT.format(
        question=question,
        context=context,
    )
    return _judge_rating(prompt)