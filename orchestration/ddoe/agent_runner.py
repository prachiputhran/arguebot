"""Agent execution adapter and output normalization helpers.

Concrete agent implementations are supplied through an injected registry. This
keeps DDOE independent from teammates' modules while making missing integrations
explicit instead of pretending that placeholder agents ran successfully.
"""

from collections.abc import Callable
from typing import Any

from orchestration.ddoe.schemas import AgentOutput, DebateState

AgentHandler = Callable[[DebateState], Any]
AgentRegistry = dict[str, AgentHandler]


def _claim_ids(state: DebateState) -> list[str]:
    graph = state.get("argument_graph", {})
    return [
        str(claim["id"])
        for claim in graph.get("claims", [])
        if isinstance(claim, dict) and claim.get("id") is not None
    ]


def _normalize_one(agent_name: str, raw: Any, claim_ids: list[str]) -> AgentOutput:
    if isinstance(raw, AgentOutput):
        data = raw.model_dump()
    elif isinstance(raw, dict):
        data = dict(raw)
    else:
        data = {"findings": [str(raw)] if raw is not None else []}

    data.setdefault("agent", agent_name)
    data.setdefault("status", "completed")
    data.setdefault("findings", [])
    data.setdefault("confidence", 0.0)
    data.setdefault("evidence", [])
    data.setdefault("issues", [])
    data.setdefault("metadata", {})

    if not data.get("claim_id") and not data.get("claim_ids"):
        data["claim_ids"] = claim_ids
    return AgentOutput.model_validate(data)


def run_agent(state: DebateState, agent_name: str, handler: AgentHandler | None) -> list[dict[str, Any]]:
    """Run one registered agent and return normalized result dictionaries."""
    claim_ids = _claim_ids(state)
    if handler is None:
        output = AgentOutput(
            agent=agent_name,
            status="not_configured",
            issues=[f"No handler is registered for '{agent_name}'."],
            claim_ids=claim_ids,
        )
        return [output.model_dump()]

    try:
        raw_result = handler(state)
        raw_items = raw_result if isinstance(raw_result, list) else [raw_result]
        outputs = [_normalize_one(agent_name, item, claim_ids) for item in raw_items]
        return [output.model_dump() for output in outputs]
    except Exception as exc:  # preserve pipeline observability; do not hide the failure
        output = AgentOutput(
            agent=agent_name,
            status="failed",
            issues=[f"{type(exc).__name__}: {exc}"],
            claim_ids=claim_ids,
        )
        return [output.model_dump()]


def execute_selected_agents(state: DebateState, registry: AgentRegistry) -> DebateState:
    """Execute selected non-parser/non-judge agents in deterministic order."""
    results = state.setdefault("agent_results", {})
    for agent_name in state.get("required_agents", []):
        if agent_name in {"argument_parser", "debate_judge"}:
            continue
        results[agent_name] = run_agent(state, agent_name, registry.get(agent_name))
    return state
