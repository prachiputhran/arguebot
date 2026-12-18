from agents.fact_checker.fact_checker import to_agent_output
from agents.fact_checker.schemas import Evidence, FactCheckResult


def _result():
    return FactCheckResult(
        claim_id="claim-1",
        verdict="Supported",
        confidence_score=0.95,
        supporting_evidence=["evidence-1"],
        contradicting_evidence=[],
        explanation="The supplied passage supports the claim.",
    )


def test_low_quality_sources_reduce_confidence_and_prevent_verified_verdict():
    evidence = [
        Evidence(
            evidence_id="evidence-1",
            claim_id="claim-1",
            evidence_text="A passage relevant to the claim.",
            source_type="unclassified",
            source_name="unknown.example",
            url="https://unknown.example/article",
        )
    ]

    output = to_agent_output(_result(), evidence)

    assert output.verdict == "PARTIALLY_SUPPORTED"
    assert output.confidence == 0.38


def test_peer_reviewed_sources_preserve_supported_verdict_with_calibrated_confidence():
    evidence = [
        Evidence(
            evidence_id="evidence-1",
            claim_id="claim-1",
            evidence_text="A passage relevant to the claim.",
            source_type="peer_reviewed",
            source_name="journal.example",
            url="https://journal.example/article",
        )
    ]

    output = to_agent_output(_result(), evidence)

    assert output.verdict == "VERIFIED"
    assert output.confidence == 0.9


def test_duplicate_pages_from_same_publisher_do_not_inflate_confidence():
    evidence = [
        Evidence(
            evidence_id="evidence-1",
            claim_id="claim-1",
            evidence_text="First relevant passage.",
            source_type="peer_reviewed",
            source_name="journal.example",
            url="https://journal.example/article-one",
        ),
        Evidence(
            evidence_id="evidence-2",
            claim_id="claim-1",
            evidence_text="Second relevant passage.",
            source_type="peer_reviewed",
            source_name="journal.example",
            url="https://www.journal.example/article-two",
        ),
    ]

    output = to_agent_output(_result(), evidence)

    assert output.verdict == "VERIFIED"
    assert output.confidence == 0.9



def test_low_quality_downgrade_is_explained_in_findings():
    evidence = [
        Evidence(
            evidence_id="evidence-1",
            claim_id="claim-1",
            evidence_text="A passage relevant to the claim.",
            source_type="unclassified",
            source_name="unknown.example",
            url="https://unknown.example/article",
        )
    ]

    output = to_agent_output(_result(), evidence)

    assert output.verdict == "PARTIALLY_SUPPORTED"
    assert "source-quality calibration" in output.findings[0].lower()
    assert "not evidence that the claim is false" in output.findings[0].lower()
    assert output.metadata["source_quality_downgrade"] is True
