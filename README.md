# ArgueBot — Dynamic Debate Orchestration Engine (DDOE)

**Person 2: Prachi**

This branch implements the Dynamic Debate Orchestration Engine (DDOE), which determines argument complexity, selects the required debate agents, and dynamically routes execution using LangGraph.

## Completed

* ✅ DDOE project structure
* ✅ Explainable complexity scoring

  * Claim density
  * Premise density
  * Factual ratio
  * Policy presence
  * Assumption load
* ✅ Weighted 0–1 complexity score
* ✅ Dynamic agent selection
* ✅ Explainable agent selection/skipping decisions
* ✅ Shared `DebateState`
* ✅ LangGraph orchestration
* ✅ Conditional routing
* ✅ Skipping of unnecessary agents
* ✅ Standardized `AgentOutput`
* ✅ Agent output validation and tests
* ✅ 18 automated tests passing

## Current Agent Pipeline

```text
ArgumentGraph
     ↓
Complexity Detection
     ↓
Agent Selection
     ↓
Dynamic LangGraph Routing
     ↓
Selected Agents
     ↓
AgentOutput
```

## Remaining Work

* ⏳ Agent-to-agent communication
* ⏳ Final `debate_judge` output
* ⏳ Error/failure handling
* ⏳ Additional integration tests
* ⏳ Integrate Person 1's ArgumentGraph
* ⏳ Integrate actual agent implementations
* ⏳ End-to-end testing
* ⏳ Performance and research evaluation
* ⏳ Final documentation
* ⏳ Integration into `main`

## Current Status

**Core DDOE orchestration: Complete ✅**

**Overall Person 2 work: In Progress 🟡**

Current branch: `prachi`

Latest milestone:

```text
1473c68 — Standardize DDOE agent outputs
```

The branch is currently kept independent from `main`, `srush`, and `ziyad` until integration is ready.
