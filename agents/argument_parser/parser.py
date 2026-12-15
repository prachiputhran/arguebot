import os

from google import genai

from agents.argument_parser.prompts import build_parse_prompt
from agents.argument_parser.schemas import ArgumentGraph


client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])


def parse_argument(text: str) -> ArgumentGraph:
    """Parse raw argument text into a structured ArgumentGraph."""

    if not text.strip():
        raise ValueError("Argument text cannot be empty.")

    prompt = build_parse_prompt(text)

    response = client.models.generate_content(
        model="gemini-3.5-flash",
        contents=prompt,
        config={
            "response_mime_type": "application/json",
        },
    )

    return ArgumentGraph.model_validate_json(response.text)