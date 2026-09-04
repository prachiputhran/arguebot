from intelligence.ace.consensus import build_consensus
from intelligence.ace.schemas import ConsensusResult


def test_all_agents_agree():
    agent_outputs = {
        "fact_checker": {"confidence": 0.9, "verdict": "VERIFIED"},
        "evidence_retrieval": {"confidence": 0.8, "verdict": "VERIFIED"},
        "logical_analysis": {"confidence": 0.9, "verdict": "VERIFIED"},
    }

    result = build_consensus("claim_1", agent_outputs)

    assert isinstance(result, ConsensusResult)
    assert result.overall_verdict == "VERIFIED"
    assert result.consensus_confidence > 0
    assert len(result.agreements) > 0
    assert len(result.conflicts) == 0


def test_strong_disagreement():
    agent_outputs = {
        "fact_checker": {"confidence": 0.9, "verdict": "VERIFIED"},
        "evidence_retrieval": {"confidence": 0.8, "verdict": "CONTRADICTED"},
    }

    result = build_consensus("claim_2", agent_outputs)

    assert result.overall_verdict == "CONTRADICTED"
    assert len(result.conflicts) > 0


def test_missing_confidence_defaults_to_half():
    agent_outputs = {
        "fact_checker": {"verdict": "VERIFIED"},
    }

    result = build_consensus("claim_3", agent_outputs)

    assert result.consensus_confidence == 0.5
    assert result.overall_verdict == "VERIFIED"


def test_missing_verdict_does_not_crash():
    agent_outputs = {
        "fact_checker": {"confidence": 0.9},
        "logical_analysis": {"confidence": 0.8},
    }

    result = build_consensus("claim_4", agent_outputs)

    assert result.overall_verdict == "UNSUPPORTED"
    assert result.consensus_confidence > 0


def test_empty_input():
    result = build_consensus("claim_5", {})

    assert result.overall_verdict == "UNSUPPORTED"
    assert result.consensus_confidence == 0.5
    assert result.contributing_agents == []


def test_all_contributing_agents_recorded():
    agent_outputs = {
        "fact_checker": {"confidence": 0.9, "verdict": "VERIFIED"},
        "devil_advocate": {"confidence": 0.7, "verdict": "PARTIALLY_SUPPORTED"},
        "bias_detection": {"confidence": 0.8, "verdict": "VERIFIED"},
    }

    result = build_consensus("claim_6", agent_outputs)

    assert result.contributing_agents == [
        "fact_checker",
        "devil_advocate",
        "bias_detection",
    ]


def test_unknown_agent_gets_default_weight():
    agent_outputs = {
        "unknown_agent": {"confidence": 0.8, "verdict": "VERIFIED"},
    }

    result = build_consensus("claim_7", agent_outputs)

    assert result.overall_verdict == "VERIFIED"
    assert result.consensus_confidence == 0.8


def test_pydantic_validation():
    result = build_consensus(
        "claim_8",
        {
            "fact_checker": {
                "confidence": 0.9,
                "verdict": "VERIFIED",
            }
        },
    )

    assert result.claim_id == "claim_8"
    assert isinstance(result.consensus_confidence, float)
    assert isinstance(result.agreements, list)
    assert isinstance(result.conflicts, list)
    assert isinstance(result.contributing_agents, list)