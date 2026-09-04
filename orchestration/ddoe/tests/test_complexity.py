import pytest

from orchestration.ddoe.complexity import compute_complexity


def test_empty_argument_has_zero_complexity():
    result = compute_complexity({
        "claims": [],
        "premises": [],
        "assumptions": [],
    })

    assert result.score == 0.0
    assert result.features["claim_density"] == 0.0
    assert result.features["premise_density"] == 0.0
    assert result.features["factual_ratio"] == 0.0
    assert result.features["policy_presence"] == 0.0
    assert result.features["assumption_load"] == 0.0


def test_factual_and_policy_argument():
    argument_graph = {
        "claims": [
            {"claim_type": "factual"},
            {"claim_type": "policy"},
        ],
        "premises": [{}, {}],
        "assumptions": [{}],
    }

    result = compute_complexity(argument_graph)

    assert result.score == pytest.approx(0.53)
    assert result.features["claim_density"] == pytest.approx(0.4)
    assert result.features["premise_density"] == pytest.approx(0.25)
    assert result.features["factual_ratio"] == pytest.approx(0.5)
    assert result.features["policy_presence"] == 1.0
    assert result.features["assumption_load"] == pytest.approx(0.25)


def test_factual_ratio_counts_only_factual_claims():
    argument_graph = {
        "claims": [
            {"claim_type": "factual"},
            {"claim_type": "opinion"},
            {"claim_type": "opinion"},
        ],
        "premises": [],
        "assumptions": [],
    }

    result = compute_complexity(argument_graph)

    assert result.features["factual_ratio"] == pytest.approx(1 / 3)
    assert result.features["policy_presence"] == 0.0


def test_complexity_features_are_capped():
    argument_graph = {
        "claims": [{"claim_type": "factual"}] * 10,
        "premises": [{}] * 20,
        "assumptions": [{}] * 10,
    }

    result = compute_complexity(argument_graph)

    assert result.features["claim_density"] == 1.0
    assert result.features["premise_density"] == 1.0
    assert result.features["factual_ratio"] == 1.0
    assert result.features["assumption_load"] == 1.0
    assert 0.0 <= result.score <= 1.0
