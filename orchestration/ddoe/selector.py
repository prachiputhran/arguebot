"""Rule-based agent selection with a human-readable decision trail."""

from orchestration.ddoe.schemas import ComplexityScore

FACTUAL_RATIO_THRESHOLD = 0.30
COMPLEXITY_THRESHOLD = 0.50


def select_agents(complexity: ComplexityScore) -> list[str]:
    """Populate required_agents and selection_reasons, then return the list."""
    features = complexity.features
    factual_ratio = features.get("factual_ratio", 0.0)
    policy_presence = features.get("policy_presence", 0.0)

    selected = ["argument_parser"]
    reasons = {
        "argument_parser": "Always selected: the structured ArgumentGraph is the input to DDOE."
    }

    if factual_ratio > FACTUAL_RATIO_THRESHOLD:
        selected.extend(["evidence_retrieval", "fact_checker"])
        reasons["evidence_retrieval"] = (
            f"Selected because factual_ratio={factual_ratio:.2f} exceeds "
            f"the {FACTUAL_RATIO_THRESHOLD:.2f} threshold."
        )
        reasons["fact_checker"] = reasons["evidence_retrieval"]
    else:
        reason = (
            f"Not selected because factual_ratio={factual_ratio:.2f} does not "
            f"exceed the {FACTUAL_RATIO_THRESHOLD:.2f} threshold."
        )
        reasons["evidence_retrieval"] = reason
        reasons["fact_checker"] = reason

    if complexity.score > COMPLEXITY_THRESHOLD:
        selected.append("logical_analysis")
        reasons["logical_analysis"] = (
            f"Selected because complexity_score={complexity.score:.2f} exceeds "
            f"the {COMPLEXITY_THRESHOLD:.2f} threshold."
        )
    else:
        reasons["logical_analysis"] = (
            f"Not selected because complexity_score={complexity.score:.2f} does "
            f"not exceed the {COMPLEXITY_THRESHOLD:.2f} threshold."
        )

    if policy_presence > 0.0:
        selected.append("bias_detection")
        reasons["bias_detection"] = "Selected because at least one policy claim was detected."
    else:
        reasons["bias_detection"] = "Not selected because no policy claim was detected."

    selected.extend(["devil_advocate", "debate_judge"])
    reasons["devil_advocate"] = "Always selected as the adversarial challenge stage."
    reasons["debate_judge"] = "Always selected as the final evaluation stage."

    complexity.required_agents = selected
    complexity.selection_reasons = reasons
    return selected
