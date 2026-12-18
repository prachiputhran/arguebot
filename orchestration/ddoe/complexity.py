"""Deterministic, explainable complexity scoring for ArgumentGraph data."""
from typing import Any
from orchestration.ddoe.schemas import ComplexityScore

DEFAULT_WEIGHTS = {"claim_density": 0.20, "premise_density": 0.15, "factual_ratio": 0.25, "policy_presence": 0.25, "assumption_load": 0.15}

def _to_dict(argument_graph: Any) -> dict[str, Any]:
    if hasattr(argument_graph, "model_dump"):
        return argument_graph.model_dump()
    if isinstance(argument_graph, dict):
        return argument_graph
    raise TypeError("argument_graph must be a dictionary or Pydantic model")

def compute_complexity(argument_graph: Any) -> ComplexityScore:
    """Calculate a normalized score from claims, premises, claim types and assumptions."""
    graph = _to_dict(argument_graph)
    claims, premises, assumptions = graph.get("claims") or [], graph.get("premises") or [], graph.get("assumptions") or []
    claim_types = [str(c.get("claim_type", "")).strip().lower() for c in claims if isinstance(c, dict)]
    count = len(claims)
    features = {
        "claim_density": min(count / 5.0, 1.0),
        "premise_density": min(len(premises) / 8.0, 1.0),
        "factual_ratio": sum(t == "factual" for t in claim_types) / max(count, 1),
        "policy_presence": 1.0 if any(t == "policy" for t in claim_types) else 0.0,
        "assumption_load": min(len(assumptions) / 4.0, 1.0),
    }
    score = sum(features[k] * DEFAULT_WEIGHTS[k] for k in DEFAULT_WEIGHTS)
    return ComplexityScore(score=round(min(max(score, 0.0), 1.0), 4), features={k: round(v, 4) for k, v in features.items()}, weights=DEFAULT_WEIGHTS.copy())
