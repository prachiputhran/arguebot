
import os
from typing import List, Dict
from urllib.parse import urlparse

from dotenv import load_dotenv
from tavily import TavilyClient


class WebEvidenceSearch:
    def __init__(self):
        """Initialize Tavily web search."""

        load_dotenv()

        api_key = os.getenv("TAVILY_API_KEY")

        if not api_key:
            raise ValueError("TAVILY_API_KEY not found in .env")

        self.client = TavilyClient(api_key=api_key)

    def search_web(
        self,
        query: str,
        max_results: int = 5
    ) -> List[Dict]:
        """Search the web and return structured evidence results."""

        if not query.strip():
            raise ValueError("Search query cannot be empty.")

        if not 1 <= max_results <= 10:
            raise ValueError("max_results must be between 1 and 10.")

        response = self.client.search(
            query=query,
            search_depth="advanced",
            max_results=max_results,
            include_raw_content=True
        )

        evidence = []

        for result in response.get("results", []):
            url = result.get("url", "")

            evidence.append({
                "title": result.get("title", ""),
                "url": url,
                "source": urlparse(url).netloc,
                "text": (
                    result.get("raw_content")
                    or result.get("content")
                    or ""
                ),
                "search_score": result.get("score")
            })

        return evidence
