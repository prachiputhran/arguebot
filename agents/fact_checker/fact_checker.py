import os
import json

from dotenv import load_dotenv
from google import genai

from agents.gemini_utils import generate_content_with_retry
from agents.fact_checker.schemas import (
    FactCheckInput,
    FactCheckResult
)

from orchestration.ddoe.schemas import (
    AgentOutput,
    EvidenceItem
)


def _get_client():
    """Create the Gemini client only when a fact-check request is made."""
    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise EnvironmentError("GEMINI_API_KEY is missing from the environment or .env")
    return genai.Client(api_key=api_key)


def check_claim(data: FactCheckInput) -> FactCheckResult:
    """
    Evaluate whether retrieved evidence supports or
    contradicts a given factual claim.
    """

    if not data.claim_text.strip():
        raise ValueError("Claim text cannot be empty.")

    if not data.evidence:
        return FactCheckResult(
            claim_id=data.claim_id,
            verdict="Insufficient Evidence",
            confidence_score=0.0,
            supporting_evidence=[],
            contradicting_evidence=[],
            explanation="No evidence was provided to verify this claim."
        )

    evidence_data = [
        {
            "evidence_id": item.evidence_id,
            "evidence_text": item.evidence_text,
            "source_name": item.source_name,
            "source_type": item.source_type,
            "url": item.url
        }
        for item in data.evidence
    ]

    valid_evidence_ids = {
        item.evidence_id for item in data.evidence
    }

    prompt = f"""
You are a factual claim verification system.

Evaluate the claim using ONLY the evidence provided.

CLAIM:
{data.claim_text}

EVIDENCE:
{json.dumps(evidence_data, indent=2)}

Instructions:
1. Determine whether the evidence supports or contradicts the claim.
2. Do not use outside knowledge or invent facts.
3. Use Supported when the available evidence sufficiently supports
   the claim and no material contradiction is found.
4. Use Partially Supported when the evidence establishes only
   some parts of the claim, or when material evidence is mixed.
5. Use Contradicted when the evidence clearly contradicts the claim.
6. Use Insufficient Evidence when the evidence does not establish
   enough information to determine the claim's accuracy.
7. For Partially Supported, identify the supporting and contradicting
   evidence IDs where applicable.
8. Confidence score must be between 0.0 and 1.0.
9. Return only evidence IDs present in the supplied evidence.
10. Do not assign the same evidence ID to both lists.
11. Do not confuse relevance with factual support.

Return ONLY valid JSON:

{{
    "verdict": "Supported",
    "confidence_score": 0.85,
    "supporting_evidence": ["evidence_id_1"],
    "contradicting_evidence": [],
    "explanation": "Explanation of the verdict."
}}

Allowed verdicts:
- Supported
- Partially Supported
- Contradicted
- Insufficient Evidence
"""

    response = generate_content_with_retry(
        _get_client(),
        model="gemini-3.5-flash",
        contents=prompt,
        config={"response_mime_type": "application/json"},
    )

    try:
        result_data = json.loads(response.text)
        result_data["claim_id"] = data.claim_id

        result = FactCheckResult.model_validate(result_data)

    except (json.JSONDecodeError, TypeError, ValueError) as error:
        raise ValueError(
            f"Invalid Fact Checker response: {error}"
        ) from error

    supporting_ids = set(result.supporting_evidence)
    contradicting_ids = set(result.contradicting_evidence)

    returned_ids = supporting_ids | contradicting_ids

    if not returned_ids.issubset(valid_evidence_ids):
        raise ValueError(
            "Gemini returned evidence IDs that were not provided."
        )

    if supporting_ids.intersection(contradicting_ids):
        raise ValueError(
            "An evidence ID cannot be both supporting and contradicting."
        )

    if result.verdict == "Supported" and not supporting_ids:
        raise ValueError(
            "Supported verdict must contain supporting evidence."
        )

    if result.verdict == "Contradicted" and not contradicting_ids:
        raise ValueError(
            "Contradicted verdict must contain contradicting evidence."
        )

    if result.verdict == "Partially Supported" and not returned_ids:
        raise ValueError(
            "Partially Supported verdict must contain supporting "
            "or contradicting evidence."
        )

    return result


def to_agent_output(
    result: FactCheckResult,
    evidence: list
) -> AgentOutput:
    """
    Convert the internal FactCheckResult into the
    shared AgentOutput contract for downstream agents.
    """

    from intelligence.rre.reliability import score_source_reliability

    verdict_mapping = {
        "Supported": "VERIFIED",
        "Partially Supported": "PARTIALLY_SUPPORTED",
        "Contradicted": "CONTRADICTED",
        "Insufficient Evidence": "UNSUPPORTED"
    }

    # A model's confidence describes its interpretation of the supplied text;
    # it does not establish that the publishers themselves are trustworthy.
    # Calibrate confidence against publisher quality and avoid a full VERIFIED
    # verdict when support comes only from low-quality or unclassified sources.
    source_quality = score_source_reliability(evidence)
    calibrated_confidence = round(
        result.confidence_score * source_quality, 2
    )
    verdict = verdict_mapping[result.verdict]
    source_quality_downgrade = (
        result.verdict == "Supported"
        and source_quality < 0.60
        and bool(result.supporting_evidence)
    )
    if source_quality_downgrade:
        verdict = "PARTIALLY_SUPPORTED"

    explanation = result.explanation
    if source_quality_downgrade:
        explanation = (
            f"{explanation} Source-quality calibration: the supplied text "
            f"was interpreted as supportive, but the available publishers "
            f"have a low or unverified reliability score ({source_quality:.2f}); "
            "therefore the final verdict is PARTIALLY_SUPPORTED rather than "
            "VERIFIED. This is a source-confidence limitation, not evidence "
            "that the claim is false."
        )
    else:
        explanation = (
            f"{explanation} Source reliability for the supplied evidence: "
            f"{source_quality:.2f} on a 0-1 scale."
        )

    shared_evidence = [
        EvidenceItem(
            evidence_id=item.evidence_id,
            claim_id=item.claim_id or result.claim_id,
            evidence_text=item.evidence_text,
            source_type=item.source_type,
            source_name=item.source_name,
            url=item.url,
            title=item.title,
            publication_year=item.publication_year,
            retrieval_distance=item.retrieval_distance,
            relevance_score=item.relevance_score
        )
        for item in evidence
    ]

    return AgentOutput(
        agent="fact_checker",
        status="completed",
        findings=[explanation],
        confidence=calibrated_confidence,
        verdict=verdict,
        evidence=shared_evidence,
        issues=[],
        claim_id=result.claim_id,
        claim_ids=[result.claim_id],
        metadata={
            "supporting_evidence": result.supporting_evidence,
            "contradicting_evidence": result.contradicting_evidence,
            "source_reliability": source_quality,
            "source_quality_downgrade": source_quality_downgrade,
        }
    )
