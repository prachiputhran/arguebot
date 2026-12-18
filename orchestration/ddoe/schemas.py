"""Shared, versionable data contracts for DDOE and downstream modules."""
from typing import Any, Literal, Optional, TypedDict

from pydantic import BaseModel, ConfigDict, Field


class EvidenceItem(BaseModel):
    """Common evidence record shared by retrieval, evaluation, and explanation modules."""

    model_config = ConfigDict(extra="forbid")

    evidence_id: Optional[str] = None
    claim_id: Optional[str] = None
    evidence_text: Optional[str] = None
    source_type: Optional[str] = None
    source_name: Optional[str] = None
    url: Optional[str] = None
    title: Optional[str] = None
    publication_year: Optional[int] = None
    retrieval_distance: Optional[float] = None
    relevance_score: Optional[float] = None


class ComplexityScore(BaseModel):
    score: float = Field(ge=0.0, le=1.0)
    features: dict[str, float] = Field(default_factory=dict)
    weights: dict[str, float] = Field(default_factory=dict)
    required_agents: list[str] = Field(default_factory=list)
    selection_reasons: dict[str, str] = Field(default_factory=dict)


class AgentOutput(BaseModel):
    agent: str
    status: Literal["completed", "not_configured", "failed", "skipped"] = "completed"
    findings: list[str] = Field(default_factory=list)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    verdict: Optional[
        Literal["VERIFIED", "PARTIALLY_SUPPORTED", "UNSUPPORTED", "CONTRADICTED"]
    ] = None
    evidence: list[EvidenceItem] = Field(default_factory=list)
    issues: list[str] = Field(default_factory=list)
    claim_id: Optional[str] = None
    claim_ids: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class DebateState(TypedDict, total=False):
    raw_text: str
    argument_graph: dict[str, Any]
    complexity: dict[str, Any]
    required_agents: list[str]
    selection_log: dict[str, str]
    agent_results: dict[str, list[dict[str, Any]]]
    final_output: Optional[dict[str, Any]]
    errors: list[str]


class DebateResult(BaseModel):
    argument_graph: dict[str, Any]
    complexity: ComplexityScore
    required_agents: list[str]
    selection_log: dict[str, str] = Field(default_factory=dict)
    agent_results: dict[str, list[AgentOutput]] = Field(default_factory=dict)
    final_output: Optional[dict[str, Any]] = None
    errors: list[str] = Field(default_factory=list)
