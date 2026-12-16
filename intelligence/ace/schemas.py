from pydantic import BaseModel, Field


class ConsensusResult(BaseModel):
    claim_id: str
    overall_verdict: str
    consensus_confidence: float = Field(ge=0.0, le=1.0)
    agreements: list[str] = Field(default_factory=list)
    conflicts: list[str] = Field(default_factory=list)
    contributing_agents: list[str] = Field(default_factory=list)