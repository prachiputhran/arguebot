from pydantic import ValidationError
import pytest

from orchestration.ddoe.schemas import AgentOutput, EvidenceItem


def test_agent_output_accepts_valid_result():
    evidence = {
        "evidence_id": "ev-001",
        "claim_id": "claim-001",
        "evidence_text": "The source supports the claim.",
        "source_type": "peer_reviewed",
        "source_name": "Example Journal",
        "url": "https://example.org/article",
        "title": "Example study",
        "publication_year": 2024,
        "retrieval_distance": 0.12,
        "relevance_score": 0.91,
    }
    output = AgentOutput(
        agent="fact_checker",
        findings=["Claim is supported by the provided evidence."],
        confidence=0.9,
        verdict="VERIFIED",
        evidence=[evidence],
        issues=[],
    )

    assert output.agent == "fact_checker"
    assert output.findings == ["Claim is supported by the provided evidence."]
    assert output.confidence == 0.9
    assert output.verdict == "VERIFIED"
    assert output.evidence[0].evidence_id == "ev-001"
    assert output.evidence[0].publication_year == 2024
    assert output.evidence[0].relevance_score == 0.91
    assert output.issues == []


def test_evidence_item_allows_optional_fields_to_be_omitted():
    evidence = EvidenceItem(evidence_text="Supporting text")

    assert evidence.evidence_text == "Supporting text"
    assert evidence.evidence_id is None
    assert evidence.claim_id is None
    assert evidence.source_type is None
    assert evidence.source_name is None
    assert evidence.url is None
    assert evidence.title is None
    assert evidence.publication_year is None
    assert evidence.retrieval_distance is None
    assert evidence.relevance_score is None


def test_evidence_item_rejects_rre_owned_reliability_score():
    with pytest.raises(ValidationError):
        EvidenceItem(evidence_text="Supporting text", reliability_score=0.8)


def test_agent_output_defaults_empty_lists_and_optional_verdict():
    output = AgentOutput(
        agent="logical_analysis",
        confidence=0.8,
    )

    assert output.findings == []
    assert output.evidence == []
    assert output.issues == []
    assert output.verdict is None


@pytest.mark.parametrize(
    "confidence",
    [1.1, -0.1],
)
def test_agent_output_rejects_confidence_outside_zero_to_one(confidence):
    with pytest.raises(ValidationError):
        AgentOutput(
            agent="fact_checker",
            confidence=confidence,
        )


def test_agent_output_rejects_unknown_verdict():
    with pytest.raises(ValidationError):
        AgentOutput(agent="fact_checker", verdict="MAYBE")
