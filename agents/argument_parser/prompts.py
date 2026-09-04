from agents.argument_parser.schemas import ArgumentGraph


PARSE_PROMPT = """You are an argument mining system.

Analyze the argument provided below and convert it into a structured argument graph.

Extract:

1. CLAIMS
   - Identify each important claim.
   - Give each claim a unique ID such as C1, C2, C3.
   - Classify each claim as exactly one of:
     - factual
     - value
     - policy

2. PREMISES
   - Identify statements that provide reasons or support for claims.
   - Give each premise a unique ID such as P1, P2, P3.
   - Link each premise to the claim it supports.

3. CONCLUSION
   - Identify the main conclusion of the argument.
   - If the conclusion is implicit, infer it from the argument.

4. ASSUMPTIONS
   - Identify important assumptions that the argument relies on but does not explicitly state.

5. EVIDENCE REQUIRED
   - For each factual or otherwise verifiable claim, identify what evidence would be needed to verify it.

Return ONLY valid JSON matching this schema:

{schema}

Do not add explanations, markdown, or text outside the JSON.

Argument:
{text}
"""


def build_parse_prompt(text: str) -> str:
    return PARSE_PROMPT.format(
        schema=ArgumentGraph.model_json_schema(),
        text=text,
    )