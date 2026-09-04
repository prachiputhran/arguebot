from typing import List
from pydantic import BaseModel


class Claim(BaseModel):
    id: str
    text: str
    claim_type: str  # factual, value, or policy


class Premise(BaseModel):
    id: str
    text: str
    supports_claim_id: str


class ArgumentGraph(BaseModel):
    original_text: str
    claims: List[Claim]
    premises: List[Premise]
    conclusion: str
    assumptions: List[str]
    evidence_required: List[str]