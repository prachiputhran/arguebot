from agents.argument_parser.schemas import ArgumentGraph

PARSE_PROMPT = """You are an argument mining system.
Analyze the argument and convert it into a structured argument graph.
Extract claims with unique IDs and types (factual, value, or policy); premises with unique IDs linked to supported claims; the main conclusion; unstated assumptions; and evidence required to verify factual claims.
Return ONLY valid JSON matching this schema:
{schema}
Do not add explanations, markdown, or text outside the JSON.
Argument:
{text}
"""

def build_parse_prompt(text: str) -> str:
    return PARSE_PROMPT.format(schema=ArgumentGraph.model_json_schema(), text=text)
