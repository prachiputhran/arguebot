import os

from dotenv import load_dotenv
from google import genai

from agents.argument_parser.prompts import build_parse_prompt
from agents.argument_parser.schemas import ArgumentGraph
from agents.gemini_utils import generate_content_with_retry


def parse_argument(text: str) -> ArgumentGraph:
    """Parse raw argument text into a structured ArgumentGraph."""
    if not text or not text.strip():
        raise ValueError("Argument text cannot be empty.")

    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise EnvironmentError("GEMINI_API_KEY is missing from the environment or .env")

    client = genai.Client(api_key=api_key)
    response = generate_content_with_retry(
        client,
        model="gemini-3.5-flash",
        contents=build_parse_prompt(text),
        config={"response_mime_type": "application/json"},
    )
    return ArgumentGraph.model_validate_json(response.text)
