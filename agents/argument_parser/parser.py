import os

from agents.argument_parser.prompts import build_parse_prompt
from agents.argument_parser.schemas import ArgumentGraph
from agents.openai_utils import generate_json


def parse_argument(text: str) -> ArgumentGraph:
    """Parse raw argument text into a structured ArgumentGraph."""
    if not text or not text.strip():
        raise ValueError("Argument text cannot be empty.")

    response_text = generate_json(
        build_parse_prompt(text),
        model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
    )
    return ArgumentGraph.model_validate_json(response_text)
