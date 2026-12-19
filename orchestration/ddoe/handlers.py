"""Default adapters that connect specialist modules to the DDOE contract.

External clients and heavyweight retrieval models are initialized lazily so the
CLI, unit tests, and non-factual debates can run without API credentials.
"""
from __future__ import annotations

import logging
from typing import Any

from orchestration.ddoe.schemas import AgentOutput, DebateState

logger = logging.getLogger(__name__)


def _claims(state: DebateState) -> list[dict[str, Any]]:
    graph = state.get("argument_graph", {})
    return [item for item in graph.get("claims", []) if isinstance(item, dict)]


def _evidence_for_claim(state: DebateState, claim_id: str) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    for output in state.get("agent_results", {}).get("evidence_retrieval", []):
        if output.get("status") != "completed":
            continue
        if output.get("claim_id") not in (None, claim_id):
            continue
        if output.get("claim_ids") and claim_id not in output["claim_ids"]:
            continue
        for item in output.get("evidence", []):
            if item.get("claim_id") in (None, claim_id):
                found.append({**item, "claim_id": claim_id})
    return found


def _fallback_search_query(claim_text: str) -> str:
    """Build a shorter keyword query when a full-sentence search finds nothing."""
    import re

    stop_words = {
        "a", "an", "and", "are", "as", "at", "by", "for", "from",
        "in", "into", "is", "it", "of", "on", "or", "that", "the",
        "their", "this", "to", "was", "were", "with", "would",
    }
    tokens = re.findall(r"[A-Za-z0-9][A-Za-z0-9'-]*", claim_text)
    keywords = [
        token for token in tokens
        if token.lower() not in stop_words and (len(token) > 2 or token.lower() == "ai")
    ]
    return " ".join(keywords[:10])


def _research_search_query(claim_text: str) -> str:
    """Build a research-oriented query as a final retrieval fallback."""
    keywords = _fallback_search_query(claim_text)
    return f"{keywords} research study evidence".strip() if keywords else ""


def _evidence_retrieval_handler(state: DebateState):
    from agents.evidence_intelligence.evidence_ingestion import EvidenceIngestion

    logger.info("Evidence retrieval: initializing Tavily and loading the embedding model. "
                "The first model load may take a few minutes.")
    ingestion = EvidenceIngestion()
    logger.info("Evidence retrieval services are ready.")
    outputs = []
    for claim in _claims(state):
        if str(claim.get("claim_type", "")).lower() != "factual":
            continue
        claim_id = str(claim["id"])
        claim_text = str(claim.get("text", "")).strip()
        if not claim_text:
            continue
        logger.info("Searching and retrieving evidence for claim %s.", claim_id)
        ingestion.ingest_from_web(
            claim_text, max_results=5, claim_id=claim_id
        )
        evidence = ingestion.retriever.retrieve_evidence(
            claim=claim_text, top_k=5, claim_id=claim_id
        )

        # A full natural-language claim can be a poor web-search query.
        # Retry once with its main content words, without mixing evidence
        # collected for other claims in the persistent vector database.
        fallback_query = _fallback_search_query(claim_text)
        fallback_attempted = False
        if not evidence and fallback_query and fallback_query.lower() != claim_text.lower():
            fallback_attempted = True
            logger.info(
                "No evidence found for %s; retrying with a concise keyword query.",
                claim_id,
            )
            ingestion.ingest_from_web(
                fallback_query, max_results=5, claim_id=claim_id
            )
            evidence = ingestion.retriever.retrieve_evidence(
                claim=fallback_query, top_k=5, claim_id=claim_id
            )

        research_query = _research_search_query(claim_text)
        research_fallback_attempted = False
        if not evidence and research_query and research_query.lower() != fallback_query.lower():
            research_fallback_attempted = True
            logger.info(
                "No evidence found for %s after keyword search; retrying with a research-focused query.",
                claim_id,
            )
            ingestion.ingest_from_web(
                research_query, max_results=5, claim_id=claim_id
            )
            evidence = ingestion.retriever.retrieve_evidence(
                claim=research_query, top_k=5, claim_id=claim_id
            )

        logger.info("Retrieved %d evidence item(s) for claim %s.", len(evidence), claim_id)
        outputs.append(AgentOutput(
            agent="evidence_retrieval",
            claim_id=claim_id,
            claim_ids=[claim_id],
            findings=[f"Retrieved {len(evidence)} evidence item(s)." if evidence
                      else "No relevant evidence was retrieved after the original and fallback searches."],
            confidence=0.75 if evidence else 0.0,
            evidence=evidence,
            metadata={
                "search_attempts": 1 + int(fallback_attempted) + int(research_fallback_attempted),
                "fallback_query_used": fallback_attempted,
                "research_fallback_query_used": research_fallback_attempted,
            },
        ))
    return outputs


def _fact_checker_handler(state: DebateState):
    from agents.fact_checker.fact_checker import check_claim, to_agent_output
    from agents.fact_checker.schemas import Evidence, FactCheckInput

    outputs = []
    for claim in _claims(state):
        if str(claim.get("claim_type", "")).lower() != "factual":
            continue
        claim_id = str(claim["id"])
        logger.info("Fact-checking claim %s with OpenAI.", claim_id)
        evidence_data = _evidence_for_claim(state, claim_id)
        evidence = [Evidence.model_validate(item) for item in evidence_data]
        request = FactCheckInput(
            claim_id=claim_id,
            claim_text=str(claim.get("text", "")),
            evidence=evidence,
        )
        try:
            result = check_claim(request)
            outputs.append(to_agent_output(result, evidence))
        except Exception as exc:
            outputs.append(AgentOutput(
                agent="fact_checker",
                status="failed",
                claim_id=claim_id,
                claim_ids=[claim_id],
                issues=[f"{type(exc).__name__}: {exc}"],
                evidence=evidence_data,
            ))
    return outputs


def _logical_analysis_handler(state: DebateState):
    outputs = []
    premises = state.get("argument_graph", {}).get("premises", [])
    premise_count = len(premises)
    for claim in _claims(state):
        text = str(claim.get("text", ""))
        lowered = text.lower()
        findings = []
        if any(term in lowered for term in ("always", "never", "everyone", "nobody", "all people")):
            findings.append("The claim uses absolute or broad language; check whether counterexamples exist.")
        if any(term in lowered for term in ("therefore", "thus", "consequently")) and premise_count == 0:
            findings.append("A conclusion indicator appears, but the parsed argument contains no explicit premises.")
        if " because " in f" {lowered} " and premise_count == 0:
            findings.append("The claim makes a causal or explanatory assertion without an explicit parsed premise.")
        outputs.append(AgentOutput(
            agent="logical_analysis",
            claim_id=str(claim.get("id")),
            claim_ids=[str(claim.get("id"))],
            findings=findings,
            confidence=0.55 if findings else 0.65,
            issues=[],
        ))
    return outputs


def _bias_detection_handler(state: DebateState):
    loaded_terms = ("obviously", "clearly", "everyone knows", "only solution",
                    "must", "always", "never", "so-called")
    outputs = []
    for claim in _claims(state):
        text = str(claim.get("text", ""))
        matches = [term for term in loaded_terms if term in text.lower()]
        findings = (
            [f"Potentially loaded or absolute wording detected: {', '.join(matches)}."]
            if matches else []
        )
        outputs.append(AgentOutput(
            agent="bias_detection",
            claim_id=str(claim.get("id")),
            claim_ids=[str(claim.get("id"))],
            findings=findings,
            confidence=0.55 if findings else 0.65,
        ))
    return outputs


def _devil_advocate_handler(state: DebateState):
    from orchestration.ddoe.devil_advocate import analyze_claim

    return [analyze_claim(claim, state) for claim in _claims(state)]


def _debate_judge_handler(state: DebateState):
    from intelligence.ace.consensus import build_consensus
    from intelligence.rre.reliability import compute_reliability
    from intelligence.explainability.generator import generate_final_output

    agent_results = state.get("agent_results", {})
    outputs = []
    for claim in _claims(state):
        claim_id = str(claim.get("id"))
        consensus = build_consensus(claim_id, agent_results)

        relevant_outputs = {}
        citations = []
        fact_check_result = None
        logic_output = None
        for agent_name, items in agent_results.items():
            matching = []
            for item in items if isinstance(items, list) else [items]:
                item_claim_id = item.get("claim_id")
                item_claim_ids = item.get("claim_ids", []) or []
                if item_claim_id and item_claim_id != claim_id:
                    continue
                if item_claim_ids and claim_id not in item_claim_ids:
                    continue
                matching.append(item)
                if agent_name == "fact_checker" and item.get("status") == "completed":
                    fact_check_result = item
                if agent_name == "logical_analysis" and item.get("status") == "completed":
                    logic_output = item
                if item.get("status") == "completed":
                    citations.extend(item.get("evidence", []))
            if matching:
                relevant_outputs[agent_name] = matching

        reliability = compute_reliability(
            claim_id=claim_id,
            citations=citations,
            fact_check_result=fact_check_result,
            logic_output=logic_output,
            agent_outputs=agent_results,
        )
        final = generate_final_output(
            claim_id=claim_id,
            consensus=consensus,
            reliability=reliability,
            agent_outputs=agent_results,
        )
        final_data = final.model_dump()
        outputs.append(AgentOutput(
            agent="debate_judge",
            claim_id=claim_id,
            claim_ids=[claim_id],
            findings=[f"Final verdict: {consensus.overall_verdict}."],
            confidence=consensus.consensus_confidence,
            verdict=consensus.overall_verdict,
            metadata={
                "consensus": consensus.model_dump(),
                "reliability": reliability.model_dump(),
                "final_output": final_data,
            },
        ))
    return outputs


def build_default_agent_registry() -> dict[str, Any]:
    """Return the standard DDOE handlers, with external services kept lazy."""
    return {
        "evidence_retrieval": _evidence_retrieval_handler,
        "fact_checker": _fact_checker_handler,
        "logical_analysis": _logical_analysis_handler,
        "bias_detection": _bias_detection_handler,
        "devil_advocate": _devil_advocate_handler,
        "debate_judge": _debate_judge_handler,
    }
