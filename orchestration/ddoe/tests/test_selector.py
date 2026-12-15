from orchestration.ddoe.complexity import compute_complexity
from orchestration.ddoe.selector import select_agents

def test_simple_value_argument_skips_specialist_agents():
    complexity = compute_complexity({"claims": [{"claim_type": "value"}], "premises": [], "assumptions": []})
    selected = select_agents(complexity)
    assert selected == ["argument_parser", "devil_advocate", "debate_judge"]
    assert "Not selected" in complexity.selection_reasons["fact_checker"]

def test_factual_policy_argument_selects_relevant_agents():
    graph = {"claims": [{"claim_type": "factual"}, {"claim_type": "policy"}], "premises": [{} for _ in range(8)], "assumptions": ["a1", "a2", "a3", "a4"]}
    selected = select_agents(compute_complexity(graph))
    assert selected == ["argument_parser", "evidence_retrieval", "fact_checker", "logical_analysis", "bias_detection", "devil_advocate", "debate_judge"]

def test_thresholds_are_strict():
    from orchestration.ddoe.schemas import ComplexityScore
    score = ComplexityScore(score=0.5, features={"factual_ratio": 0.3, "policy_presence": 0.0})
    selected = select_agents(score)
    assert "evidence_retrieval" not in selected
    assert "fact_checker" not in selected
    assert "logical_analysis" not in selected
