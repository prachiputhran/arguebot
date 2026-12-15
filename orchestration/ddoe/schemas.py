"""Shared, versionable data contracts for DDOE and downstream modules."""

from typing import Any, Literal, Optional, TypedDict

from pydantic import BaseModel, Field


class ComplexityScore(BaseModel):
    """Explainable, normalized complexity score for an ArgumentGraph."""

    score: float = Field(ge=0.0, le=1.0)
    features: dict[str, float] = Field(default_factory=dict)
    weights: dict[str, float] = Field(default_factory=dict)
    required_agents: list[str] = Field(default_factory=list)
    selection_reasons: dict[str, str] = Field(default_factory=dict)


class AgentOutput(BaseModel):
    """Common result envelope returned by every DDOE agent.

    `claim_id` is used when a result concerns one claim. `claim_ids` is used
    when a result covers multiple claims. Global findings may leave both empty.
    """

    agent: str
    status: Literal["completed", "not_configured", "failed", "skipped"] = "completed"
    findings: list[str] = Field(default_factory=list)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    evidence: list[str] = Field(default_factory=list)
    issues: list[str] = Field(default_factory=list)
    claim_id: Optional[str] = None
    claim_ids: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class DebateState(TypedDict, total=False):
    """State passed between LangGraph nodes."""

    raw_text: str
    argument_graph: dict[str, Any]
    complexity: dict[str, Any]
    required_agents: list[str]
    selection_log: dict[str, str]
    agent_results: dict[str, list[dict[str, Any]]]
    final_output: Optional[dict[str, Any]]
    errors: list[str]


class DebateResult(BaseModel):
    """Stable DDOE output contract for Person 3 (ACE/RRE/Explainability)."""

    argument_graph: dict[str, Any]
    complexity: ComplexityScore
    required_agents: list[str]
    selection_log: dict[str, str] = Field(default_factory=dict)
    agent_results: dict[str, list[AgentOutput]] = Field(default_factory=dict)
    final_output: Optional[dict[str, Any]] = None
    errors: list[str] = Field(default_factory=list)
