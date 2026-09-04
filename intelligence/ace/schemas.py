from pydantic import BaseModel
from typing import List


class ConsensusResult(BaseModel):
    claim_id: str
    overall_verdict: str
    consensus_confidence: float
    agreements: List[str]
    conflicts: List[str]
    contributing_agents: List[str]