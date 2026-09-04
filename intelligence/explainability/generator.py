from intelligence.ace.schemas import ConsensusResult
from intelligence.rre.schemas import ReliabilityScore
from intelligence.explainability.schemas import FinalOutput


def generate_final_output(
    claim_id: str,
    consensus: ConsensusResult,
    reliability: ReliabilityScore,
    agent_outputs: dict,
):
    strengths = []
    weaknesses = []
    fallacies = []

    logical_output = agent_outputs.get("logical_analysis", {})
    devil_output = agent_outputs.get("devil_advocate", {})
    evidence_output = agent_outputs.get("evidence_retrieval", {})

    for finding in logical_output.get("findings", []):
        fallacies.append(finding)

    for issue in logical_output.get("issues", []):
        weaknesses.append(issue)

    for finding in devil_output.get("findings", []):
        weaknesses.append(finding)

    if evidence_output:
        strengths.append("Relevant supporting sources found")

    argument_score = round(
        (
            consensus.consensus_confidence * 0.5
            + reliability.overall_reliability * 0.5
        )
        * 100
    )

    return FinalOutput(
        argument_score=argument_score,
        evidence_quality=round(
            reliability.evidence_quality * 100
        ),
        logical_consistency=round(
            reliability.logical_reliability * 100
        ),
        reliability=round(
            reliability.overall_reliability * 100
        ),
        verdict=consensus.overall_verdict,
        strengths=strengths,
        weaknesses=weaknesses,
        detected_fallacies=fallacies,
        conflicts_resolved=consensus.conflicts,
        citations=[],
    )