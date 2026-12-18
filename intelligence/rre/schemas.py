
from pydantic import BaseModel, Field


class ReliabilityScore(BaseModel):
    claim_id: str

    source_reliability: float = Field(ge=0.0, le=1.0)
    evidence_quality: float = Field(ge=0.0, le=1.0)
    logical_reliability: float = Field(ge=0.0, le=1.0)
    consistency_score: float = Field(ge=0.0, le=1.0)
    overall_reliability: float = Field(ge=0.0, le=1.0)
