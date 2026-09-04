from typing import List

from .schemas import AgentSelectionDecision, ComplexityScore


def select_agents(complexity: ComplexityScore) -> List[str]:
    """
    Select agents using deterministic, explainable rules.

    Each decision is recorded so we can explain why an agent
    was selected or skipped.
    """

    agents = ["argument_parser"]
    decisions = []

    # argument_parser is always required
    decisions.append(
        AgentSelectionDecision(
            agent="argument_parser",
            selected=True,
            reason="Always required as the initial argument analysis agent.",
        )
    )

    factual_ratio = complexity.features["factual_ratio"]
    if factual_ratio > 0.3:
        agents.extend(["evidence_retrieval", "fact_checker"])

        decisions.append(
            AgentSelectionDecision(
                agent="evidence_retrieval",
                selected=True,
                reason="factual_ratio exceeded threshold.",
                feature="factual_ratio",
                value=factual_ratio,
                threshold=0.3,
            )
        )
        decisions.append(
            AgentSelectionDecision(
                agent="fact_checker",
                selected=True,
                reason="factual_ratio exceeded threshold.",
                feature="factual_ratio",
                value=factual_ratio,
                threshold=0.3,
            )
        )
    else:
        decisions.append(
            AgentSelectionDecision(
                agent="evidence_retrieval",
                selected=False,
                reason="factual_ratio did not exceed threshold.",
                feature="factual_ratio",
                value=factual_ratio,
                threshold=0.3,
            )
        )
        decisions.append(
            AgentSelectionDecision(
                agent="fact_checker",
                selected=False,
                reason="factual_ratio did not exceed threshold.",
                feature="factual_ratio",
                value=factual_ratio,
                threshold=0.3,
            )
        )

    if complexity.score > 0.5:
        agents.append("logical_analysis")

        decisions.append(
            AgentSelectionDecision(
                agent="logical_analysis",
                selected=True,
                reason="complexity score exceeded threshold.",
                feature="score",
                value=complexity.score,
                threshold=0.5,
            )
        )
    else:
        decisions.append(
            AgentSelectionDecision(
                agent="logical_analysis",
                selected=False,
                reason="complexity score did not exceed threshold.",
                feature="score",
                value=complexity.score,
                threshold=0.5,
            )
        )

    policy_presence = complexity.features["policy_presence"]
    if policy_presence > 0:
        agents.append("bias_detection")

        decisions.append(
            AgentSelectionDecision(
                agent="bias_detection",
                selected=True,
                reason="policy claim detected.",
                feature="policy_presence",
                value=policy_presence,
                threshold=0.0,
            )
        )
    else:
        decisions.append(
            AgentSelectionDecision(
                agent="bias_detection",
                selected=False,
                reason="no policy claim detected.",
                feature="policy_presence",
                value=policy_presence,
                threshold=0.0,
            )
        )

    # These agents are always required at the end of the workflow.
    agents.extend(["devil_advocate", "debate_judge"])

    decisions.append(
        AgentSelectionDecision(
            agent="devil_advocate",
            selected=True,
            reason="Always included to challenge the argument.",
        )
    )
    decisions.append(
        AgentSelectionDecision(
            agent="debate_judge",
            selected=True,
            reason="Always included to produce the final debate judgment.",
        )
    )

    complexity.required_agents = agents
    complexity.selection_decisions = decisions

    return agents
