
import re


SOURCE_MARKER_PATTERN = re.compile(r"\[SOURCE\b", re.IGNORECASE)

VALID_CITATION_PATTERN = re.compile(
    r"\[SOURCE:\s*([^\[\]\r\n]*?)\s*\]"
)


def _validate_chunk_ids(
    chunk_ids: list[str],
    field_name: str,
) -> None:
    """Validate a list of unique, non-empty chunk IDs."""

    if not isinstance(chunk_ids, list):
        raise TypeError(f"{field_name} must be a list")

    if any(
        not isinstance(chunk_id, str) or not chunk_id.strip()
        for chunk_id in chunk_ids
    ):
        raise ValueError(
            f"{field_name} must contain only non-empty strings"
        )

    if len(chunk_ids) != len(set(chunk_ids)):
        raise ValueError(f"{field_name} must not contain duplicates")



def _extract_citations(answer: str) -> tuple[list[str], list[str], int]:
    """Extract unique valid IDs, malformed markers, and valid occurrences."""

    # Normalize full-width citations used by some LLM responses.
    # Example: 【SOURCE: rag-001】 -> [SOURCE: rag-001]
    # Example: 【vector-002】 -> [SOURCE: vector-002]
    answer = re.sub(
        r"【(?!SOURCE\b)([A-Za-z0-9][A-Za-z0-9._:-]*)】",
        r"[SOURCE: \1]",
        answer,
    )
    answer = answer.replace("【", "[").replace("】", "]")

    cited_ids = []
    malformed_citations = []
    valid_occurrence_count = 0

    for match in SOURCE_MARKER_PATTERN.finditer(answer):
        start = match.start()

        newline_positions = [
            position
            for position in (
                answer.find("\n", start),
                answer.find("\r", start),
            )
            if position != -1
        ]

        line_end = (
            min(newline_positions)
            if newline_positions
            else len(answer)
        )

        closing_bracket = answer.find("]", start)

        if closing_bracket == -1 or closing_bracket >= line_end:
            malformed_citations.append(
                answer[start:line_end].strip()
            )
            continue

        candidate = answer[start:closing_bracket + 1]

        if (
            closing_bracket + 1 < len(answer)
            and answer[closing_bracket + 1] == "]"
        ):
            malformed_citations.append(candidate + "]")
            continue

        citation_match = VALID_CITATION_PATTERN.fullmatch(candidate)

        if citation_match is None:
            malformed_citations.append(candidate)
            continue

        chunk_id = citation_match.group(1).strip()

        if not chunk_id:
            malformed_citations.append(candidate)
            continue

        valid_occurrence_count += 1
        cited_ids.append(chunk_id)

    return (
        list(dict.fromkeys(cited_ids)),
        malformed_citations,
        valid_occurrence_count,
    )


def evaluate_citations(
    answer: str,
    retrieved_chunk_ids: list[str],
    expected_supporting_chunk_ids: list[str],
) -> dict:
    """
    Evaluate citation correctness using deterministic checks.

    Citation IDs are extracted from [SOURCE: chunk_id] references.

    Duplicate valid citations are counted only once in metric calculations.

    Citation validity:
        Retrieved citations / All unique valid cited IDs

    Citation precision:
        Valid expected citations / All unique valid cited IDs

    Citation recall:
        Valid expected citations / All expected supporting IDs

    Citation coverage:
        1 if at least one valid retrieved citation exists, otherwise 0.

    Malformed citation markers are reported separately and excluded
    from citation metric denominators.

    These metrics measure citation-reference correctness, not
    semantic support between a citation and an individual claim.
    """

    if not isinstance(answer, str):
        raise TypeError("answer must be a string")

    _validate_chunk_ids(
        retrieved_chunk_ids,
        "retrieved_chunk_ids",
    )

    _validate_chunk_ids(
        expected_supporting_chunk_ids,
        "expected_supporting_chunk_ids",
    )

    if not expected_supporting_chunk_ids:
        raise ValueError(
            "expected_supporting_chunk_ids must not be empty"
        )

    cited_ids, malformed_citations, valid_occurrence_count = (
    _extract_citations(answer)
)

    retrieved_ids = set(retrieved_chunk_ids)
    expected_ids = set(expected_supporting_chunk_ids)
    cited_id_set = set(cited_ids)

    valid_cited_ids = cited_id_set & retrieved_ids

    expected_cited_ids = (
        cited_id_set & expected_ids & retrieved_ids
    )

    invalid_citation_ids = sorted(
        cited_id_set - retrieved_ids
    )

    missing_expected_ids = sorted(
        expected_ids - cited_id_set
    )

    expected_not_retrieved_ids = sorted(
        expected_ids - retrieved_ids
    )

    total_cited = len(cited_ids)
    total_expected = len(expected_ids)

    citation_validity = (
        len(valid_cited_ids) / total_cited
        if total_cited
        else 0.0
    )

    citation_precision = (
        len(expected_cited_ids) / total_cited
        if total_cited
        else 0.0
    )

    citation_recall = (
        len(expected_cited_ids) / total_expected
        if total_expected
        else 0.0
    )

    citation_coverage = float(bool(valid_cited_ids))

    return {
        "cited_chunk_ids": cited_ids,
        "valid_cited_chunk_ids": sorted(valid_cited_ids),
        "invalid_citation_ids": invalid_citation_ids,
        "missing_expected_chunk_ids": missing_expected_ids,
        "expected_not_retrieved_ids": expected_not_retrieved_ids,
        "duplicate_citation_count": (
                valid_occurrence_count - len(cited_ids)
            ),
        "malformed_citation_count": len(malformed_citations),
        "malformed_citations": malformed_citations,
        "citation_validity": citation_validity,
        "citation_precision": citation_precision,
        "citation_recall": citation_recall,
        "citation_coverage": citation_coverage,
    }
