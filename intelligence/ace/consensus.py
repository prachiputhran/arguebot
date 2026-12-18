
from collections import defaultdict

from .schemas import ConsensusResult


AGENT_RELEVANCE = {
    "fact_checker": 0.30,
    "evidence_retrieval": 0.25,
    "logical_analysis": 0.20,
    "devil_advocate": 0.15,
    "bias_detection": 0.10,
}

VERDICT_RANK = {
    "CONTRADICTED": 0,
    "UNSUPPORTED": 1,
    "PARTIALLY_SUPPORTED": 2,
    "VERIFIED": 3,
}

VALID_STATUSES = {"completed"}


def _get_value(output, field, default=None):
    """Read a field from either a dictionary or a Pydantic model."""
    if isinstance(output, dict):
        return output.get(field, default)

    return getattr(output, field, default)


def _collect_claim_outputs(claim_id, agent_results):
    """Collect completed outputs relevant to the requested claim."""
    collected = []

    for agent_name, outputs in agent_results.items():
        if not isinstance(outputs, list):
            outputs = [outputs]

        for output in outputs:
            status = _get_value(output, "status", "completed")

            if status not in VALID_STATUSES:
                continue

            output_claim_id = _get_value(output, "claim_id")
            output_claim_ids = _get_value(output, "claim_ids", []) or []

            if output_claim_id and output_claim_id != claim_id:
                continue

            if output_claim_ids and claim_id not in output_claim_ids:
                continue

            actual_agent = _get_value(output, "agent", agent_name)
            confidence = _get_value(output, "confidence", 0.0)
            verdict = _get_value(output, "verdict")

            try:
                confidence = float(confidence)
            except (TypeError, ValueError):
                continue

            if not 0.0 <= confidence <= 1.0:
                continue

            if verdict not in VERDICT_RANK:
                verdict = None

            collected.append({
                "agent": actual_agent,
                "confidence": confidence,
                "verdict": verdict,
            })

    return collected


def build_consensus(claim_id: str, agent_results: dict) -> ConsensusResult:
    """Build a weighted consensus for one claim."""

    outputs = _collect_claim_outputs(claim_id, agent_results)

    contributing_agents = list(dict.fromkeys(
        output["agent"] for output in outputs if output["verdict"] is not None
    ))

    # Only agents that actually issue a verdict should determine verdict
    # consensus confidence. Analytical agents without a verdict (for example,
    # Devil's Advocate) contribute useful challenges, not implicit votes.
    weighted_confidence = 0.0
    total_weight = 0.0
    verdict_votes = defaultdict(float)

    for output in outputs:
        verdict = output["verdict"]
        confidence = output["confidence"]

        if verdict is None:
            continue

        agent_name = output["agent"]
        weight = AGENT_RELEVANCE.get(agent_name, 0.05)
        weighted_confidence += confidence * weight
        total_weight += weight

        if confidence > 0:
            verdict_votes[verdict] += weight * confidence

    agreements = []
    conflicts = []

    if verdict_votes:
        ranked_votes = sorted(
            verdict_votes.items(),
            key=lambda item: (
                item[1],
                VERDICT_RANK[item[0]],
            ),
            reverse=True,
        )

        winning_verdict, winning_weight = ranked_votes[0]
        total_vote_weight = sum(verdict_votes.values())

        if len(ranked_votes) == 1:
            agreements.append(
                "All contributing agents with verdicts agree."
            )
        else:
            conflicts.append(
                "Agents provided different verdicts: "
                + ", ".join(verdict for verdict, _ in ranked_votes)
                + "."
            )

        agreement_ratio = winning_weight / total_vote_weight

        overall_verdict = winning_verdict
    else:
        agreement_ratio = 0.0
        overall_verdict = "UNSUPPORTED"

    average_confidence = (
        weighted_confidence / total_weight
        if total_weight > 0
        else 0.0
    )

    consensus_confidence = round(
        average_confidence * agreement_ratio,
        2,
    )

    return ConsensusResult(
        claim_id=claim_id,
        overall_verdict=overall_verdict,
        consensus_confidence=consensus_confidence,
        agreements=agreements,
        conflicts=conflicts,
        contributing_agents=contributing_agents,
    )
