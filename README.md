## Person 1 — Argument Understanding & Evidence Intelligence

### Completed
- Set up the Argument Parser module.
- Implemented structured argument extraction using Gemini 3.5 Flash.
- Extracts:
  - Claims and claim types
  - Premises and their relationships
  - Main conclusion
  - Assumptions
  - Evidence required
- Added Pydantic `ArgumentGraph` schema for validation.
- Added Gemini API integration and JSON response handling.
- Successfully tested the parser.
- All current work is pushed to the `srush` branch.

### Remaining
- Evidence Retrieval / RAG
- Fact Checker
- Integration/API with the overall ArgueBot system

**Progress: Argument Parser completed; approximately 2 major modules remaining.**

---

## Person 2 — Dynamic Debate Orchestration Engine (DDOE)

### Implemented on `srush`
- Added Pydantic contracts for `ComplexityScore`, `AgentOutput`, `DebateState`, and `DebateResult`.
- Added deterministic, explainable complexity scoring using claim count, premise count, factual-claim ratio, policy-claim presence, and assumptions.
- Added explainable agent selection rules.
- Added a registry-based agent runner with standardized outputs, claim-ID traceability, and explicit `not_configured` / `failed` statuses.
- Added a LangGraph workflow: `parse → complexity → select_agents → execute_agents → debate_judge → finalize`.
- Added unit tests for scoring, selection, and graph execution.

### Integration notes
- DDOE consumes the existing `agents.argument_parser.schemas.ArgumentGraph` structure and calls `agents.argument_parser.parser.parse_argument` by default.
- Concrete specialist-agent implementations are injected through `agent_registry`; DDOE does not pretend unimplemented agents have run.
- Person 3 can consume `argument_graph`, `complexity`, `required_agents`, `selection_log`, `agent_results`, and `final_output` from the returned state.
- Add handlers using the agent names selected by DDOE (for example, `evidence_retrieval`, `fact_checker`, `logical_analysis`, `bias_detection`, `devil_advocate`, and `debate_judge`).

### Run
```bash
pip install -r requirements.txt
pytest orchestration/ddoe/tests -q
```
