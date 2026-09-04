from pydantic import BaseModel
from typing import List


class FinalOutput(BaseModel):
    argument_score: int
    evidence_quality: int
    logical_consistency: int
    reliability: int
    verdict: str
    strengths: List[str]
    weaknesses: List[str]
    detected_fallacies: List[str]
    conflicts_resolved: List[str]
    citations: List[str]