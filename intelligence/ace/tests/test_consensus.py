
from intelligence.ace.consensus import build_consensus
from intelligence.ace.schemas import ConsensusResult


def test_all_agents_agree():
    agent_results = {
        "fact_checker": [
            {
                "agent": "fact_checker",
                "status": "completed",
                "confidence": 0.9,
                "verdict": "VERIFIED",
                "claim_id": "claim_1",
            }
        ],
        "evidence_retrieval": [
            {
                "agent": "evidence_retrieval",
                "status": "completed",
                "confidence": 0.8,
                "verdict": "VERIFIED",
                "claim_id": "claim_1",
            }
        ],
    }

    result = build_consensus("claim_1", agent_results)

    assert isinstance(result, ConsensusResult)
    assert result.overall_verdict == "VERIFIED"
    assert result.consensus_confidence > 0
    assert len(result.agreements) > 0
    assert len(result.conflicts) == 0


def test_strong_disagreement():
    agent_results = {
        "fact_checker": [{
            "agent": "fact_checker",
            "confidence": 0.9,
            "verdict": "VERIFIED",
        }],
        "evidence_retrieval": [{
            "agent": "evidence_retrieval",
            "confidence": 0.8,
            "verdict": "CONTRADICTED",
        }],
    }

    result = build_consensus("claim_2", agent_results)

    assert result.overall_verdict == "VERIFIED"
    assert len(result.conflicts) > 0


def test_missing_verdict():
    agent_results = {
        "fact_checker": [{
            "agent": "fact_checker",
            "confidence": 0.9,
            "verdict": None,
        }]
    }

    result = build_consensus("claim_3", agent_results)

    assert result.overall_verdict == "UNSUPPORTED"
    assert result.consensus_confidence == 0.0


def test_failed_agents_are_ignored():
    agent_results = {
        "fact_checker": [{
            "agent": "fact_checker",
            "status": "failed",
            "confidence": 1.0,
            "verdict": "VERIFIED",
        }],
        "logical_analysis": [{
            "agent": "logical_analysis",
            "status": "completed",
            "confidence": 0.8,
            "verdict": "PARTIALLY_SUPPORTED",
        }],
    }

    result = build_consensus("claim_4", agent_results)

    assert result.overall_verdict == "PARTIALLY_SUPPORTED"
    assert result.contributing_agents == ["logical_analysis"]


def test_skipped_and_not_configured_agents_are_ignored():
    agent_results = {
        "fact_checker": [{
            "agent": "fact_checker",
            "status": "skipped",
            "confidence": 1.0,
            "verdict": "VERIFIED",
        }],
        "bias_detection": [{
            "agent": "bias_detection",
            "status": "not_configured",
            "confidence": 1.0,
            "verdict": "VERIFIED",
        }],
    }

    result = build_consensus("claim_5", agent_results)

    assert result.overall_verdict == "UNSUPPORTED"
    assert result.contributing_agents == []


def test_multiple_outputs_for_same_agent():
    agent_results = {
        "fact_checker": [
            {
                "agent": "fact_checker",
                "confidence": 0.9,
                "verdict": "VERIFIED",
            },
            {
                "agent": "fact_checker",
                "confidence": 0.8,
                "verdict": "VERIFIED",
            },
        ]
    }

    result = build_consensus("claim_6", agent_results)

    assert result.overall_verdict == "VERIFIED"
    assert result.contributing_agents == ["fact_checker"]


def test_outputs_for_other_claim_are_ignored():
    agent_results = {
        "fact_checker": [
            {
                "agent": "fact_checker",
                "claim_id": "claim_7",
                "confidence": 0.9,
                "verdict": "VERIFIED",
            },
            {
                "agent": "fact_checker",
                "claim_id": "claim_8",
                "confidence": 0.8,
                "verdict": "CONTRADICTED",
            },
        ]
    }

    result = build_consensus("claim_7", agent_results)

    assert result.overall_verdict == "VERIFIED"


def test_claim_ids_list_is_supported():
    agent_results = {
        "fact_checker": [{
            "agent": "fact_checker",
            "claim_ids": ["claim_9", "claim_10"],
            "confidence": 0.9,
            "verdict": "VERIFIED",
        }]
    }

    result = build_consensus("claim_10", agent_results)

    assert result.overall_verdict == "VERIFIED"


def test_unknown_verdict_is_ignored():
    agent_results = {
        "fact_checker": [{
            "agent": "fact_checker",
            "confidence": 0.9,
            "verdict": "INVALID",
        }]
    }

    result = build_consensus("claim_11", agent_results)

    assert result.overall_verdict == "UNSUPPORTED"


def test_empty_input():
    result = build_consensus("claim_12", {})

    assert result.overall_verdict == "UNSUPPORTED"
    assert result.consensus_confidence == 0.0
    assert result.contributing_agents == []


def test_old_single_output_format():
    agent_results = {
        "fact_checker": {
            "confidence": 0.8,
            "verdict": "VERIFIED",
        }
    }

    result = build_consensus("claim_13", agent_results)

    assert result.overall_verdict == "VERIFIED"
    assert result.consensus_confidence == 0.8


def test_confidence_is_within_valid_range():
    agent_results = {
        "fact_checker": [{
            "agent": "fact_checker",
            "confidence": 0.9,
            "verdict": "VERIFIED",
        }]
    }

    result = build_consensus("claim_14", agent_results)

    assert 0.0 <= result.consensus_confidence <= 1.0
