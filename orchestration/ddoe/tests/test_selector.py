from orchestration.ddoe.complexity import compute_complexity
from orchestration.ddoe.selector import select_agents


def test_simple_value_argument_skips_specialist_agents():
    graph = {
        "claims": [{"id": "c1", "text": "Chocolate is delicious", "claim_type": "value"}],
        "premises": [],
        "assumptions": [],
    }
    complexity = compute_complexity(graph)
    selected = select_agents(complexity)
    assert selected == ["argument_parser", "devil_advocate", "debate_judge"]
    assert "Not selected" in complexity.selection_reasons["fact_checker"]


def test_factual_policy_argument_selects_relevant_agents():
    graph = {
        "claims": [
            {"id": "c1", "text": "Emissions are rising", "claim_type": "factual"},
            {"id": "c2", "text": "The government should act", "claim_type": "policy"},
        ],
        "premises": [{"id": f"p{i}", "text": "premise"} for i in range(8)],
        "assumptions": ["a1", "a2", "a3", "a4"],
    }
    complexity = compute_complexity(graph)
    selected = select_agents(complexity)
    assert "evidence_retrieval" in selected
    assert "fact_checker" in selected
    assert "bias_detection" in selected
    assert "logical_analysis" in selected
