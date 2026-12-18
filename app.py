"""Local interactive Streamlit interface for ArgueBot.

Run with: streamlit run app.py
"""
from __future__ import annotations

import json
from typing import Any

import streamlit as st


st.set_page_config(
    page_title="ArgueBot | Debate Intelligence",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .block-container {max-width: 1180px; padding-top: 2.2rem; padding-bottom: 3rem;}
    [data-testid="stChatMessage"] {border: 1px solid rgba(128,128,128,.18); border-radius: 14px; padding: 1rem;}
    .hero {padding: 1.35rem 1.5rem; border: 1px solid rgba(128,128,128,.22);
           border-radius: 18px; margin-bottom: 1.2rem;
           background: linear-gradient(120deg, rgba(50,100,180,.12), rgba(30,160,130,.08));}
    .muted {color: #888; font-size: .92rem;}
    </style>
    """,
    unsafe_allow_html=True,
)

if "messages" not in st.session_state:
    st.session_state.messages = []


def _as_dict(value: Any) -> dict:
    return value if isinstance(value, dict) else {}


def _render_analysis(result: dict) -> None:
    """Render the actual DDOE result without hiding its raw structured output."""
    final = _as_dict(result.get("final_output"))
    graph = _as_dict(result.get("argument_graph"))
    claims = graph.get("claims", [])
    claim_text = {
        str(item.get("id")): item.get("text", "Claim")
        for item in claims if isinstance(item, dict)
    }

    status = final.get("status", "unknown")
    if status == "completed":
        st.success("Analysis completed")
    else:
        st.warning(final.get("message", f"Analysis status: {status}"))

    st.markdown("#### Overall analysis")
    st.write(final.get("message", "ArgueBot returned an analysis."))
    complexity = _as_dict(result.get("complexity"))
    if complexity:
        left, middle, right = st.columns(3)
        left.metric("Claims identified", len(claims))
        middle.metric("Complexity score", f"{complexity.get('score', 0):.2f}")
        right.metric("Specialist agents", len(result.get("required_agents", [])))

    assessments = final.get("claim_assessments", [])
    if assessments:
        st.markdown("#### Claim-by-claim verdicts")
        for index, assessment in enumerate(assessments, start=1):
            assessment = _as_dict(assessment)
            claim_id = str(assessment.get("claim_id", ""))
            title = claim_text.get(claim_id, f"Claim {index}")
            verdict = assessment.get("verdict") or assessment.get("overall_verdict") or "Assessment"
            with st.expander(f"{index}. {title} — {verdict}", expanded=True):
                c1, c2 = st.columns(2)
                confidence = assessment.get("confidence", assessment.get("confidence_score"))
                reliability = _as_dict(assessment.get("reliability"))
                if confidence is not None:
                    c1.metric("Confidence", f"{float(confidence):.0%}" if float(confidence) <= 1 else str(confidence))
                overall = reliability.get("overall_reliability", reliability.get("overall_score"))
                if overall is not None:
                    c2.metric("Overall reliability", f"{float(overall):.0%}" if float(overall) <= 1 else str(overall))
                explanation = assessment.get("explanation") or assessment.get("verdict_explanation")
                if explanation:
                    st.markdown("**Explanation**")
                    st.write(explanation)
                for key, value in assessment.items():
                    if key not in {"claim_id", "verdict", "overall_verdict", "confidence",
                                   "confidence_score", "reliability", "explanation",
                                   "verdict_explanation"}:
                        st.markdown(f"**{key.replace('_', ' ').title()}**")
                        if isinstance(value, (dict, list)):
                            st.json(value)
                        else:
                            st.write(value)
                if reliability:
                    st.markdown("**Reliability details**")
                    st.json(reliability)
    else:
        st.info("No completed claim assessments were returned. Check agent results below for details.")

    st.markdown("#### Agent activity")
    agent_results = _as_dict(result.get("agent_results"))
    if agent_results:
        for agent_name, outputs in agent_results.items():
            if not isinstance(outputs, list):
                outputs = [outputs]
            with st.expander(agent_name.replace("_", " ").title()):
                for output in outputs:
                    output = _as_dict(output)
                    st.caption(f"Status: {output.get('status', 'unknown')} · Claim: {output.get('claim_id', 'all')}")
                    for finding in output.get("findings", []):
                        st.write(f"• {finding}")
                    for issue in output.get("issues", []):
                        st.warning(issue)
                    evidence = output.get("evidence", [])
                    if evidence:
                        st.markdown("**Evidence and sources**")
                        for item in evidence:
                            item = _as_dict(item)
                            st.write(item.get("title") or item.get("source_name") or "Source")
                            if item.get("evidence_text"):
                                st.write(item["evidence_text"])
                            if item.get("url"):
                                st.markdown(f"[Open source]({item['url']})")
    else:
        st.info("No agent output was returned.")

    with st.expander("View complete technical result (JSON)"):
        st.json(result)


st.markdown(
    """
    <div class="hero">
      <h1 style="margin:0">⚖️ ArgueBot</h1>
      <p style="font-size:1.08rem;margin:.45rem 0 0">
        Evidence-aware argument analysis and debate intelligence
      </p>
      <p class="muted" style="margin:.35rem 0 0">
        Enter a claim or argument. ArgueBot will parse it, retrieve evidence,
        challenge its reasoning and prepare a claim-wise assessment.
      </p>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.markdown("### ArgueBot")
    st.caption("Local interactive demo")
    st.markdown("**Analysis pipeline**")
    st.write("1. Argument parsing")
    st.write("2. Evidence retrieval")
    st.write("3. Fact checking")
    st.write("4. Logical and bias analysis")
    st.write("5. Devil's Advocate")
    st.write("6. Debate Judge and final assessment")
    st.divider()
    st.caption("The first analysis may take longer while the evidence embedding model loads.")
    if st.button("Clear conversation", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

if not st.session_state.messages:
    st.markdown("### Start a debate")
    st.write("Try one of these example arguments:")
    examples = [
        "Social media has a negative impact on students.",
        "AI-powered adaptive learning systems improve student performance.",
        "Remote work increases employee productivity.",
    ]
    cols = st.columns(len(examples))
    for col, example in zip(cols, examples):
        with col:
            if st.button(example, use_container_width=True):
                st.session_state.pending_prompt = example
                st.rerun()

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        if message["role"] == "user":
            st.write(message["content"])
        elif "error" in message:
            st.error(message["error"])
        else:
            _render_analysis(message["result"])

prompt = st.chat_input("Enter an argument to analyse…")
if not prompt and st.session_state.get("pending_prompt"):
    prompt = st.session_state.pop("pending_prompt")

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.write(prompt)

    with st.chat_message("assistant"):
        try:
            with st.spinner("ArgueBot is analysing your argument. Evidence search and the first model load can take a little time…"):
                from orchestration.ddoe.graph import run_ddoe
                analysis_result = run_ddoe(prompt)
            st.session_state.messages.append({"role": "assistant", "result": analysis_result})
            _render_analysis(analysis_result)
        except Exception as exc:
            error_message = f"{type(exc).__name__}: {exc}"
            st.session_state.messages.append({"role": "assistant", "error": error_message})
            st.error("ArgueBot could not complete this analysis.")
            st.exception(exc)
