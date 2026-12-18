"""Claim-specific adversarial analysis for the DDOE pipeline.

This module deliberately uses only the parsed argument and retrieved evidence.
It does not invent counter-evidence or treat missing evidence as disproof.
"""
from __future__ import annotations

import re
from typing import Any

from orchestration.ddoe.schemas import AgentOutput


_ABSOLUTES = ("always", "never", "everyone", "nobody", "all", "none", "only", "guaranteed")
_CAUSAL = (
    "causes", "cause", "leads to", "lead to", "results in", "result in",
    "because", "therefore", "prevents", "ensures",
)
_OUTCOME = ("improves", "increases", "reduces", "decreases", "raises", "lowers")
_COMPARATIVES = ("better", "worse", "best", "worst", "more effective", "most effective", "superior")
_PREDICTIVE = ("will", "going to", "inevitably", "certainly", "guarantees", "guarantee")


def _items(value: Any) -> list:
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def _contains_phrase(text: str, phrases: tuple[str, ...]) -> list[str]:
    lowered = text.lower()
    return [phrase for phrase in phrases if re.search(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", lowered)]


def analyze_claim(claim: dict[str, Any], state: dict[str, Any]) -> AgentOutput:
    """Produce evidence-aware, claim-specific challenges for one parsed claim."""
    claim_id = str(claim.get("id", ""))
    claim_text = str(claim.get("text", "")).strip()
    lowered = claim_text.lower()
    findings: list[str] = []
    checks: list[str] = []

    graph = state.get("argument_graph", {}) or {}
    premises = [
        item for item in graph.get("premises", [])
        if isinstance(item, dict) and item.get("supports_claim_id") == claim_id
    ]
    if not premises:
        findings.append(
            "No explicit parsed premise is linked to this claim; the argument needs a stated reason or supporting premise."
        )
        checks.append("premise_linkage")

    absolutes = _contains_phrase(claim_text, _ABSOLUTES)
    if absolutes:
        findings.append(
            "The claim uses broad or absolute wording (" + ", ".join(absolutes) +
            "); test it against exceptions and narrower cases before accepting it."
        )
        checks.append("absolute_scope")

    causal_terms = _contains_phrase(claim_text, _CAUSAL)
    if causal_terms:
        findings.append(
            "The claim explicitly uses causal wording (" + ", ".join(causal_terms) +
            "); check whether the cited material establishes a causal relationship rather than association alone."
        )
        checks.append("causal_support")

    outcome_terms = _contains_phrase(claim_text, _OUTCOME)
    if outcome_terms:
        findings.append(
            "The claim asserts an outcome (" + ", ".join(outcome_terms) +
            "); check that the outcome is defined and measured, and that the evidence covers the stated result."
        )
        checks.append("outcome_measurement")

    comparisons = _contains_phrase(claim_text, _COMPARATIVES)
    if comparisons:
        findings.append(
            "The comparative wording (" + ", ".join(comparisons) +
            ") needs a defined baseline, comparison group, and measurable criterion."
        )
        checks.append("comparative_baseline")

    predictions = _contains_phrase(claim_text, _PREDICTIVE)
    if predictions:
        findings.append(
            "The claim makes a prediction or expresses certainty (" + ", ".join(predictions) +
            "); identify the assumptions, timeframe, and evidence that would make the prediction testable."
        )
        checks.append("prediction_assumptions")

    evidence_outputs = state.get("agent_results", {}).get("evidence_retrieval", [])
    retrieved = []
    for output in _items(evidence_outputs):
        if not isinstance(output, dict) or output.get("status", "completed") != "completed":
            continue
        if output.get("claim_id") not in (None, claim_id):
            continue
        if output.get("claim_ids") and claim_id not in output["claim_ids"]:
            continue
        for item in _items(output.get("evidence")):
            if isinstance(item, dict) and item.get("claim_id") in (None, claim_id):
                retrieved.append(item)

    fact_outputs = state.get("agent_results", {}).get("fact_checker", [])
    fact_result = next((
        output for output in _items(fact_outputs)
        if isinstance(output, dict)
        and output.get("status", "completed") == "completed"
        and output.get("claim_id") in (None, claim_id)
        and (not output.get("claim_ids") or claim_id in output["claim_ids"])
    ), None)

    fact_metadata = (fact_result or {}).get("metadata", {}) or {}
    supporting_ids = set(fact_metadata.get("supporting_evidence", []) or [])
    contradicting_ids = set(fact_metadata.get("contradicting_evidence", []) or [])

    if not retrieved:
        findings.append(
            "No retrieved evidence is attached to this claim; its factual accuracy remains untested by the current evidence set."
        )
        checks.append("evidence_coverage")
    elif fact_result is None:
        findings.append(
            f"{len(retrieved)} source item(s) were retrieved, but no completed fact-check assessment is attached; retrieval relevance alone does not establish support."
        )
        checks.append("fact_check_completion")
    else:
        evidence_ids = {item.get("evidence_id") for item in retrieved if item.get("evidence_id")}
        if contradicting_ids:
            findings.append(
                "The Fact Checker identified contradicting evidence (" +
                ", ".join(sorted(contradicting_ids)) +
                "); reconcile those sources with the supporting material before accepting the claim."
            )
            checks.append("contradicting_evidence")
        if supporting_ids and not contradicting_ids:
            findings.append(
                f"The Fact Checker marked {len(supporting_ids)} evidence item(s) as supporting and none as contradicting; check source independence, quality, date, and whether the evidence covers the full wording of the claim."
            )
            checks.append("supporting_evidence_scope")
        if not supporting_ids and not contradicting_ids:
            findings.append(
                "The completed fact-check did not identify supporting or contradicting evidence IDs; the verdict should be treated as unresolved rather than as a demonstrated counterexample."
            )
            checks.append("unresolved_evidence")
        if (supporting_ids | contradicting_ids) - evidence_ids:
            findings.append(
                "Some evidence IDs used by the Fact Checker are not present in the retrieval output attached to this claim; verify evidence traceability."
            )
            checks.append("evidence_traceability")

    if not findings:
        findings.append(
            "No specific counterexample was established from the parsed premises and attached evidence; this is not proof that the claim is true, and the claim should remain open to new contrary evidence."
        )
        checks.append("no_counterexample_in_current_record")

    confidence = 0.65 if any(
        key in checks for key in ("contradicting_evidence", "absolute_scope", "causal_support", "comparative_baseline")
    ) else 0.55

    return AgentOutput(
        agent="devil_advocate",
        claim_id=claim_id,
        claim_ids=[claim_id],
        findings=findings,
        confidence=confidence,
        metadata={
            "analysis_type": "evidence_aware_adversarial_review",
            "checks_performed": checks,
            "retrieved_evidence_count": len(retrieved),
            "supporting_evidence_ids": sorted(supporting_ids),
            "contradicting_evidence_ids": sorted(contradicting_ids),
        },
    )
