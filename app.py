"""Minimal futuristic localhost UI for the existing ArgueBot DDOE backend.

Start with: streamlit run app.py
"""
from __future__ import annotations

from typing import Any

import streamlit as st


st.set_page_config(
    page_title="ARGUEBOT",
    page_icon="⚖️",
    layout="centered",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Space+Grotesk:wght@400;500;600;700&display=swap');
    :root { color-scheme: dark; }
    html, body, [data-testid="stAppViewContainer"] {
        background:
          radial-gradient(ellipse at 50% 0%, rgba(32, 102, 154, .22), transparent 48%),
          radial-gradient(ellipse at 8% 42%, rgba(94, 48, 150, .12), transparent 34%),
          #070b13;
        color: #e9f2ff;
        font-family: 'Space Grotesk', sans-serif;
    }
    [data-testid="stHeader"], [data-testid="stToolbar"], footer { visibility: hidden; }
    .block-container { max-width: 900px; padding: 5.5rem 1.4rem 4rem; }
    .brand { text-align:center; margin-bottom: 2.7rem; }
    .brand-mark {
        display:inline-flex; align-items:center; justify-content:center;
        width:58px; height:58px; border-radius:18px; margin-bottom:1.1rem;
        border:1px solid rgba(92,205,255,.42);
        background:linear-gradient(145deg,rgba(25,160,210,.22),rgba(100,72,190,.2));
        box-shadow:0 0 42px rgba(34,177,231,.17), inset 0 0 22px rgba(83,177,255,.08);
        font-size:27px;
    }
    .brand h1 {
        font-size: clamp(2.5rem, 7vw, 4.2rem); font-weight:700;
        letter-spacing:.19em; margin:0; color:#f4f8ff;
        text-shadow:0 0 30px rgba(65,183,255,.22);
    }
    .brand p { color:#8fa8c5; font-size:.96rem; letter-spacing:.055em; margin-top:.8rem; }
    .eyebrow {
        color:#58cfff; font:500 .72rem 'DM Mono',monospace;
        letter-spacing:.19em; text-transform:uppercase; margin-bottom:.7rem;
    }
    [data-testid="stTextArea"] textarea {
        background:rgba(12,22,38,.88)!important; color:#edf6ff!important;
        border:1px solid rgba(92,170,220,.32)!important; border-radius:16px!important;
        padding:1.1rem!important; font-size:1.05rem!important; line-height:1.6!important;
        box-shadow:inset 0 0 28px rgba(39,113,166,.07);
    }
    [data-testid="stTextArea"] textarea:focus {
        border-color:#42c9ff!important; box-shadow:0 0 0 1px #42c9ff,0 0 28px rgba(42,183,255,.12)!important;
    }
    .stButton button {
        width:100%; border:1px solid rgba(78,205,255,.65)!important; border-radius:13px!important;
        background:linear-gradient(100deg,#087cae,#5140a5)!important;
        color:white!important; font-weight:700!important; letter-spacing:.12em!important;
        min-height:3.2rem; box-shadow:0 8px 32px rgba(24,129,194,.2);
        transition:all .2s ease;
    }
    .stButton button:hover { border-color:#a0edff!important; box-shadow:0 0 28px rgba(45,194,255,.3); transform:translateY(-1px); }
    [data-testid="stAlert"] { border-radius:13px; }
    .result-heading { color:#66d7ff; font:500 .75rem 'DM Mono',monospace; letter-spacing:.16em; text-transform:uppercase; }
    div[data-testid="stExpander"] { border:1px solid rgba(92,170,220,.2); border-radius:12px; background:rgba(11,20,34,.72); }
    .stMarkdown, .stMetric { color:#e9f2ff; }
    hr { border-color:rgba(105,159,199,.18); }
    </style>
    """,
    unsafe_allow_html=True,
)


def as_dict(value: Any) -> dict:
    return value if isinstance(value, dict) else {}


def render_result(result: dict) -> None:
    final = as_dict(result.get("final_output"))
    graph = as_dict(result.get("argument_graph"))
    claims = graph.get("claims", [])
    claim_names = {
        str(c.get("id")): c.get("text", "Claim")
        for c in claims if isinstance(c, dict)
    }

    st.markdown('<div class="result-heading">Analysis output</div>', unsafe_allow_html=True)
    status = final.get("status", "unknown")
    if status == "completed":
        st.success("ARGUMENT ANALYSIS COMPLETE")
    elif status == "pending":
        st.warning(final.get("message", "Analysis ran, but the final judge assessment is incomplete."))
    else:
        st.info(final.get("message", f"Analysis status: {status}"))

    if final.get("message"):
        st.write(final["message"])

    assessments = final.get("claim_assessments", [])
    if assessments:
        st.markdown("### Claim assessments")
        for i, item in enumerate(assessments, 1):
            item = as_dict(item)
            cid = str(item.get("claim_id", ""))
            claim = claim_names.get(cid, f"Claim {i}")
            verdict = item.get("verdict") or item.get("overall_verdict") or "Assessment"
            with st.expander(f"{claim}  ·  {verdict}", expanded=True):
                confidence = item.get("confidence_score", item.get("confidence"))
                if confidence is not None:
                    try:
                        n = float(confidence)
                        st.metric("Confidence", f"{n:.0%}" if 0 <= n <= 1 else str(confidence))
                    except (TypeError, ValueError):
                        st.metric("Confidence", str(confidence))
                explanation = item.get("verdict_explanation") or item.get("explanation")
                if explanation:
                    st.write(explanation)
                reliability = item.get("reliability")
                if reliability:
                    st.markdown("**Source and evidence reliability**")
                    st.json(reliability)
                other = {
                    k: v for k, v in item.items()
                    if k not in {"claim_id", "verdict", "overall_verdict", "confidence",
                                 "confidence_score", "explanation", "verdict_explanation",
                                 "reliability"}
                }
                if other:
                    st.json(other)
    else:
        st.info("The workflow returned no final claim assessments. See agent diagnostics below.")

    agents = as_dict(result.get("agent_results"))
    if agents:
        with st.expander("Agent findings and evidence"):
            for name, outputs in agents.items():
                st.markdown(f"**{name.replace('_', ' ').title()}**")
                if not isinstance(outputs, list):
                    outputs = [outputs]
                for output in outputs:
                    output = as_dict(output)
                    for finding in output.get("findings", []):
                        st.write(f"• {finding}")
                    for issue in output.get("issues", []):
                        st.warning(issue)
                    for evidence in output.get("evidence", []):
                        evidence = as_dict(evidence)
                        st.write(evidence.get("title") or evidence.get("source_name") or "Evidence source")
                        if evidence.get("evidence_text"):
                            st.caption(evidence["evidence_text"])
                        if evidence.get("url"):
                            st.markdown(f"[View source]({evidence['url']})")
    with st.expander("Technical details"):
        st.json(result)


st.markdown(
    """
    <div class="brand">
      <div class="brand-mark">⚖</div>
      <h1>ARGUEBOT</h1>
      <p>INTELLIGENT ARGUMENT ANALYSIS&nbsp; / &nbsp;EVIDENCE-DRIVEN REASONING</p>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown('<div class="eyebrow">01 / Enter your argument</div>', unsafe_allow_html=True)
with st.form("argument_form", clear_on_submit=False):
    argument = st.text_area(
        "Enter argument",
        placeholder="Type your argument here…",
        height=150,
        label_visibility="collapsed",
    )
    submitted = st.form_submit_button("ANALYSE ARGUMENT  →", use_container_width=True)

if "last_result" not in st.session_state:
    st.session_state.last_result = None
if "last_argument" not in st.session_state:
    st.session_state.last_argument = None

if submitted:
    if not argument.strip():
        st.warning("Please enter an argument first.")
    else:
        try:
            with st.spinner("Analysing your argument · retrieving evidence · evaluating reasoning…"):
                from orchestration.ddoe.graph import run_ddoe
                result = run_ddoe(argument.strip())
            st.session_state.last_result = result
            st.session_state.last_argument = argument.strip()
        except Exception as exc:
            message = str(exc)
            lowered = message.lower()
            quota_exhausted = (
                "resource_exhausted" in lowered
                or "quota exceeded" in lowered
                or "requests per day" in lowered
                or "free_tier_requests" in lowered
            )
            st.divider()
            if quota_exhausted:
                st.error("Gemini's daily API quota has been reached. ArgueBot is running, but Gemini cannot accept more analysis requests until the quota resets or your Google AI Studio project has a higher quota.")
                st.markdown(
                    "Check your [Gemini API usage](https://aistudio.google.com/rate-limit) "
                    "and [rate-limit documentation](https://ai.google.dev/gemini-api/docs/rate-limits)."
                )
                st.info("Your previous successful analysis, if any, is kept below. No API key or full traceback is displayed.")
            else:
                st.error("ArgueBot could not complete this analysis because a service or configuration error occurred.")
                st.caption(f"Details: {type(exc).__name__}: {message[:500]}")

if st.session_state.last_result is not None:
    st.divider()
    if st.session_state.last_argument:
        st.caption(f"Last successful analysis · {st.session_state.last_argument}")
    render_result(st.session_state.last_result)
