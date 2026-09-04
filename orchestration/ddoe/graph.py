from typing import Any, Dict

from langgraph.graph import END, START, StateGraph

from .complexity import compute_complexity
from .schemas import AgentOutput, DebateState 
from .selector import select_agents


AGENT_NAMES = [
    "argument_parser",
    "evidence_retrieval",
    "fact_checker",
    "logical_analysis",
    "bias_detection",
    "devil_advocate",
    "debate_judge",
]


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
        "agent_results": {},
    }


def route_to_first_agent(state: DebateState) -> str:
    """Route only to the first agent selected by the DDOE."""
    if not state.required_agents:
        return END

    return state.required_agents[0]


def route_to_next_agent(state: DebateState) -> str:
    """Route to the next selected agent that has not executed yet."""
    for agent in state.required_agents:
        if agent not in state.agent_results:
            return agent

    return END


def make_agent_node(agent_name: str):
    """Create a placeholder node that returns a standardized AgentOutput."""

    def run_agent(state: DebateState) -> Dict[str, Any]:
        """Record a standardized placeholder output for the selected agent."""
        agent_results = dict(state.agent_results)

        output = AgentOutput(
            agent=agent_name,
            findings=[],
            confidence=0.0,
            evidence=[],
            issues=[],
        )

        agent_results[agent_name] = output

        return {
            "agent_results": agent_results,
        }

    return run_agent


def build_ddoe_graph():
    """Build the DDOE orchestration graph with conditional agent routing."""

    workflow = StateGraph(DebateState)

    # Core DDOE stages.
    workflow.add_node("complexity", analyze_complexity)
    workflow.add_node("agent_selection", select_required_agents)

    # One node per possible agent.
    for agent_name in AGENT_NAMES:
        workflow.add_node(agent_name, make_agent_node(agent_name))

    # Initial workflow.
    workflow.add_edge(START, "complexity")
    workflow.add_edge("complexity", "agent_selection")

    # Route only to the first selected agent.
    workflow.add_conditional_edges(
        "agent_selection",
        route_to_first_agent,
        {
            **{agent_name: agent_name for agent_name in AGENT_NAMES},
            END: END,
        },
    )

    # After each agent, dynamically route to the next selected agent.
    for agent_name in AGENT_NAMES:
        workflow.add_conditional_edges(
            agent_name,
            route_to_next_agent,
            {
                **{next_agent: next_agent for next_agent in AGENT_NAMES},
                END: END,
            },
        )

    return workflow.compile()