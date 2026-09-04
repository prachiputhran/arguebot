import pytest

from orchestration.ddoe.schemas import ComplexityScore
from orchestration.ddoe.selector import select_agents


def test_simple_argument_uses_default_agents():
    complexity = ComplexityScore(
        score=0.2,
        features={
            "claim_density": 0.2,
            "premise_density": 0.1,
            "factual_ratio": 0.0,
            "policy_presence": 0.0,
            "assumption_load": 0.0,
        },
    )

    agents = select_agents(complexity)

    assert agents == [
        "argument_parser",
        "devil_advocate",
        "debate_judge",
    ]
    assert complexity.required_agents == agents


def test_factual_argument_gets_evidence_agents():
    complexity = ComplexityScore(
        score=0.4,
        features={
            "claim_density": 0.4,
            "premise_density": 0.25,
            "factual_ratio": 0.5,
            "policy_presence": 0.0,
            "assumption_load": 0.25,
        },
    )

    agents = select_agents(complexity)

    assert "evidence_retrieval" in agents
    assert "fact_checker" in agents
    assert "logical_analysis" not in agents
    assert "bias_detection" not in agents


def test_complex_policy_argument_gets_all_applicable_agents():
    complexity = ComplexityScore(
        score=0.7,
        features={
            "claim_density": 0.8,
            "premise_density": 0.75,
            "factual_ratio": 0.6,
            "policy_presence": 1.0,
            "assumption_load": 0.5,
        },
    )

    agents = select_agents(complexity)

    assert agents == [
        "argument_parser",
        "evidence_retrieval",
        "fact_checker",
        "logical_analysis",
        "bias_detection",
        "devil_advocate",
        "debate_judge",
    ]


def test_thresholds_are_strict():
    complexity = ComplexityScore(
        score=0.5,
        features={
            "claim_density": 0.5,
            "premise_density": 0.5,
            "factual_ratio": 0.3,
            "policy_presence": 0.0,
            "assumption_load": 0.5,
        },
    )

    agents = select_agents(complexity)

    # Rules use >, not >=.
    assert "evidence_retrieval" not in agents
    assert "fact_checker" not in agents
    assert "logical_analysis" not in agents

def test_selection_decisions_explain_selected_agents():
    complexity = ComplexityScore(
        score=0.6,
        features={
            "claim_density": 0.6,
            "premise_density": 0.5,
            "factual_ratio": 0.5,
            "policy_presence": 1.0,
            "assumption_load": 0.25,
        },
    )

    select_agents(complexity)

    decisions = {
        decision.agent: decision
        for decision in complexity.selection_decisions
    }

    assert decisions["evidence_retrieval"].selected is True
    assert decisions["evidence_retrieval"].feature == "factual_ratio"
    assert decisions["evidence_retrieval"].value == pytest.approx(0.5)
    assert decisions["evidence_retrieval"].threshold == pytest.approx(0.3)

    assert decisions["logical_analysis"].selected is True
    assert decisions["logical_analysis"].feature == "score"
    assert decisions["logical_analysis"].value == pytest.approx(0.6)
    assert decisions["logical_analysis"].threshold == pytest.approx(0.5)

    assert decisions["bias_detection"].selected is True
    assert decisions["bias_detection"].feature == "policy_presence"


def test_selection_decisions_explain_skipped_agents():
    complexity = ComplexityScore(
        score=0.4,
        features={
            "claim_density": 0.4,
            "premise_density": 0.25,
            "factual_ratio": 0.2,
            "policy_presence": 0.0,
            "assumption_load": 0.25,
        },
    )

    select_agents(complexity)

    decisions = {
        decision.agent: decision
        for decision in complexity.selection_decisions
    }

    assert decisions["evidence_retrieval"].selected is False
    assert decisions["evidence_retrieval"].value == pytest.approx(0.2)
    assert decisions["evidence_retrieval"].threshold == pytest.approx(0.3)

    assert decisions["logical_analysis"].selected is False
    assert decisions["logical_analysis"].value == pytest.approx(0.4)
    assert decisions["logical_analysis"].threshold == pytest.approx(0.5)

    assert decisions["bias_detection"].selected is False
    assert decisions["bias_detection"].value == pytest.approx(0.0) 
