"""Dynamic LangGraph workflow for the Debate Orchestration Engine."""
import logging
from typing import Any, Callable

from langgraph.graph import END, START, StateGraph

from orchestration.ddoe.agent_runner import AgentRegistry, run_agent
from orchestration.ddoe.complexity import compute_complexity
from orchestration.ddoe.schemas import AgentOutput, DebateState
from orchestration.ddoe.selector import select_agents
from orchestration.ddoe.handlers import build_default_agent_registry

logger = logging.getLogger(__name__)

Parser = Callable[[str], Any]
AGENT_NAMES = [
    "argument_parser",
    "evidence_retrieval",
    "fact_checker",
    "logical_analysis",
    "bias_detection",
    "devil_advocate",
    "debate_judge",
]


def _default_parser(text: str) -> Any:
    # Import lazily so importing DDOE does not require GEMINI_API_KEY.
    from agents.argument_parser.parser import parse_argument
    return parse_argument(text)


def _claim_ids(argument_graph: dict[str, Any]) -> list[str]:
    return [
        str(claim["id"])
        for claim in argument_graph.get("claims", [])
        if isinstance(claim, dict) and claim.get("id") is not None
    ]


def build_ddoe_graph(
    parser_fn: Parser | None = None,
    agent_registry: AgentRegistry | None = None,
):
    """Build DDOE with conditional routing through only the selected agents."""
    parse = parser_fn or _default_parser
    registry = agent_registry if agent_registry is not None else build_default_agent_registry()

    def parse_node(state: DebateState) -> dict[str, Any]:
        logger.info("Step 1/4: parsing the argument...")
        parsed = parse(state["raw_text"])
        argument_graph = parsed.model_dump() if hasattr(parsed, "model_dump") else parsed
        if not isinstance(argument_graph, dict):
            raise TypeError("The argument parser must return an ArgumentGraph or dictionary")
        parser_output = AgentOutput(
            agent="argument_parser",
            findings=[
                f"Parsed {len(argument_graph.get('claims', []))} claims and "
                f"{len(argument_graph.get('premises', []))} premises."
            ],
            confidence=1.0,
            claim_ids=_claim_ids(argument_graph),
            metadata={"conclusion": argument_graph.get("conclusion", "")},
        )
        logger.info(
            "Argument parsed: %d claim(s), %d premise(s).",
            len(argument_graph.get("claims", [])),
            len(argument_graph.get("premises", [])),
        )
        return {
            "argument_graph": argument_graph,
            "agent_results": {"argument_parser": [parser_output.model_dump()]},
            "errors": [],
        }

    def complexity_node(state: DebateState) -> dict[str, Any]:
        logger.info("Step 2/4: assessing argument complexity...")
        return {"complexity": compute_complexity(state["argument_graph"]).model_dump()}

    def selection_node(state: DebateState) -> dict[str, Any]:
        from orchestration.ddoe.schemas import ComplexityScore
        complexity = ComplexityScore.model_validate(state["complexity"])
        required = select_agents(complexity)
        logger.info("Step 3/4: selected agents: %s", ", ".join(required))
        return {
            "complexity": complexity.model_dump(),
            "required_agents": required,
            "selection_log": complexity.selection_reasons,
        }

    def make_agent_node(agent_name: str):
        def execute(state: DebateState) -> dict[str, Any]:
            logger.info("Running agent: %s", agent_name)
            outputs = run_agent(state, agent_name, registry.get(agent_name))
            results = dict(state.get("agent_results", {}))
            results[agent_name] = outputs
            logger.info("Finished agent: %s", agent_name)
            return {"agent_results": results}
        return execute

    def route_to_first_agent(state: DebateState) -> str:
        for name in state.get("required_agents", []):
            if name != "argument_parser":
                return name
        return "finalize"

    def route_to_next_agent(state: DebateState) -> str:
        results = state.get("agent_results", {})
        for name in state.get("required_agents", []):
            if name != "argument_parser" and name not in results:
                return name
        return "finalize"

    def finalize_node(state: DebateState) -> dict[str, Any]:
        logger.info("Step 4/4: assembling final claim assessments...")
        judge_results = state.get("agent_results", {}).get("debate_judge", [])
        completed = [item for item in judge_results if item.get("status") == "completed"]
        assessments = []
        for item in completed:
            final_output = item.get("metadata", {}).get("final_output")
            if final_output:
                assessment = dict(final_output)
                assessment["claim_id"] = item.get("claim_id")
                assessments.append(assessment)
        all_judges_completed = bool(judge_results) and len(completed) == len(judge_results)
        return {
            "final_output": {
                "status": "completed" if all_judges_completed else "pending",
                "judge_status": "completed" if all_judges_completed else (
                    judge_results[0].get("status") if judge_results else "not_run"
                ),
                "claim_assessments": assessments,
                "message": (
                    "Debate evaluation completed for the parsed claims."
                    if all_judges_completed
                    else "DDOE ran, but one or more claim assessments could not be completed."
                ),
            }
        }

    workflow = StateGraph(DebateState)
    workflow.add_node("parse", parse_node)
    workflow.add_node("complexity", complexity_node)
    workflow.add_node("select_agents", selection_node)
    workflow.add_node("finalize", finalize_node)
    for name in AGENT_NAMES:
        if name != "argument_parser":
            workflow.add_node(name, make_agent_node(name))

    workflow.add_edge(START, "parse")
    workflow.add_edge("parse", "complexity")
    workflow.add_edge("complexity", "select_agents")
    destinations = {name: name for name in AGENT_NAMES if name != "argument_parser"}
    destinations["finalize"] = "finalize"
    workflow.add_conditional_edges("select_agents", route_to_first_agent, destinations)
    for name in AGENT_NAMES:
        if name != "argument_parser":
            workflow.add_conditional_edges(name, route_to_next_agent, destinations)
    workflow.add_edge("finalize", END)
    return workflow.compile()


def run_ddoe(
    raw_text: str,
    parser_fn: Parser | None = None,
    agent_registry: AgentRegistry | None = None,
) -> dict[str, Any]:
    """Run DDOE and return the complete workflow state."""
    if not raw_text or not raw_text.strip():
        raise ValueError("Argument text cannot be empty.")
    graph = build_ddoe_graph(parser_fn=parser_fn, agent_registry=agent_registry)
    return graph.invoke({
        "raw_text": raw_text,
        "argument_graph": {},
        "complexity": {},
        "required_agents": [],
        "selection_log": {},
        "agent_results": {},
        "final_output": None,
        "errors": [],
    })
