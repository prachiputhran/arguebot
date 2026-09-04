from pydantic import BaseModel


class ReliabilityScore(BaseModel):
    claim_id: str
    source_reliability: float
    evidence_quality: float
    logical_reliability: float
    consistency_score: float
    overall_reliability: float