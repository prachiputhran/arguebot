from orchestration.ddoe.complexity import compute_complexity


def test_complexity_is_weighted_and_normalized():
    graph = {
        "claims": [
            {"id": "c1", "text": "A factual claim", "claim_type": "factual"},
            {"id": "c2", "text": "Another fact", "claim_type": "factual"},
            {"id": "c3", "text": "A policy claim", "claim_type": "policy"},
            {"id": "c4", "text": "A value claim", "claim_type": "value"},
        ],
        "premises": [{"id": f"p{i}", "text": "premise"} for i in range(5)],
        "assumptions": ["a1", "a2"],
    }
    result = compute_complexity(graph)
    assert 0.0 <= result.score <= 1.0
    assert result.features["factual_ratio"] == 0.5
    assert result.features["policy_presence"] == 1.0
    assert result.weights["claim_density"] == 0.2


def test_empty_graph_has_zero_complexity():
    result = compute_complexity({"claims": [], "premises": [], "assumptions": []})
    assert result.score == 0.0
