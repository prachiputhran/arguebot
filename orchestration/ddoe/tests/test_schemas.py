from pydantic import ValidationError
import pytest

from orchestration.ddoe.schemas import AgentOutput


def test_agent_output_accepts_valid_result():
    output = AgentOutput(
        agent="fact_checker",
        findings=["Claim is supported by the provided evidence."],
        confidence=0.9,
        evidence=["Source A"],
        issues=[],
    )

    assert output.agent == "fact_checker"
    assert output.findings == ["Claim is supported by the provided evidence."]
    assert output.confidence == 0.9
    assert output.evidence == ["Source A"]
    assert output.issues == []


def test_agent_output_defaults_empty_lists():
    output = AgentOutput(
        agent="logical_analysis",
        confidence=0.8,
    )

    assert output.findings == []
    assert output.evidence == []
    assert output.issues == []


def test_agent_output_rejects_confidence_above_one():
    with pytest.raises(ValidationError):
        AgentOutput(
            agent="fact_checker",
            confidence=1.1,
        )


def test_agent_output_rejects_confidence_below_zero():
    with pytest.raises(ValidationError):
        AgentOutput(
            agent="fact_checker",
            confidence=-0.1,
        )