# ArgueBot

ArgueBot is a modular argument-analysis and debate-orchestration system. It parses an argument into claims and premises, retrieves evidence for factual claims, checks those claims, evaluates reasoning, builds a weighted consensus, scores reliability, and produces an explainable per-claim assessment.

## Architecture

1. **Argument Parser** — converts the submitted text into an `ArgumentGraph` containing claims, premises, a conclusion, assumptions, and evidence requirements.
2. **DDOE** — scores argument complexity, selects the required specialist agents, routes execution, tracks claim IDs, and assembles the final result.
3. **Evidence Intelligence** — searches the web through Tavily, cleans and classifies source content, stores it in ChromaDB, and retrieves semantically relevant evidence using Sentence Transformers.
4. **Fact Checker** — uses OpenAI to assess each factual claim using only the retrieved evidence and maps its verdict to the shared DDOE verdict vocabulary.
5. **Reasoning specialists** — logical analysis and bias checks flag possible reasoning issues; the devil's-advocate handler generates challenge questions.
6. **ACE** — combines completed specialist outputs into a weighted per-claim consensus.
7. **RRE** — calculates source reliability, evidence quality, logical reliability, consistency, and an overall reliability score.
8. **Explainability** — turns the consensus, reliability, findings, evidence, and citations into a structured final assessment.

## Shared integration contract

The canonical contract is `orchestration/ddoe/schemas.py`.

- `AgentOutput` carries the agent name, status, findings, confidence, optional verdict, structured evidence, issues, claim IDs, and metadata.
- `EvidenceItem` carries `evidence_id`, `claim_id`, `evidence_text`, `source_type`, `source_name`, `url`, `title`, `publication_year`, `retrieval_distance`, and `relevance_score`.
- Verdicts are `VERIFIED`, `PARTIALLY_SUPPORTED`, `UNSUPPORTED`, and `CONTRADICTED`.
- Evidence is always represented as structured objects. RRE owns reliability scoring; `reliability_score` is not part of `EvidenceItem`.

## Requirements

- Python 3.11
- OpenAI API key for argument parsing and evidence-backed fact checking
- Tavily API key for web evidence search

Create a local `.env` file (do not commit it):

```env
OPENAI_API_KEY=your_openai_api_key
OPENAI_MODEL=gpt-4.1-mini
TAVILY_API_KEY=your_tavily_api_key
```

## Install and run

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\\Scripts\\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py "The argument you want ArgueBot to analyze"
```

You can also pipe text into the application:

```bash
echo "Your argument text" | python main.py
```

The application prints a JSON result containing the parsed argument, complexity and agent-selection details, per-agent outputs, and per-claim final assessments.

## Local interactive web app

ArgueBot includes a local Streamlit chat interface. It runs on your computer and calls
the same DDOE backend as the command-line application.

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

Then open the local URL printed in the terminal (normally
`http://localhost:8501`). Enter an argument in the chat box to run the complete
DDOE analysis. Keep the terminal open while using the app; press Ctrl+C there to stop it.
The existing `.env` file must contain the OpenAI and Tavily API keys described above.

## Tests

Run the full automated test suite:

```bash
pytest -q
```

GitHub Actions runs the tests and a Python compile check on pushes and pull requests.

## Current implementation notes

- The default parser and fact checker use OpenAI (default model: `gpt-4.1-mini`). Evidence search requires Tavily. Retrieval uses ChromaDB and a Sentence Transformers embedding model, which may download model files on first use.
- If evidence services are not configured or unavailable, the relevant agent reports a failure rather than fabricating evidence. The rest of the workflow can still report an incomplete assessment.
- Empty evidence searches receive up to two focused retries: a concise keyword query and a research-oriented query. Retrieved records remain scoped to the current claim.
- Fact-check confidence is calibrated against source reliability. A positive model assessment based only on weak or unclassified sources is downgraded to `PARTIALLY_SUPPORTED`; retrieval relevance alone is not treated as proof.
- Logical analysis, bias detection, and devil's-advocate challenge generation currently use transparent rule-based baseline handlers. They are integration-ready but can be upgraded to richer model-backed agents later.
- The default evidence retrieval path performs live web search and stores retrieved material locally under `data/chroma_db`. The first run may download the Sentence Transformers embedding model.

## Project branches

- `prachi` — integration branch containing DDOE and the combined modules.
- `srush` — teammate's original Argument Parser, Evidence Intelligence, and Fact Checker work.
- `ziyad` — teammate's original ACE, RRE, and Explainability work.
- `main` — stable release branch; it should receive the integrated project only after integration tests pass.

Teammate branches are kept untouched. Integration changes are made on `prachi` first.

## Release status

The integrated ArgueBot implementation is maintained on `main`. The `prachi` branch was used as the integration branch; the original `srush` and `ziyad` branches remain unchanged. The CI workflow runs the automated test suite and a Python compile check on pushes and pull requests. Confirm the latest run in the repository's Actions tab before treating a release as validated.
