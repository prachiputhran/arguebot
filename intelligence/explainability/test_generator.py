
from intelligence.explainability.generator import generate_final_output
from intelligence.ace.schemas import ConsensusResult
from intelligence.rre.schemas import ReliabilityScore


def create_consensus(
    claim_id="claim_1",
    verdict="PARTIALLY_SUPPORTED",
    confidence=0.8,
    conflicts=None,
):
    return ConsensusResult(
        claim_id=claim_id,
        overall_verdict=verdict,
        consensus_confidence=confidence,
        agreements=[],
        conflicts=conflicts or [],
        contributing_agents=[],
    )


def create_reliability(claim_id="claim_1"):
    return ReliabilityScore(
        claim_id=claim_id,
        source_reliability=0.9,
        evidence_quality=0.65,
        logical_reliability=0.85,
        consistency_score=0.8,
        overall_reliability=0.8,
    )


def test_generate_final_output():
    agent_outputs = {
        "evidence_retrieval": [{
            "agent": "evidence_retrieval",
            "status": "completed",
            "claim_id": "claim_1",
            "evidence": [{
                "evidence_id": "E1",
                "claim_id": "claim_1",
                "source_type": "peer_reviewed",
                "source_name": "Research Journal",
                "title": "Research Study",
                "url": "https://example.com/research",
            }],
        }],
        "logical_analysis": [{
            "agent": "logical_analysis",
            "status": "completed",
            "claim_id": "claim_1",
            "findings": ["False cause"],
            "issues": ["Weak reasoning"],
        }],
        "devil_advocate": [{
            "agent": "devil_advocate",
            "status": "completed",
            "claim_id": "claim_1",
            "findings": ["Alternative explanation"],
        }],
        "fact_checker": [{
            "agent": "fact_checker",
            "status": "completed",
            "claim_id": "claim_1",
            "findings": ["Evidence supports the claim."],
            "verdict": "VERIFIED",
            "metadata": {
                "supporting_evidence": ["E1"],
                "contradicting_evidence": [],
            },
        }],
    }

    result = generate_final_output(
        "claim_1",
        create_consensus(),
        create_reliability(),
        agent_outputs,
    )

    assert result.argument_score == 80
    assert result.evidence_quality == 65
    assert result.logical_consistency == 85
    assert result.reliability == 80
    assert result.verdict == "PARTIALLY_SUPPORTED"
    assert result.strengths
    assert "Weak reasoning" in result.weaknesses
    assert "Alternative explanation" in result.weaknesses
    assert "False cause" in result.detected_fallacies
    assert result.fact_check_explanations == [
        "Evidence supports the claim."
    ]
    assert result.supporting_evidence_ids == ["E1"]
    assert result.contradicting_evidence_ids == []
    assert result.citations == [
        "Research Study - https://example.com/research"
    ]
    assert result.conflicts_resolved == []
    assert result.improvement_suggestions
    assert result.score_explanation


def test_empty_agent_outputs():
    result = generate_final_output(
        "claim_2",
        create_consensus("claim_2", "UNSUPPORTED", 0.5),
        create_reliability("claim_2"),
        {},
    )

    assert result.argument_score == 65
    assert result.verdict == "UNSUPPORTED"
    assert result.strengths == []
    assert result.weaknesses == []
    assert result.detected_fallacies == []
    assert result.fact_check_explanations == []
    assert result.supporting_evidence_ids == []
    assert result.contradicting_evidence_ids == []
    assert result.conflicts_resolved == []
    assert result.citations == []
    assert result.improvement_suggestions


def test_conflicts_are_included():
    conflicts = ["Agents have strongly conflicting verdicts."]

    result = generate_final_output(
        "claim_3",
        create_consensus(
            "claim_3",
            "CONTRADICTED",
            0.7,
            conflicts,
        ),
        create_reliability("claim_3"),
        {},
    )

    assert result.verdict == "CONTRADICTED"
    assert result.conflicts_resolved == conflicts


def test_logical_findings_and_issues():
    agent_outputs = {
        "logical_analysis": {
            "findings": ["Ad hominem", "False dilemma"],
            "issues": ["Missing evidence", "Weak assumption"],
        }
    }

    result = generate_final_output(
        "claim_4",
        create_consensus("claim_4", "VERIFIED", 0.9),
        create_reliability("claim_4"),
        agent_outputs,
    )

    assert result.detected_fallacies == [
        "Ad hominem",
        "False dilemma",
    ]
    assert result.weaknesses == [
        "Missing evidence",
        "Weak assumption",
    ]


def test_devils_advocate_findings_become_weaknesses():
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
        create_consensus("claim_5"),
        create_reliability("claim_5"),
        agent_outputs,
    )

    assert result.weaknesses == [
        "Alternative explanation",
        "Counterargument identified",
    ]


def test_multiple_evidence_records_generate_citations():
    agent_outputs = {
        "evidence_retrieval": [{
            "agent": "evidence_retrieval",
            "evidence": [
                {
                    "title": "Source One",
                    "url": "https://example.com/one",
                },
                {
                    "source_name": "Source Two",
                    "url": "https://example.com/two",
                },
            ],
        }]
    }

    result = generate_final_output(
        "claim_6",
        create_consensus("claim_6"),
        create_reliability("claim_6"),
        agent_outputs,
    )

    assert result.citations == [
        "Source One - https://example.com/one",
        "Source Two - https://example.com/two",
    ]


def test_evidence_without_identifiable_source_details():
    agent_outputs = {
        "evidence_retrieval": [{
            "agent": "evidence_retrieval",
            "evidence": [{
                "evidence_id": "E1",
                "evidence_text": "Some retrieved evidence text.",
            }],
        }]
    }

    result = generate_final_output(
        "claim_6",
        create_consensus("claim_6"),
        create_reliability("claim_6"),
        agent_outputs,
    )

    assert result.citations == []
    assert (
        "Add reliable sources with identifiable titles or URLs."
        in result.improvement_suggestions
    )
    assert "Relevant supporting sources found" not in result.strengths


def test_evidence_text_is_not_used_as_a_citation():
    agent_outputs = {
        "evidence_retrieval": [{
            "agent": "evidence_retrieval",
            "evidence": [{
                "evidence_text": "This is evidence text without source details.",
            }],
        }]
    }

    result = generate_final_output(
        "claim_6",
        create_consensus("claim_6"),
        create_reliability("claim_6"),
        agent_outputs,
    )

    assert result.citations == []
    assert (
        "Add reliable sources with identifiable titles or URLs."
        in result.improvement_suggestions
    )


def test_outputs_for_other_claim_are_ignored():
    agent_outputs = {
        "logical_analysis": [
            {
                "agent": "logical_analysis",
                "claim_id": "claim_7",
                "findings": ["Relevant fallacy"],
            },
            {
                "agent": "logical_analysis",
                "claim_id": "claim_8",
                "findings": ["Unrelated fallacy"],
            },
        ],
        "fact_checker": [
            {
                "agent": "fact_checker",
                "claim_id": "claim_7",
                "findings": ["Relevant explanation"],
            },
            {
                "agent": "fact_checker",
                "claim_id": "claim_8",
                "findings": ["Unrelated explanation"],
            },
        ],
    }

    result = generate_final_output(
        "claim_7",
        create_consensus("claim_7"),
        create_reliability("claim_7"),
        agent_outputs,
    )

    assert result.detected_fallacies == ["Relevant fallacy"]
    assert result.fact_check_explanations == [
        "Relevant explanation"
    ]


def test_failed_agent_outputs_are_ignored():
    agent_outputs = {
        "logical_analysis": [{
            "agent": "logical_analysis",
            "status": "failed",
            "findings": ["Should be ignored"],
        }],
        "fact_checker": [{
            "agent": "fact_checker",
            "status": "failed",
            "findings": ["Should also be ignored"],
        }],
    }

    result = generate_final_output(
        "claim_9",
        create_consensus("claim_9"),
        create_reliability("claim_9"),
        agent_outputs,
    )

    assert result.detected_fallacies == []
    assert result.fact_check_explanations == []
    assert result.supporting_evidence_ids == []
    assert result.contradicting_evidence_ids == []


def test_expected_output_fields():
    result = generate_final_output(
        "claim_10",
        create_consensus("claim_10", "VERIFIED", 0.9),
        create_reliability("claim_10"),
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
        "fact_check_explanations",
        "supporting_evidence_ids",
        "contradicting_evidence_ids",
        "conflicts_resolved",
        "citations",
        "improvement_suggestions",
        "score_explanation",
    }

    assert set(result.model_dump().keys()) == expected_fields


def test_scores_stay_within_valid_range():
    result = generate_final_output(
        "claim_11",
        create_consensus("claim_11", "VERIFIED", 1.0),
        create_reliability("claim_11"),
        {},
    )

    assert 0 <= result.argument_score <= 100
    assert 0 <= result.evidence_quality <= 100
    assert 0 <= result.logical_consistency <= 100
    assert 0 <= result.reliability <= 100


def test_fact_checker_explanation_is_preserved():
    agent_outputs = {
        "fact_checker": {
            "agent": "fact_checker",
            "status": "completed",
            "claim_id": "claim_12",
            "verdict": "VERIFIED",
            "findings": [
                "The retrieved evidence supports the claim.",
                "Five supporting evidence records were identified.",
            ],
            "metadata": {
                "supporting_evidence": ["E1", "E2", "E3", "E4", "E5"],
                "contradicting_evidence": [],
            },
        }
    }

    result = generate_final_output(
        "claim_12",
        create_consensus("claim_12", "VERIFIED", 0.98),
        create_reliability("claim_12"),
        agent_outputs,
    )

    assert result.fact_check_explanations == [
        "The retrieved evidence supports the claim.",
        "Five supporting evidence records were identified.",
    ]

    assert result.supporting_evidence_ids == [
        "E1", "E2", "E3", "E4", "E5"
    ]

    assert result.contradicting_evidence_ids == []

    assert result.weaknesses == []
    assert result.detected_fallacies == []
    assert (
        "Fact Checker: The retrieved evidence supports the claim."
        in result.strengths
    )
