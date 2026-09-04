from intelligence.rre.schemas import ReliabilityScore


SOURCE_TYPE_SCORES = {
    "peer_reviewed": 0.95,
    "government_report": 0.9,
    "news_major": 0.75,
    "news_other": 0.6,
    "blog": 0.45,
    "social_media": 0.25,
}


def score_source_reliability(citations):
    if not citations:
        return 0.3

    scores = []

    for citation in citations:
        source_type = citation.get("source_type", "blog")
        score = SOURCE_TYPE_SCORES.get(source_type, 0.4)
        scores.append(score)

    return round(sum(scores) / len(scores), 2)


def score_evidence_quality(fact_check_result):
    verdict_scores = {
        "VERIFIED": 0.95,
        "PARTIALLY_SUPPORTED": 0.65,
        "UNSUPPORTED": 0.35,
        "CONTRADICTED": 0.15,
    }

    return verdict_scores.get(
        fact_check_result.get("verdict"),
        0.5,
    )


def score_logical_reliability(logic_output):
    n_fallacies = len(logic_output.get("findings", []))

    return max(
        0.1,
        1.0 - (n_fallacies * 0.15),
    )


def score_consistency(agent_outputs):
    confidences = [
        output.get("confidence", 0.5)
        for output in agent_outputs.values()
        if "confidence" in output
    ]

    if len(confidences) < 2:
        return 0.7

    mean = sum(confidences) / len(confidences)

    variance = sum(
        (confidence - mean) ** 2
        for confidence in confidences
    ) / len(confidences)

    return round(
        max(0.1, 1.0 - variance * 2),
        2,
    )


def compute_reliability(
    claim_id,
    citations,
    fact_check_result,
    logic_output,
    agent_outputs,
):
    source = score_source_reliability(citations)
    evidence = score_evidence_quality(fact_check_result)
    logic = score_logical_reliability(logic_output)
    consistency = score_consistency(agent_outputs)

    overall = round(
        0.3 * source
        + 0.3 * evidence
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