from agents.fact_checker.fact_checker import to_agent_output
from agents.fact_checker.schemas import Evidence, FactCheckResult
from orchestration.ddoe.handlers import build_default_agent_registry, _debate_judge_handler


def test_default_registry_contains_all_ddoe_specialists():
    registry = build_default_agent_registry()
    assert set(registry) == {
        "evidence_retrieval",
        "fact_checker",
        "logical_analysis",
        "bias_detection",
        "devil_advocate",
        "debate_judge",
    }


def test_fact_checker_maps_to_shared_agent_output_contract():
    evidence = Evidence(
        evidence_id="ev-1",
        claim_id="claim-1",
        evidence_text="The study supports the claim.",
        source_type="peer_reviewed",
        source_name="Example Journal",
        url="https://example.org/study",
        title="Example study",
        publication_year=2024,
        retrieval_distance=0.12,
        relevance_score=0.89,
    )
    result = FactCheckResult(
        claim_id="claim-1",
        verdict="Supported",
        confidence_score=0.9,
        supporting_evidence=["ev-1"],
        contradicting_evidence=[],
        explanation="The supplied source supports the claim.",
    )

    output = to_agent_output(result, [evidence])

    assert output.agent == "fact_checker"
    assert output.verdict == "VERIFIED"
    assert output.claim_id == "claim-1"
    assert output.evidence[0].evidence_id == "ev-1"
    assert output.evidence[0].relevance_score == 0.89
    assert output.metadata["supporting_evidence"] == ["ev-1"]


def test_debate_judge_produces_per_claim_explainability_payload():
    state = {
        "argument_graph": {
            "claims": [{"id": "claim-1", "text": "A factual claim", "claim_type": "factual"}]
        },
        "agent_results": {
            "fact_checker": [{
                "agent": "fact_checker",
                "status": "completed",
                "claim_id": "claim-1",
                "claim_ids": ["claim-1"],
                "findings": ["Evidence supports the claim."],
                "confidence": 0.9,
                "verdict": "VERIFIED",
                "evidence": [{
                    "evidence_id": "ev-1",
                    "claim_id": "claim-1",
                    "evidence_text": "Supporting source text",
                    "source_type": "peer_reviewed",
                    "source_name": "Example Journal",
                    "url": "https://example.org/study",
                    "title": "Example study",
                    "publication_year": 2024,
                    "retrieval_distance": 0.12,
                    "relevance_score": 0.89,
                }],
                "metadata": {
                    "supporting_evidence": ["ev-1"],
                    "contradicting_evidence": [],
                },
            }],
            "logical_analysis": [{
                "agent": "logical_analysis",
                "status": "completed",
                "claim_id": "claim-1",
                "claim_ids": ["claim-1"],
                "findings": [],
                "confidence": 0.8,
                "evidence": [],
            }],
        },
    }

    outputs = _debate_judge_handler(state)

    assert len(outputs) == 1
    assert outputs[0].claim_id == "claim-1"
    assert outputs[0].verdict == "VERIFIED"
    assert outputs[0].metadata["final_output"]["verdict"] == "VERIFIED"
    assert outputs[0].metadata["final_output"]["citations"]
