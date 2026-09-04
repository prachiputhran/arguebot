from typing import Any, Dict

from langgraph.graph import END, START, StateGraph

from .complexity import compute_complexity
from .schemas import DebateState
from .selector import select_agents


def analyze_complexity(state: DebateState) -> Dict[str, Any]:
    """Compute complexity from the supplied ArgumentGraph."""
    complexity = compute_complexity(state.argument_graph or {})

    return {
        "complexity": complexity,
    }


def select_required_agents(state: DebateState) -> Dict[str, Any]:
    """Select agents using the computed complexity score."""
    if state.complexity is None:
        raise ValueError("Complexity must be computed before selecting agents.")

    agents = select_agents(state.complexity)

    return {
        "complexity": state.complexity,
        "required_agents": agents,
    }


def build_ddoe_graph():
    """Build the initial DDOE orchestration graph."""

    workflow = StateGraph(DebateState)

    workflow.add_node("complexity", analyze_complexity)
    workflow.add_node("agent_selection", select_required_agents)

    workflow.add_edge(START, "complexity")
    workflow.add_edge("complexity", "agent_selection")
    workflow.add_edge("agent_selection", END)

    return workflow.compile()
