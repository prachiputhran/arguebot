
from pydantic import BaseModel, Field


class FinalOutput(BaseModel):
    argument_score: int = Field(ge=0, le=100)
    evidence_quality: int = Field(ge=0, le=100)
    logical_consistency: int = Field(ge=0, le=100)
    reliability: int = Field(ge=0, le=100)

    verdict: str

    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    detected_fallacies: list[str] = Field(default_factory=list)

    # Fact Checker's explanation for the claim.
    fact_check_explanations: list[str] = Field(default_factory=list)

    # Evidence IDs supplied by the Fact Checker.
    supporting_evidence_ids: list[str] = Field(default_factory=list)
    contradicting_evidence_ids: list[str] = Field(default_factory=list)

    # Reports conflicts without claiming they have been resolved.
    conflicts_resolved: list[str] = Field(default_factory=list)

    citations: list[str] = Field(default_factory=list)

    improvement_suggestions: list[str] = Field(default_factory=list)
    score_explanation: list[str] = Field(default_factory=list)
