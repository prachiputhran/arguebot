from .schemas import ConsensusResult


AGENT_RELEVANCE = {
    "fact_checker": 0.3,
    "evidence_retrieval": 0.25,
    "logical_analysis": 0.2,
    "devil_advocate": 0.15,
    "bias_detection": 0.1,
}


VERDICT_RANK = {
    "CONTRADICTED": 0,
    "UNSUPPORTED": 1,
    "PARTIALLY_SUPPORTED": 2,
    "VERIFIED": 3,
}


def build_consensus(claim_id: str, agent_outputs: dict) -> ConsensusResult:
    weighted_score = 0.0
    total_weight = 0.0

    agreements = []
    conflicts = []
    verdicts_seen = []

    for agent_name, output in agent_outputs.items():
        weight = AGENT_RELEVANCE.get(agent_name, 0.05)
        conf = output.get("confidence", 0.5)

        weighted_score += conf * weight
        total_weight += weight

        if "verdict" in output:
            verdicts_seen.append(
                (agent_name, output["verdict"])
            )

    ranks = [
        VERDICT_RANK.get(verdict, 2)
        for _, verdict in verdicts_seen
    ]

    if ranks:
        if max(ranks) - min(ranks) >= 2:
            conflicts.append(
                "Agents have strongly conflicting verdicts."
            )
        else:
            agreements.append(
                "Agents generally agree on the argument assessment."
            )

    confidence = (
        weighted_score / total_weight
        if total_weight
        else 0.5
    )

    confidence = round(confidence, 2)

    if ranks:
        conservative_rank = min(ranks)

        overall_verdict = next(
            verdict
            for verdict, rank in VERDICT_RANK.items()
            if rank == conservative_rank
        )
    else:
        overall_verdict = "UNSUPPORTED"

    return ConsensusResult(
        claim_id=claim_id,
        overall_verdict=overall_verdict,
        consensus_confidence=confidence,
        agreements=agreements,
        conflicts=conflicts,
        contributing_agents=list(agent_outputs.keys()),
    )