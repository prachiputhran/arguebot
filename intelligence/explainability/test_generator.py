from intelligence.explainability.generator import generate_final_output
from intelligence.ace.schemas import ConsensusResult
from intelligence.rre.schemas import ReliabilityScore


def test_generate_final_output():
    consensus = ConsensusResult(
        claim_id="claim_1",
        overall_verdict="PARTIALLY_SUPPORTED",
        consensus_confidence=0.8,
        agreements=["Agents generally agree"],
        conflicts=[],
        contributing_agents=["fact_checker"],
    )

    reliability = ReliabilityScore(
        claim_id="claim_1",
        source_reliability=0.9,
        evidence_quality=0.65,
        logical_reliability=0.85,
        consistency_score=0.8,
        overall_reliability=0.8,
    )

    agent_outputs = {
        "evidence_retrieval": {
            "sources": ["source 1"]
        },
        "logical_analysis": {
            "findings": ["False cause"],
            "issues": ["Weak reasoning"],
        },
        "devil_advocate": {
            "findings": ["Alternative explanation"]
        },
    }

    result = generate_final_output(
        "claim_1",
        consensus,
        reliability,
        agent_outputs,
    )

    assert result["argument_score"] == 80
    assert result["evidence_quality"] == 65
    assert result["logical_consistency"] == 85
    assert result["reliability"] == 80
    assert result["verdict"] == "PARTIALLY_SUPPORTED"

    assert "Relevant supporting sources found" in result["strengths"]
    assert "Weak reasoning" in result["weaknesses"]
    assert "Alternative explanation" in result["weaknesses"]
    assert "False cause" in result["detected_fallacies"]

    assert result["conflicts_resolved"] == []
    assert result["citations"] == []


def test_empty_agent_outputs():
    consensus = ConsensusResult(
        claim_id="claim_2",
        overall_verdict="UNSUPPORTED",
        consensus_confidence=0.5,
        agreements=[],
        conflicts=[],
        contributing_agents=[],
    )

    reliability = ReliabilityScore(
        claim_id="claim_2",
        source_reliability=0.3,
        evidence_quality=0.5,
        logical_reliability=1.0,
        consistency_score=0.7,
        overall_reliability=0.59,
    )

    result = generate_final_output(
        "claim_2",
        consensus,
        reliability,
        {},
    )

    assert result["argument_score"] == 54
    assert result["verdict"] == "UNSUPPORTED"
    assert result["strengths"] == []
    assert result["weaknesses"] == []
    assert result["detected_fallacies"] == []
    assert result["conflicts_resolved"] == []
    assert result["citations"] == []


def test_conflicts_are_included():
    consensus = ConsensusResult(
        claim_id="claim_3",
        overall_verdict="CONTRADICTED",
        consensus_confidence=0.7,
        agreements=[],
        conflicts=["Agents have strongly conflicting verdicts."],
        contributing_agents=["fact_checker", "devil_advocate"],
    )

    reliability = ReliabilityScore(
        claim_id="claim_3",
        source_reliability=0.7,
        evidence_quality=0.15,
        logical_reliability=0.7,
        consistency_score=0.6,
        overall_reliability=0.5,
    )

    result = generate_final_output(
        "claim_3",
        consensus,
        reliability,
        {},
    )

    assert result["verdict"] == "CONTRADICTED"
    assert result["conflicts_resolved"] == [
        "Agents have strongly conflicting verdicts."
    ]


def test_logical_findings_and_issues():
    consensus = ConsensusResult(
        claim_id="claim_4",
        overall_verdict="VERIFIED",
        consensus_confidence=0.9,
        agreements=["Agents generally agree"],
        conflicts=[],
        contributing_agents=["logical_analysis"],
    )

    reliability = ReliabilityScore(
        claim_id="claim_4",
        source_reliability=0.9,
        evidence_quality=0.95,
        logical_reliability=0.85,
        consistency_score=0.9,
        overall_reliability=0.9,
    )

    agent_outputs = {
        "logical_analysis": {
            "findings": [
                "Ad hominem",
                "False dilemma",
            ],
            "issues": [
                "Missing evidence",
                "Weak assumption",
            ],
        }
    }

    result = generate_final_output(
        "claim_4",
        consensus,
        reliability,
        agent_outputs,
    )

    assert result["detected_fallacies"] == [
        "Ad hominem",
        "False dilemma",
    ]

    assert result["weaknesses"] == [
        "Missing evidence",
        "Weak assumption",
    ]


def test_devils_advocate_findings_become_weaknesses():
    consensus = ConsensusResult(
        claim_id="claim_5",
        overall_verdict="PARTIALLY_SUPPORTED",
        consensus_confidence=0.75,
        agreements=[],
        conflicts=[],
        contributing_agents=["devil_advocate"],
    )

    reliability = ReliabilityScore(
        claim_id="claim_5",
        source_reliability=0.8,
        evidence_quality=0.65,
        logical_reliability=0.9,
        consistency_score=0.8,
        overall_reliability=0.8,
    )

    agent_outputs = {
        "devil_advocate": {
            "findings": [
                "Alternative explanation",
                "Counterargument identified",
            ]
        }
    }

    result = generate_final_output(
        "claim_5",
        consensus,
        reliability,
        agent_outputs,
    )

    assert result["weaknesses"] == [
        "Alternative explanation",
        "Counterargument identified",
    ]


def test_expected_output_fields():
    consensus = ConsensusResult(
        claim_id="claim_6",
        overall_verdict="VERIFIED",
        consensus_confidence=0.9,
        agreements=[],
        conflicts=[],
        contributing_agents=[],
    )

    reliability = ReliabilityScore(
        claim_id="claim_6",
        source_reliability=0.9,
        evidence_quality=0.95,
        logical_reliability=1.0,
        consistency_score=1.0,
        overall_reliability=0.95,
    )

    result = generate_final_output(
        "claim_6",
        consensus,
        reliability,
        {},
    )

    expected_fields = {
        "argument_score",
        "evidence_quality",
        "logical_consistency",
        "reliability",
        "verdict",
        "strengths",
        "weaknesses",
        "detected_fallacies",
        "conflicts_resolved",
        "citations",
    }

    assert set(result.keys()) == expected_fields