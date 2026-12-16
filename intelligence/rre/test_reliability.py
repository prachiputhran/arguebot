
from intelligence.rre.reliability import (
    score_source_reliability,
    score_evidence_quality,
    score_logical_reliability,
    score_consistency,
    compute_reliability,
)
from intelligence.rre.schemas import ReliabilityScore


def test_no_citations():
    assert score_source_reliability([]) == 0.3


def test_source_reliability_scores():
    assert score_source_reliability(
        [{"source_type": "peer_reviewed"}]
    ) == 0.95

    assert score_source_reliability(
        [{"source_type": "government_report"}]
    ) == 0.90

    assert score_source_reliability(
        [{"source_type": "news_major"}]
    ) == 0.75

    assert score_source_reliability(
        [{"source_type": "news_other"}]
    ) == 0.60

    assert score_source_reliability(
        [{"source_type": "blog"}]
    ) == 0.45

    assert score_source_reliability(
        [{"source_type": "social_media"}]
    ) == 0.25


def test_unknown_source_type():
    assert score_source_reliability(
        [{"source_type": "unknown"}]
    ) == 0.40


def test_missing_source_type_is_treated_as_unknown():
    assert score_source_reliability(
        [{}]
    ) == 0.40


def test_evidence_quality_scores():
    assert score_evidence_quality(
        {"verdict": "VERIFIED"}
    ) == 0.95

    assert score_evidence_quality(
        {"verdict": "PARTIALLY_SUPPORTED"}
    ) == 0.65

    assert score_evidence_quality(
        {"verdict": "UNSUPPORTED"}
    ) == 0.35

    assert score_evidence_quality(
        {"verdict": "CONTRADICTED"}
    ) == 0.15


def test_unknown_evidence_verdict():
    assert score_evidence_quality(
        {"verdict": "UNKNOWN"}
    ) == 0.5


def test_logical_reliability():
    assert score_logical_reliability(
        {"findings": []}
    ) == 1.0

    assert score_logical_reliability(
        {"findings": ["fallacy"]}
    ) == 0.85

    assert score_logical_reliability(
        {"findings": ["a", "b"]}
    ) == 0.7


def test_logical_reliability_low_limit():
    findings = ["a", "b", "c", "d", "e", "f", "g"]

    assert score_logical_reliability(
        {"findings": findings}
    ) == 0.1


def test_consistency_with_few_agents():
    assert score_consistency({}) == 0.7

    assert score_consistency(
        {"fact_checker": {"confidence": 0.9}}
    ) == 0.7


def test_consistency_high_confidence_agreement():
    result = score_consistency(
        {
            "fact_checker": {"confidence": 0.9},
            "logical_analysis": {"confidence": 0.9},
        }
    )

    assert result == 1.0


def test_consistency_confidence_variance():
    result = score_consistency(
        {
            "fact_checker": {"confidence": 0.9},
            "logical_analysis": {"confidence": 0.5},
        }
    )

    assert result == 0.92


def test_compute_reliability():
    result = compute_reliability(
        claim_id="claim_1",
        citations=[
            {"source_type": "peer_reviewed"}
        ],
        fact_check_result={
            "verdict": "VERIFIED"
        },
        logic_output={
            "findings": []
        },
        agent_outputs={
            "fact_checker": {"confidence": 0.9},
            "logical_analysis": {"confidence": 0.9},
        },
    )

    assert isinstance(result, ReliabilityScore)
    assert result.claim_id == "claim_1"
    assert result.source_reliability == 0.95
    assert result.evidence_quality == 0.95
    assert result.logical_reliability == 1.0
    assert result.consistency_score == 1.0
    assert result.overall_reliability == 0.97


def test_compute_reliability_with_missing_optional_data():
    result = compute_reliability(
        claim_id="claim_2",
        citations=[],
        fact_check_result={},
        logic_output={},
        agent_outputs={},
    )

    assert isinstance(result, ReliabilityScore)
    assert result.claim_id == "claim_2"
    assert result.source_reliability == 0.3
    assert result.evidence_quality == 0.5
    assert result.logical_reliability == 1.0
    assert result.consistency_score == 0.7
    assert result.overall_reliability == 0.59
