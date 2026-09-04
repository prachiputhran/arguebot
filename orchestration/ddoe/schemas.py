from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class AgentSelectionDecision(BaseModel):
    """Explain why an agent was selected or skipped."""

    agent: str
    selected: bool
    reason: str
    feature: str | None = None
    value: float | None = None
    threshold: float | None = None


class ComplexityScore(BaseModel):
    """Explainable complexity score for an argument."""

    score: float = Field(ge=0.0, le=1.0)
    features: Dict[str, float]
    required_agents: List[str] = Field(default_factory=list)
    selection_decisions: List[AgentSelectionDecision] = Field(
        default_factory=list
    )


class AgentOutput(BaseModel):
    """Standard output format shared by DDOE agents."""

    agent: str
    findings: List[str] = Field(default_factory=list)
    confidence: float = Field(ge=0.0, le=1.0)
    evidence: List[str] = Field(default_factory=list)
    issues: List[str] = Field(default_factory=list)


class DebateState(BaseModel):
    """Shared state passed through the DDOE workflow."""

    raw_text: str
    argument_graph: Optional[Dict[str, Any]] = None
    complexity: Optional[ComplexityScore] = None
    required_agents: List[str] = Field(default_factory=list)
    agent_results: Dict[str, Any] = Field(default_factory=dict)
    final_output: Optional[Dict[str, Any]] = None
