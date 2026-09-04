from typing import Any, Dict

from .schemas import ComplexityScore


def compute_complexity(argument_graph: Dict[str, Any]) -> ComplexityScore:
    """
    Compute an explainable 0-1 complexity score from an ArgumentGraph.

    The score is deterministic and based on structural features extracted
    from Person 1's argument parser output.
    """

    claims = argument_graph.get("claims", [])
    premises = argument_graph.get("premises", [])
    assumptions = argument_graph.get("assumptions", [])

    n_claims = len(claims)
    n_premises = len(premises)
    n_assumptions = len(assumptions)

    factual_claims = sum(
        1
        for claim in claims
        if claim.get("claim_type") == "factual"
    )

    policy_claims = sum(
        1
        for claim in claims
        if claim.get("claim_type") == "policy"
    )

    features = {
        "claim_density": min(n_claims / 5, 1.0),
        "premise_density": min(n_premises / 8, 1.0),
        "factual_ratio": factual_claims / max(n_claims, 1),
        "policy_presence": 1.0 if policy_claims > 0 else 0.0,
        "assumption_load": min(n_assumptions / 4, 1.0),
    }

    weights = {
        "claim_density": 0.20,
        "premise_density": 0.15,
        "factual_ratio": 0.25,
        "policy_presence": 0.25,
        "assumption_load": 0.15,
    }

    score = sum(
        features[name] * weights[name]
        for name in features
    )

    return ComplexityScore(
        score=score,
        features=features,
    )
