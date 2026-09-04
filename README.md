# ArgueBot

ArgueBot is an intelligent multi-agent system designed to analyze arguments, verify evidence, identify logical weaknesses, generate counterarguments, and provide an explainable final assessment.

## My Branch — `ziyad`

This branch contains my contribution to the ArgueBot project, mainly focused on the **final intelligence and evaluation layer**.

### My Contributions

* Argument Consensus Engine (ACE)
* Reasoning Reliability Engine (RRE)
* Explainability and Final Output generation
* Pydantic schemas for structured outputs
* Unit testing for ACE, RRE, and Explainability
* Support for combining agent outputs into a final argument assessment

## 1. Argument Consensus Engine (ACE)

ACE combines the outputs of multiple specialized agents and produces a consensus assessment for each claim.

### Features

* Weighted agent contributions
* Verdict aggregation
* Consensus confidence calculation
* Agreement detection
* Conflict detection
* Contributing agent tracking

Supported verdicts:

* `VERIFIED`
* `PARTIALLY_SUPPORTED`
* `UNSUPPORTED`
* `CONTRADICTED`

## 2. Reasoning Reliability Engine (RRE)

RRE evaluates how reliable an argument is using multiple factors.

### Reliability Factors

* Source reliability
* Evidence quality
* Logical reliability
* Agent consistency
* Overall reliability score

Different source types are assigned different reliability scores, including:

* Peer-reviewed sources
* Government reports
* Major news sources
* Other news sources
* Blogs
* Social media

## 3. Explainability

The Explainability layer converts the consensus and reliability results into a structured final assessment.

It provides:

* Argument score
* Evidence quality
* Logical consistency
* Overall reliability
* Verdict
* Strengths
* Weaknesses
* Detected fallacies
* Conflicts
* Citations

The final output is represented using a Pydantic `FinalOutput` schema.

## Project Structure

```text
arguebot/
│
├── intelligence/
│   ├── ace/
│   │   ├── __init__.py
│   │   ├── consensus.py
│   │   ├── schemas.py
│   │   └── tests/
│   │
│   ├── rre/
│   │   ├── reliability.py
│   │   └── schemas.py
│   │
│   └── explainability/
│       ├── __init__.py
│       ├── generator.py
│       ├── schemas.py
│       └── test_generator.py
│
├── .github/
│   └── workflows/
│       └── ci.yml
│
├── requirements.txt
└── README.md
```

## Testing

Unit tests have been implemented for the intelligence modules.

Current test results:

* ACE: **8 tests passed**
* RRE: **13 tests passed**
* Explainability: **6 tests passed**

**Total: 27 tests passed**

Run the tests using:

```powershell
python -m pytest -v
```

## Technologies Used

* Python
* Pydantic
* Pytest
* Git
* GitHub
* GitHub Actions

## Development Approach

The intelligence layer uses deterministic scoring and structured schemas so that outputs from different agents can be combined consistently.

Integration with the complete ArgueBot workflow will be performed after the shared agent-output and state schemas are finalized by the other project modules.

## Branch

Current development branch:

```text
ziyad
```

This branch contains Ziyad's implementation and testing work for the final intelligence layer of ArgueBot.
