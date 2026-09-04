import pytest

from orchestration.ddoe.graph import build_ddoe_graph


def test_ddoe_graph_computes_complexity_and_selects_agents():
    graph = build_ddoe_graph()

    state = {
        "raw_text": "The government should regulate social media.",
        "argument_graph": {
            "claims": [
                {"claim_type": "policy"},
                {"claim_type": "factual"},
            ],
            "premises": [
                {},
                {},
            ],
            "assumptions": [
                {},
            ],
        },
        "agent_results": {},
        "final_output": None,
    }

    result = graph.invoke(state)

    assert result["complexity"] is not None
    assert result["complexity"].score == 0.53

    assert result["required_agents"] == [
        "argument_parser",
        "evidence_retrieval",
        "fact_checker",
        "logical_analysis",
        "bias_detection",
        "devil_advocate",
        "debate_judge",
    ]

    assert len(result["complexity"].selection_decisions) == 7


def test_ddoe_graph_skips_unnecessary_agents_for_simple_argument():
    graph = build_ddoe_graph()

    state = {
        "raw_text": "I like chocolate ice cream.",
        "argument_graph": {
            "claims": [
                {"claim_type": "opinion"},
            ],
            "premises": [],
            "assumptions": [],
        },
        "agent_results": {},
        "final_output": None,
    }

    result = graph.invoke(state)

    assert result["complexity"].score == pytest.approx(0.04)

    assert result["required_agents"] == [
        "argument_parser",
        "devil_advocate",
        "debate_judge",
    ]

    decisions = {
        decision.agent: decision
        for decision in result["complexity"].selection_decisions
    }

    assert decisions["evidence_retrieval"].selected is False
    assert decisions["fact_checker"].selected is False
    assert decisions["logical_analysis"].selected is False
    assert decisions["bias_detection"].selected is False
