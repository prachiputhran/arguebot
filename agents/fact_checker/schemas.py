from typing import List, Optional, Literal
from pydantic import BaseModel, Field, field_validator


class Evidence(BaseModel):
    evidence_id: str
    claim_id: Optional[str] = None
    evidence_text: str
    source_type: str
    source_name: str
    url: Optional[str] = None
    title: Optional[str] = None
    publication_year: Optional[int] = None
    retrieval_distance: Optional[float] = None
    relevance_score: Optional[float] = None


class FactCheckInput(BaseModel):
    claim_id: str
    claim_text: str
    evidence: List[Evidence]


class FactCheckResult(BaseModel):
    claim_id: str
    verdict: Literal[
        "Supported",
        "Partially Supported",
        "Contradicted",
        "Insufficient Evidence"
    ]
    confidence_score: float = Field(ge=0.0, le=1.0)
    supporting_evidence: List[str] = Field(default_factory=list)
    contradicting_evidence: List[str] = Field(default_factory=list)
    explanation: str

    @field_validator("claim_id", "explanation")
    @classmethod
    def validate_non_empty(cls, value):
        if not value.strip():
            raise ValueError("Field cannot be empty.")
        return value
