from orchestration.ddoe.complexity import compute_complexity

def test_complexity_is_weighted_and_normalized():
    graph = {"claims": [{"claim_type": "factual"}, {"claim_type": "factual"}, {"claim_type": "policy"}, {"claim_type": "value"}], "premises": [{} for _ in range(5)], "assumptions": ["a1", "a2"]}
    result = compute_complexity(graph)
    assert 0 <= result.score <= 1
    assert result.features["factual_ratio"] == 0.5
    assert result.features["policy_presence"] == 1.0
    assert result.weights["claim_density"] == 0.2

def test_empty_graph_has_zero_complexity():
    assert compute_complexity({"claims": [], "premises": [], "assumptions": []}).score == 0.0

def test_accepts_pydantic_argument_graph():
    from agents.argument_parser.schemas import ArgumentGraph
    graph = ArgumentGraph(original_text="x", claims=[], premises=[], conclusion="x", assumptions=[], evidence_required=[])
    assert compute_complexity(graph).score == 0.0
