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
    """Render a structured debate report: problem, PRO/CON, analysis, result."""
    final = as_dict(result.get("final_output"))
    graph = as_dict(result.get("argument_graph"))
    claims = [as_dict(item) for item in graph.get("claims", [])]
    premises = [as_dict(item) for item in graph.get("premises", [])]
    agents = as_dict(result.get("agent_results"))

    def agent_items(name: str) -> list[dict]:
        raw = agents.get(name, [])
        if not isinstance(raw, list):
            raw = [raw]
        return [as_dict(item) for item in raw]

    st.markdown('<div class="result-heading">Structured debate report</div>', unsafe_allow_html=True)

    # 01 — Problem statement
    st.markdown("## 1. Problem Statement")
    problem = graph.get("original_text") or st.session_state.get("last_argument") or "Debate topic"
    st.markdown(f"**{problem}**")
    if graph.get("conclusion"):
        st.write("**Central question / conclusion:**", graph["conclusion"])

    status = final.get("status", "unknown")
    if status == "completed":
        st.success("ARGUMENT ANALYSIS COMPLETE")
    elif status == "pending":
        st.warning(final.get("message", "Analysis ran, but the final judge assessment is incomplete."))
    else:
        st.info(final.get("message", f"Analysis status: {status}"))

    # Build the opposing columns from actual parsed premises and the Devil's Advocate.
    st.markdown("## 2. PRO vs CON")
    pro_points: list[str] = []
    con_points: list[str] = []
    for premise in premises:
        point = str(premise.get("text", "")).strip()
        if point and point not in pro_points:
            pro_points.append(point)
    for claim in claims:
        point = str(claim.get("text", "")).strip()
        if point and point not in pro_points:
            pro_points.append(point)

    for item in agent_items("devil_advocate"):
        for finding in item.get("findings", []):
            point = str(finding).strip()
            if point and point not in con_points:
                con_points.append(point)
        for issue in item.get("issues", []):
            point = str(issue).strip()
            if point and point not in con_points:
                con_points.append(point)

    pro_col, con_col = st.columns(2, gap="large")
    with pro_col:
        st.markdown("### 🟢 PRO")
        st.caption("Supporting points found in the parsed argument")
        if pro_points:
            for point in pro_points:
                st.markdown(f"- {point}")
        else:
            st.info("No explicit supporting premises were extracted.")
    with con_col:
        st.markdown("### 🔴 CON")
        st.caption("Challenges and gaps identified by the Devil's Advocate")
        if con_points:
            for point in con_points:
                st.markdown(f"- {point}")
        else:
            st.info("No specific counterpoints were generated. This does not prove the PRO case.")

    # 03 — Evidence and reasoning analysis
    st.markdown("## 3. Evidence & Reasoning Analysis")
    for section_name, label in (
        ("fact_checker", "Fact-checking"),
        ("evidence_retrieval", "Retrieved evidence"),
        ("logical_analysis", "Logical analysis"),
        ("bias_detection", "Bias and wording checks"),
    ):
        items = agent_items(section_name)
        if not items:
            continue
        with st.expander(label, expanded=(section_name == "fact_checker")):
            for item in items:
                claim_id = item.get("claim_id")
                claim_label = next(
                    (str(c.get("text")) for c in claims if str(c.get("id")) == str(claim_id)),
                    None,
                )
                if claim_label:
                    st.markdown(f"**{claim_label}**")
                for finding in item.get("findings", []):
                    st.write(f"• {finding}")
                for issue in item.get("issues", []):
                    st.warning(issue)
                for evidence in item.get("evidence", []):
                    evidence = as_dict(evidence)
                    title = evidence.get("title") or evidence.get("source_name") or "Evidence source"
                    st.write(f"**{title}**")
                    if evidence.get("evidence_text"):
                        st.caption(evidence["evidence_text"])
                    if evidence.get("url"):
                        st.markdown(f"[View source]({evidence['url']})")

    assumptions = graph.get("assumptions", [])
    if assumptions:
        with st.expander("Parsed assumptions and evidence still required"):
            st.markdown("**Assumptions**")
            for item in assumptions:
                st.write(f"• {item}")
            required = graph.get("evidence_required", [])
            if required:
                st.markdown("**Evidence required**")
                for item in required:
                    st.write(f"• {item}")

    # 04 — Final result, based on the Judge's claim assessments.
    st.markdown("## 4. Final Result")
    assessments = final.get("claim_assessments", [])
    if assessments:
        for index, raw_item in enumerate(assessments, 1):
            item = as_dict(raw_item)
            claim_id = str(item.get("claim_id", ""))
            claim_text = next(
                (str(c.get("text")) for c in claims if str(c.get("id")) == claim_id),
                f"Claim {index}",
            )
            verdict = item.get("verdict") or item.get("overall_verdict") or "Assessment pending"
            confidence = item.get("confidence_score", item.get("confidence"))
            with st.container(border=True):
                st.markdown(f"**{claim_text}**")
                st.markdown(f"**Judge's verdict: {verdict}**")
                if confidence is not None:
                    try:
                        score = float(confidence)
                        st.metric("Confidence", f"{score:.0%}" if 0 <= score <= 1 else str(confidence))
                    except (TypeError, ValueError):
                        st.metric("Confidence", str(confidence))
                explanation = item.get("verdict_explanation") or item.get("explanation")
                if explanation:
                    st.write(explanation)
                reliability = item.get("reliability")
                if reliability:
                    st.caption("Reliability assessment")
                    st.json(reliability)
    else:
        st.warning("The Judge did not return completed claim assessments. Treat the result as inconclusive.")
    if final.get("message"):
        st.caption(final["message"])

    with st.expander("Technical details (raw DDOE output)"):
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
