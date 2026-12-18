
from intelligence.ace.schemas import ConsensusResult
from intelligence.rre.schemas import ReliabilityScore
from intelligence.explainability.schemas import FinalOutput


def _get_value(item, field, default=None):
    """Read a field from either a dictionary or a Pydantic model."""
    if isinstance(item, dict):
        return item.get(field, default)

    return getattr(item, field, default)


def _as_list(items):
    """Normalize optional values into a list."""
    if items is None:
        return []

    if isinstance(items, list):
        return items

    if isinstance(items, (tuple, set)):
        return list(items)

    return [items]


def _get_claim_outputs(claim_id, agent_outputs):
    """Collect completed agent outputs relevant to the claim."""
    collected = {}

    for agent_name, outputs in (agent_outputs or {}).items():
        matching_outputs = []

        for output in _as_list(outputs):
            status = _get_value(output, "status", "completed")

            if status != "completed":
                continue

            output_claim_id = _get_value(output, "claim_id")
            output_claim_ids = _get_value(output, "claim_ids", []) or []

            if output_claim_id and output_claim_id != claim_id:
                continue

            if output_claim_ids and claim_id not in output_claim_ids:
                continue

            matching_outputs.append(output)

        if matching_outputs:
            collected[agent_name] = matching_outputs

    return collected


def _collect_unique(items):
    """Remove duplicate and empty text values."""
    result = []

    for item in items:
        if not isinstance(item, str):
            continue

        item = item.strip()

        if item and item not in result:
            result.append(item)

    return result


def _build_citations(agent_outputs):
    """Build citations using identifiable source metadata only."""
    citations = []

    for outputs in agent_outputs.values():
        for output in outputs:
            evidence_items = _as_list(
                _get_value(output, "evidence", [])
            )

            for evidence in evidence_items:
                title = _get_value(evidence, "title")
                source_name = _get_value(evidence, "source_name")
                url = _get_value(evidence, "url")

                title = title.strip() if isinstance(title, str) else ""
                source_name = (
                    source_name.strip()
                    if isinstance(source_name, str)
                    else ""
                )
                url = url.strip() if isinstance(url, str) else ""

                source_label = title or source_name

                if source_label and url:
                    citation = f"{source_label} - {url}"
                elif source_label:
                    citation = source_label
                elif url:
                    citation = url
                else:
                    continue

                citations.append(citation)

    return _collect_unique(citations)


def _collect_evidence_ids(fact_checker_outputs, metadata_key):
    """Collect evidence IDs from Fact Checker's metadata."""
    evidence_ids = []

    for output in fact_checker_outputs:
        metadata = _get_value(output, "metadata", {}) or {}
        ids = _get_value(metadata, metadata_key, [])

        evidence_ids.extend(_as_list(ids))

    return _collect_unique(evidence_ids)


def generate_final_output(
    claim_id: str,
    consensus: ConsensusResult,
    reliability: ReliabilityScore,
    agent_outputs: dict,
):
    """Generate an explainable final result for one claim."""

    strengths = []
    weaknesses = []
    fallacies = []
    fact_check_explanations = []
    improvement_suggestions = []
    score_explanation = []

    relevant_outputs = _get_claim_outputs(
        claim_id,
        agent_outputs,
    )

    logical_outputs = relevant_outputs.get(
        "logical_analysis", []
    )

    bias_outputs = relevant_outputs.get(
        "bias_detection", []
    )

    evidence_outputs = relevant_outputs.get(
        "evidence_retrieval", []
    )

    devil_outputs = relevant_outputs.get(
        "devil_advocate", []
    )

    fact_checker_outputs = relevant_outputs.get(
        "fact_checker", []
    )

    # Logical warnings are not automatically formal fallacies. Keep
    # ordinary reasoning risks as weaknesses and reserve the fallacy list
    # for findings that explicitly identify a fallacy.
    for output in logical_outputs:
        logical_findings = _as_list(
            _get_value(output, "findings", [])
        )
        reasoning_risks = (
            "the claim uses absolute",
            "a conclusion indicator appears",
            "the claim makes a causal",
            "no explicit premise",
        )
        for finding in logical_findings:
            if not isinstance(finding, str):
                continue
            lowered_finding = finding.lower()
            if any(marker in lowered_finding for marker in reasoning_risks):
                weaknesses.append(finding)
            else:
                # The logical-analysis agent emits named fallacies such as
                # "False cause" and "Ad hominem" without always using the
                # word "fallacy" in the finding itself.
                fallacies.append(finding)
        weaknesses.extend(
            _as_list(_get_value(output, "issues", []))
        )

    # Surface bias review as a qualified risk, not as proof of bias.
    for output in bias_outputs:
        weaknesses.extend(
            f"Bias review: {finding}"
            for finding in _as_list(_get_value(output, "findings", []))
        )
        weaknesses.extend(
            _as_list(_get_value(output, "issues", []))
        )

    # Retrieval counts alone are not proof. Surface only retrieval failures
    # or empty results as a gap that the argument still needs to address.
    for output in evidence_outputs:
        evidence_items = _as_list(_get_value(output, "evidence", []))
        if not evidence_items:
            weaknesses.extend(
                f"Evidence retrieval: {finding}"
                for finding in _as_list(_get_value(output, "findings", []))
            )
            weaknesses.extend(
                _as_list(_get_value(output, "issues", []))
            )

    # Collect weaknesses identified by the devil's advocate.
    for output in devil_outputs:
        weaknesses.extend(
            _as_list(_get_value(output, "findings", []))
        )

        weaknesses.extend(
            _as_list(_get_value(output, "issues", []))
        )

    # Collect Fact Checker explanations and classify them by verdict.
    for output in fact_checker_outputs:
        findings = _as_list(
            _get_value(output, "findings", [])
        )

        fact_check_explanations.extend(findings)

        verdict = _get_value(output, "verdict")

        if verdict == "VERIFIED":
            strengths.extend(
                f"Fact Checker: {finding}"
                for finding in findings
            )

        elif verdict in {
            "CONTRADICTED",
            "UNSUPPORTED",
            "PARTIALLY_SUPPORTED",
        }:
            weaknesses.extend(
                f"Fact Checker: {finding}"
                for finding in findings
            )

    fact_check_explanations = _collect_unique(
        fact_check_explanations
    )

    # Preserve supporting and contradicting evidence IDs.
    supporting_evidence_ids = _collect_evidence_ids(
        fact_checker_outputs,
        "supporting_evidence",
    )

    contradicting_evidence_ids = _collect_evidence_ids(
        fact_checker_outputs,
        "contradicting_evidence",
    )

    # Build citations from structured evidence records.
    citations = _build_citations(relevant_outputs)

    # Report source availability only when identifiable source details exist.
    if citations and any(
        _get_value(output, "verdict") == "VERIFIED"
        for output in fact_checker_outputs
    ):
        strengths.append("The Fact Checker found evidence supporting the claim.")
    elif citations:
        strengths.append("Relevant sources were retrieved; their support is not established by citation availability alone.")

    # Suggest identifiable sources if no usable citations are available.
    if not citations:
        improvement_suggestions.append(
            "Add reliable sources with identifiable titles or URLs."
        )

    if fallacies:
        improvement_suggestions.append(
            "Review the detected logical fallacies and correct the reasoning."
        )

    if weaknesses:
        improvement_suggestions.append(
            "Address the identified weaknesses before accepting the argument."
        )

    if consensus.conflicts:
        improvement_suggestions.append(
            "Review disagreements between agents before making a final decision."
        )

    if not improvement_suggestions and (
        strengths
        or weaknesses
        or fallacies
        or citations
        or fact_check_explanations
    ):
        improvement_suggestions.append(
            "Continue monitoring the argument with reliable evidence."
        )

    # Calculate scores.
    argument_score = round(
        (
            consensus.consensus_confidence * 0.5
            + reliability.overall_reliability * 0.5
        ) * 100
    )

    evidence_score = round(
        reliability.evidence_quality * 100
    )

    logical_score = round(
        reliability.logical_reliability * 100
    )

    reliability_score = round(
        reliability.overall_reliability * 100
    )

    # Explain the scores.
    score_explanation.extend([
        f"Argument score: {argument_score}/100, based on consensus confidence and overall reliability.",
        f"Evidence quality: {evidence_score}/100, based on the available fact-check assessment.",
        f"Source reliability: {round(reliability.source_reliability * 100)}/100, based on publisher/source classifications; this measures source trust, not whether a passage directly proves the claim.",
        f"Logical consistency: {logical_score}/100, based on detected logical findings.",
        f"Overall reliability: {reliability_score}/100, calculated as 30% source reliability + 30% evidence quality + 25% logical reliability + 15% agent consistency.",
    ])

    # Preserve ACE conflict descriptions.
    conflicts_resolved = _collect_unique(
        _as_list(consensus.conflicts)
    )

    return FinalOutput(
        argument_score=argument_score,
        evidence_quality=evidence_score,
        logical_consistency=logical_score,
        reliability=reliability_score,
        verdict=consensus.overall_verdict,
        strengths=_collect_unique(strengths),
        weaknesses=_collect_unique(weaknesses),
        detected_fallacies=_collect_unique(fallacies),
        fact_check_explanations=fact_check_explanations,
        supporting_evidence_ids=supporting_evidence_ids,
        contradicting_evidence_ids=contradicting_evidence_ids,
        conflicts_resolved=conflicts_resolved,
        citations=citations,
        improvement_suggestions=_collect_unique(
            improvement_suggestions
        ),
        score_explanation=score_explanation,
    )
