"""Deterministic, explainable complexity scoring for ArgumentGraph data."""

from typing import Any

from orchestration.ddoe.schemas import ComplexityScore


DEFAULT_WEIGHTS = {
    "claim_density": 0.20,
    "premise_density": 0.15,
    "factual_ratio": 0.25,
    "policy_presence": 0.25,
    "assumption_load": 0.15,
}


def _to_dict(argument_graph: Any) -> dict[str, Any]:
    if hasattr(argument_graph, "model_dump"):
        return argument_graph.model_dump()
    if isinstance(argument_graph, dict):
        return argument_graph
    raise TypeError("argument_graph must be a dictionary or Pydantic model")


def compute_complexity(argument_graph: Any) -> ComplexityScore:
    """Calculate a 0-1 score from claims, premises, claim types and assumptions.

    The parser's current claim types are `factual`, `value`, and `policy`.
    Missing collections are treated as empty so this function can validate
    partial parser output without crashing.
    """
    graph = _to_dict(argument_graph)
    claims = graph.get("claims") or []
    premises = graph.get("premises") or []
    assumptions = graph.get("assumptions") or []

    claim_types = [
        str(claim.get("claim_type", "")).strip().lower()
        for claim in claims
        if isinstance(claim, dict)
    ]
    claim_count = len(claims)
    factual_count = sum(kind == "factual" for kind in claim_types)
    policy_count = sum(kind == "policy" for kind in claim_types)

    features = {
        "claim_density": min(claim_count / 5.0, 1.0),
        "premise_density": min(len(premises) / 8.0, 1.0),
        "factual_ratio": factual_count / max(claim_count, 1),
        "policy_presence": 1.0 if policy_count else 0.0,
        "assumption_load": min(len(assumptions) / 4.0, 1.0),
    }
    score = sum(features[name] * DEFAULT_WEIGHTS[name] for name in DEFAULT_WEIGHTS)

    return ComplexityScore(
        score=round(min(max(score, 0.0), 1.0), 4),
        features={name: round(value, 4) for name, value in features.items()},
        weights=DEFAULT_WEIGHTS.copy(),
    )
