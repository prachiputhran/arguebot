# ArgueBot — Dynamic Debate Orchestration Engine (DDOE)

**Person 2: Prachi**

This branch contains the DDOE implementation and its integration with Person 1's argument parser interface.

## Implemented

- Deterministic, explainable 0–1 complexity scoring using claim density, premise density, factual ratio, policy presence, and assumption load.
- Explainable agent selection with recorded reasons for selected and skipped agents.
- Shared Pydantic contracts: `ComplexityScore`, `AgentOutput`, and `DebateResult`; LangGraph state is represented by `DebateState`.
- Parser integration: DDOE calls `agents.argument_parser.parser.parse_argument` by default. Tests can inject a parser with `parser_fn`.
- Agent registry and output normalization, including claim-ID traceability.
- Explicit `not_configured` and `failed` statuses instead of treating missing or failed specialist agents as successful.
- LangGraph workflow: `parse → complexity → select_agents → execute_agents → debate_judge → finalize`.
- Regression tests for complexity scoring, selection, parser integration, registered agents, missing handlers, and handler failures.

## Agent selection

- Always includes `argument_parser`, `devil_advocate`, and `debate_judge`.
- Adds `evidence_retrieval` and `fact_checker` when factual-claim ratio is greater than 0.30.
- Adds `logical_analysis` when complexity is greater than 0.50.
- Adds `bias_detection` when at least one policy claim is detected.

Selection is dynamic, but execution currently occurs in a single orchestration node that iterates through selected agents. The graph does not yet create separate conditional LangGraph nodes for each specialist.

## Run

```bash
pip install -r requirements.txt
pytest orchestration/ddoe/tests -q
```

The default parser requires `GEMINI_API_KEY`. For tests or local integration, pass a `parser_fn` to `run_ddoe` to avoid a live Gemini call.

## Remaining integration work

- Implement and register concrete specialist handlers (`evidence_retrieval`, `fact_checker`, `logical_analysis`, `bias_detection`, `devil_advocate`, and `debate_judge`).
- Connect the returned DDOE state to Person 3's ACE/RRE/Explainability modules using a shared adapter contract.
- Run the full project test suite and end-to-end tests after the other branches are integrated.
- Merge the completed integration into `main`.

**Status:** Core DDOE workflow and parser interface are present on branch `prachi`; full ArgueBot integration remains in progress.
