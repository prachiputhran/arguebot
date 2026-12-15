"""LangGraph workflow for the Dynamic Debate Orchestration Engine."""

from typing import Any, Callable

from langgraph.graph import END, StateGraph

from orchestration.ddoe.agent_runner import AgentRegistry, execute_selected_agents, run_agent
from orchestration.ddoe.complexity import compute_complexity
from orchestration.ddoe.schemas import AgentOutput, DebateState
from orchestration.ddoe.selector import select_agents

Parser = Callable[[str], Any]


def _default_parser(text: str) -> Any:
    # Lazy import avoids requiring GEMINI_API_KEY merely to import DDOE schemas.
    from agents.argument_parser.parser import parse_argument

    return parse_argument(text)


def build_ddoe_graph(
    parser_fn: Parser | None = None,
    agent_registry: AgentRegistry | None = None,
):
    """Build and compile DDOE. Agent implementations are injected by name."""
    parse = parser_fn or _default_parser
    registry = agent_registry or {}

    def parse_node(state: DebateState) -> DebateState:
        parsed = parse(state["raw_text"])
        argument_graph = parsed.model_dump() if hasattr(parsed, "model_dump") else parsed
        if not isinstance(argument_graph, dict):
            raise TypeError("The argument parser must return an ArgumentGraph or dictionary")
        state["argument_graph"] = argument_graph
        claim_ids = [
            str(claim["id"])
            for claim in argument_graph.get("claims", [])
            if isinstance(claim, dict) and claim.get("id") is not None
        ]
        parser_output = AgentOutput(
            agent="argument_parser",
            findings=[
                f"Parsed {len(argument_graph.get('claims', []))} claims and "
                f"{len(argument_graph.get('premises', []))} premises."
            ],
            confidence=1.0,
            claim_ids=claim_ids,
            metadata={"conclusion": argument_graph.get("conclusion", "")},
        )
        state.setdefault("agent_results", {})["argument_parser"] = [parser_output.model_dump()]
        state.setdefault("errors", [])
        return state

    def complexity_node(state: DebateState) -> DebateState:
        score = compute_complexity(state["argument_graph"])
        state["complexity"] = score.model_dump()
        return state

    def selection_node(state: DebateState) -> DebateState:
        from orchestration.ddoe.schemas import ComplexityScore

        complexity = ComplexityScore.model_validate(state["complexity"])
        selected = select_agents(complexity)
        state["complexity"] = complexity.model_dump()
        state["required_agents"] = selected
        state["selection_log"] = complexity.selection_reasons
        return state

    def agent_execution_node(state: DebateState) -> DebateState:
        return execute_selected_agents(state, registry)

    def debate_judge_node(state: DebateState) -> DebateState:
        if "debate_judge" in state.get("required_agents", []):
            state.setdefault("agent_results", {})["debate_judge"] = run_agent(
                state, "debate_judge", registry.get("debate_judge")
            )
        return state

    def finalize_node(state: DebateState) -> DebateState:
        judge_results = state.get("agent_results", {}).get("debate_judge", [])
        judge_status = judge_results[0].get("status") if judge_results else "not_run"
        state["final_output"] = {
            "status": "completed" if judge_status == "completed" else "pending",
            "judge_status": judge_status,
            "message": (
                "Debate evaluation completed."
                if judge_status == "completed"
                else "DDOE orchestration completed; a debate_judge handler is not yet available or did not complete."
            ),
        }
        return state

    workflow = StateGraph(DebateState)
    workflow.add_node("parse", parse_node)
    workflow.add_node("complexity", complexity_node)
    workflow.add_node("select_agents", selection_node)
    workflow.add_node("execute_agents", agent_execution_node)
    workflow.add_node("debate_judge", debate_judge_node)
    workflow.add_node("finalize", finalize_node)

    workflow.set_entry_point("parse")
    workflow.add_edge("parse", "complexity")
    workflow.add_edge("complexity", "select_agents")
    workflow.add_edge("select_agents", "execute_agents")
    workflow.add_edge("execute_agents", "debate_judge")
    workflow.add_edge("debate_judge", "finalize")
    workflow.add_edge("finalize", END)
    return workflow.compile()


def run_ddoe(
    raw_text: str,
    parser_fn: Parser | None = None,
    agent_registry: AgentRegistry | None = None,
) -> dict[str, Any]:
    """Run the compiled DDOE workflow and return its complete state."""
    if not raw_text or not raw_text.strip():
        raise ValueError("Argument text cannot be empty.")
    graph = build_ddoe_graph(parser_fn=parser_fn, agent_registry=agent_registry)
    return graph.invoke(
        {
            "raw_text": raw_text,
            "argument_graph": {},
            "complexity": {},
            "required_agents": [],
            "selection_log": {},
            "agent_results": {},
            "final_output": None,
            "errors": [],
        }
    )
