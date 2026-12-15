"""Agent execution adapter and output normalization helpers."""
from collections.abc import Callable
from typing import Any
from orchestration.ddoe.schemas import AgentOutput, DebateState

AgentHandler = Callable[[DebateState], Any]
AgentRegistry = dict[str, AgentHandler]

def _claim_ids(state: DebateState) -> list[str]:
    graph = state.get("argument_graph", {})
    return [str(c["id"]) for c in graph.get("claims", []) if isinstance(c, dict) and c.get("id") is not None]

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
    claim_ids = _claim_ids(state)
    if handler is None:
        return [AgentOutput(agent=agent_name, status="not_configured", issues=[f"No handler is registered for '{agent_name}'."], claim_ids=claim_ids).model_dump()]
    try:
        raw = handler(state)
        items = raw if isinstance(raw, list) else [raw]
        return [_normalize_one(agent_name, item, claim_ids).model_dump() for item in items]
    except Exception as exc:
        return [AgentOutput(agent=agent_name, status="failed", issues=[f"{type(exc).__name__}: {exc}"], claim_ids=claim_ids).model_dump()]

def execute_selected_agents(state: DebateState, registry: AgentRegistry) -> DebateState:
    results = state.setdefault("agent_results", {})
    for name in state.get("required_agents", []):
        if name not in {"argument_parser", "debate_judge"}:
            results[name] = run_agent(state, name, registry.get(name))
    return state
