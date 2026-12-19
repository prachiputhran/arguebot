"""Shared OpenAI JSON-generation helper.

The OpenAI SDK handles bounded retries for transient API failures.
"""
from __future__ import annotations

import os

from dotenv import load_dotenv
from openai import OpenAI


def get_openai_client() -> OpenAI:
    """Create an OpenAI client from the server-side environment."""
    load_dotenv()
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "OPENAI_API_KEY is missing from the environment or .env"
        )
    return OpenAI(api_key=api_key)


def generate_json(
    prompt: str,
    *,
    model: str | None = None,
) -> str:
    """Generate a JSON response using the configured OpenAI model."""
    client = get_openai_client()
    response = client.chat.completions.create(
        model=model or os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
        messages=[
            {
                "role": "system",
                "content": "Follow the user's instructions and return only valid JSON.",
            },
            {"role": "user", "content": prompt},
        ],
        response_format={"type": "json_object"},
        temperature=0.2,
    )
    content = response.choices[0].message.content
    if not content:
        raise ValueError("OpenAI returned an empty response.")
    return content
