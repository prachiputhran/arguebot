from intelligence.ace.consensus import build_consensus
from orchestration.ddoe.devil_advocate import analyze_claim


def test_devil_advocate_flags_claim_specific_absolute_and_causal_risks():
    claim = {
        "id": "claim_1",
        "text": "AI always improves student outcomes because it adapts lessons.",
        "claim_type": "factual",
    }
    state = {
        "argument_graph": {"premises": []},
        "agent_results": {},
    }

    result = analyze_claim(claim, state)
    findings = " ".join(result.findings).lower()

    assert "always" in findings
    assert "causal" in findings
    assert "no explicit parsed premise" in findings
    assert all(not finding.startswith("What credible evidence") for finding in result.findings)


def test_devil_advocate_uses_claim_scoped_contradicting_evidence():
    claim = {"id": "claim_2", "text": "The policy reduces costs.", "claim_type": "factual"}
    state = {
        "argument_graph": {
            "premises": [{"id": "p1", "text": "A premise", "supports_claim_id": "claim_2"}]
        },
        "agent_results": {
            "evidence_retrieval": [{
                "agent": "evidence_retrieval",
                "status": "completed",
                "claim_id": "claim_2",
                "evidence": [{
                    "evidence_id": "ev-contradiction",
                    "claim_id": "claim_2",
                    "evidence_text": "The report found costs increased.",
                }],
            }],
            "fact_checker": [{
                "agent": "fact_checker",
                "status": "completed",
                "claim_id": "claim_2",
                "metadata": {
                    "supporting_evidence": [],
                    "contradicting_evidence": ["ev-contradiction"],
                },
            }],
        },
    }

    result = analyze_claim(claim, state)

    assert any("ev-contradiction" in finding for finding in result.findings)
    assert result.metadata["contradicting_evidence_ids"] == ["ev-contradiction"]


def test_devil_advocate_does_not_mix_other_claims_evidence():
    claim = {"id": "claim_1", "text": "The policy is effective.", "claim_type": "factual"}
    state = {
        "argument_graph": {"premises": []},
        "agent_results": {
            "evidence_retrieval": [{
                "agent": "evidence_retrieval",
                "status": "completed",
                "claim_id": "claim_2",
                "evidence": [{"evidence_id": "other-claim", "claim_id": "claim_2"}],
            }],
        },
    }

    result = analyze_claim(claim, state)

    assert result.metadata["retrieved_evidence_count"] == 0
    assert any("No retrieved evidence" in finding for finding in result.findings)


def test_consensus_confidence_ignores_non_verdict_agents():
    outputs = {
        "fact_checker": [{
            "agent": "fact_checker",
            "status": "completed",
            "claim_id": "claim_1",
            "confidence": 0.8,
            "verdict": "VERIFIED",
        }],
        "devil_advocate": [{
            "agent": "devil_advocate",
            "status": "completed",
            "claim_id": "claim_1",
            "confidence": 0.2,
            "verdict": None,
        }],
    }

    result = build_consensus("claim_1", outputs)

    assert result.overall_verdict == "VERIFIED"
    assert result.consensus_confidence == 0.8
    assert result.contributing_agents == ["fact_checker"]


def test_explainability_includes_bias_and_retrieval_findings_without_false_fallacies():
    from intelligence.ace.schemas import ConsensusResult
    from intelligence.explainability.generator import generate_final_output
    from intelligence.rre.schemas import ReliabilityScore

    result = generate_final_output(
        claim_id="claim_1",
        consensus=ConsensusResult(
            claim_id="claim_1",
            overall_verdict="UNSUPPORTED",
            consensus_confidence=0.0,
            contributing_agents=[],
        ),
        reliability=ReliabilityScore(
            claim_id="claim_1",
            source_reliability=0.3,
            evidence_quality=0.5,
            logical_reliability=0.85,
            consistency_score=0.7,
            overall_reliability=0.55,
        ),
        agent_outputs={
            "logical_analysis": [{
                "agent": "logical_analysis",
                "status": "completed",
                "claim_id": "claim_1",
                "findings": ["The claim uses absolute wording; check for counterexamples."],
            }],
            "bias_detection": [{
                "agent": "bias_detection",
                "status": "completed",
                "claim_id": "claim_1",
                "findings": ["Potentially loaded wording: obviously."],
            }],
            "evidence_retrieval": [{
                "agent": "evidence_retrieval",
                "status": "completed",
                "claim_id": "claim_1",
                "findings": ["No relevant evidence was retrieved for this claim."],
                "evidence": [],
            }],
            "devil_advocate": [{
                "agent": "devil_advocate",
                "status": "completed",
                "claim_id": "claim_1",
                "findings": ["No explicit premise is linked to this claim."],
            }],
        },
    )

    assert result.detected_fallacies == []
    assert any("Bias review:" in item for item in result.weaknesses)
    assert any("Evidence retrieval:" in item for item in result.weaknesses)
    assert any("No explicit premise" in item for item in result.weaknesses)
