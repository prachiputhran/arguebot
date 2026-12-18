
from urllib.parse import urlparse

from intelligence.rre.schemas import ReliabilityScore


SOURCE_TYPE_SCORES = {
    "peer_reviewed": 0.95,
    "government_report": 0.90,
    "news_major": 0.75,
    "news_other": 0.60,
    "blog": 0.45,
    "social_media": 0.25,
}

UNKNOWN_SOURCE_SCORE = 0.40

VERDICT_SCORES = {
    "VERIFIED": 0.95,
    "PARTIALLY_SUPPORTED": 0.65,
    "UNSUPPORTED": 0.35,
    "CONTRADICTED": 0.15,
}

VALID_STATUSES = {"completed"}


def _get_value(item, field, default=None):
    """Read a field from either a dictionary or a Pydantic model."""
    if isinstance(item, dict):
        return item.get(field, default)

    return getattr(item, field, default)


def _as_list(items):
    """Convert optional input into a list."""
    if items is None:
        return []

    if isinstance(items, list):
        return items

    if isinstance(items, tuple):
        return list(items)

    return [items]


def score_source_reliability(citations):
    """Calculate average reliability using known source classifications."""
    citations = _as_list(citations)

    if not citations:
        return 0.30

    scores = []
    seen_sources = set()

    for citation in citations:
        url = _get_value(citation, "url")
        source_name = _get_value(citation, "source_name")
        domain = urlparse(url).netloc.lower().removeprefix("www.") if url else ""
        source_key = domain or str(source_name or "").strip().lower()

        # Multiple pages from one publisher are not independent sources.
        if source_key and source_key in seen_sources:
            continue
        if source_key:
            seen_sources.add(source_key)

        source_type = _get_value(citation, "source_type")

        # Unknown or missing source types are not assumed to be blogs.
        score = SOURCE_TYPE_SCORES.get(
            source_type,
            UNKNOWN_SOURCE_SCORE,
        )
        scores.append(score)

    return round(sum(scores) / len(scores), 2) if scores else UNKNOWN_SOURCE_SCORE


def score_evidence_quality(fact_check_result):
    """Score evidence quality using the available fact-check verdict."""
    if fact_check_result is None:
        return 0.50

    verdict = _get_value(fact_check_result, "verdict")

    return VERDICT_SCORES.get(verdict, 0.50)


def score_logical_reliability(logic_output):
    """Reduce logical reliability when logical issues or fallacies are found."""
    if logic_output is None:
        return 1.0

    findings = _as_list(
        _get_value(logic_output, "findings", [])
    )

    return round(
        max(0.10, 1.0 - (len(findings) * 0.15)),
        2,
    )


def _collect_completed_outputs(agent_outputs, claim_id=None):
    """Collect valid confidence scores from completed agent outputs."""
    confidences = []

    for agent_name, outputs in (agent_outputs or {}).items():
        for output in _as_list(outputs):
            status = _get_value(output, "status", "completed")

            if status not in VALID_STATUSES:
                continue

            output_claim_id = _get_value(output, "claim_id")
            output_claim_ids = _get_value(output, "claim_ids", []) or []

            if claim_id and output_claim_id and output_claim_id != claim_id:
                continue

            if claim_id and output_claim_ids and claim_id not in output_claim_ids:
                continue

            confidence = _get_value(output, "confidence")

            try:
                confidence = float(confidence)
            except (TypeError, ValueError):
                continue

            if not 0.0 <= confidence <= 1.0:
                continue

            confidences.append(confidence)

    return confidences


def score_consistency(agent_outputs, claim_id=None):
    """Measure agreement between completed agents' confidence scores."""
    confidences = _collect_completed_outputs(
        agent_outputs,
        claim_id,
    )

    if len(confidences) < 2:
        return 0.70

    mean = sum(confidences) / len(confidences)

    variance = sum(
        (confidence - mean) ** 2
        for confidence in confidences
    ) / len(confidences)

    return round(
        max(0.10, 1.0 - variance * 2),
        2,
    )


def compute_reliability(
    claim_id,
    citations=None,
    fact_check_result=None,
    logic_output=None,
    agent_outputs=None,
):
    """Calculate the overall reliability score for one claim."""

    source = score_source_reliability(citations)

    evidence = score_evidence_quality(
        fact_check_result
    )

    logic = score_logical_reliability(
        logic_output
    )

    consistency = score_consistency(
        agent_outputs,
        claim_id=claim_id,
    )

    overall = round(
        0.30 * source
        + 0.30 * evidence
        + 0.25 * logic
        + 0.15 * consistency,
        2,
    )

    return ReliabilityScore(
        claim_id=claim_id,
        source_reliability=source,
        evidence_quality=evidence,
        logical_reliability=logic,
        consistency_score=consistency,
        overall_reliability=overall,
    )
