
import hashlib
import html
import re
from urllib.parse import urlparse

from agents.evidence_intelligence.web_search import WebEvidenceSearch
from agents.evidence_intelligence.retriever import EvidenceRetriever


class EvidenceIngestion:

    def __init__(self):
        """Initialize web search and evidence retrieval."""
        self.web_search = WebEvidenceSearch()
        self.retriever = EvidenceRetriever()

    def classify_source(self, url: str) -> str:
        """Classify sources conservatively using known domains."""

        domain = urlparse(url).netloc.lower().removeprefix("www.")

        government_domains = ("gov", "gov.in", "gov.uk")

        if any(
            domain == suffix or domain.endswith("." + suffix)
            for suffix in government_domains
        ):
            return "government_report"

        social_media_domains = {
            "facebook.com", "instagram.com", "x.com",
            "twitter.com", "reddit.com", "tiktok.com",
            "youtube.com", "linkedin.com"
        }

        if any(
            domain == item or domain.endswith("." + item)
            for item in social_media_domains
        ):
            return "social_media"

        major_news_domains = {
            "reuters.com", "apnews.com", "bbc.com",
            "bbc.co.uk", "nytimes.com", "theguardian.com",
            "cnn.com", "npr.org", "aljazeera.com"
        }

        if any(
            domain == item or domain.endswith("." + item)
            for item in major_news_domains
        ):
            return "news_major"

        academic_domains = {
            "journals.plos.org", "frontiersin.org",
            "springer.com", "sciencedirect.com",
            "wiley.com", "oup.com", "sagepub.com",
            "tandfonline.com", "mdpi.com", "nature.com",
            "jamanetwork.com", "bmj.com", "nejm.org",
            "academic.oup.com", "ieee.org", "acm.org"
        }

        if any(
            domain == item or domain.endswith("." + item)
            for item in academic_domains
        ):
            return "peer_reviewed"

        known_blog_domains = {
            "amberstudent.com", "skillwell.com", "upbeatgeek.com",
            "hyperspace.mv", "bengordonpalmbeach.com",
            "medium.com", "substack.com", "wordpress.com",
            "blogspot.com",
        }
        if any(
            domain == item or domain.endswith("." + item)
            for item in known_blog_domains
        ):
            return "blog"

        if domain == "streetsolutionsuk.co.uk":
            return "blog"

        return "unclassified"

    def clean_text(self, text: str) -> str:
        """Remove webpage formatting and common navigation noise."""

        text = html.unescape(text)

        # Remove Markdown images and links.
        text = re.sub(r'!\[[^\]]*\]\([^)]*\)', ' ', text)
        text = re.sub(r'\[([^\]]+)\]\([^)]*\)', r'\1', text)

        # Remove URLs.
        text = re.sub(r'https?://\S+', ' ', text)

        # Remove numbered breadcrumb sequences.
        text = re.sub(
            r'^\s*(?:\d+\.\s*)*Berita\s+\d+\.\s*',
            '',
            text,
            flags=re.IGNORECASE
        )

        # Remove BATA service-alert block before article content.
        text = re.sub(
            r'Alerts.*?(?=Using public transportation has several environmental benefits)',
            ' ',
            text,
            flags=re.IGNORECASE | re.DOTALL
        )

        # Remove common navigation phrases.
        noise_phrases = [
            "Questions?",
            "Contact Us",
            "Contact the BATA Team",
            "Bay Area Transportation Authority Logo",
            "Menu",
            "Home",
            "High Contrast Mode",
            "Alerts Sign Up",
            "Alert Sign Up",
            "Sign Up For Alerts",
            "Close Service Alerts",
            "Service Alerts",
            "Skip to content",
            "Search",
            "Login",
            "Log In",
            "Subscribe",
            "Careers",
            "Standard text messaging rates apply"
        ]

        for phrase in noise_phrases:
            text = re.sub(
                re.escape(phrase),
                ' ',
                text,
                flags=re.IGNORECASE
            )

        # Remove Markdown heading markers and formatting symbols.
        text = re.sub(
            r'^\s{0,3}#{1,6}\s*',
            '',
            text,
            flags=re.MULTILINE
        )

        text = re.sub(r'[*_`~]', '', text)

        # Remove phone numbers.
        text = re.sub(
            r'\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}',
            ' ',
            text
        )

        # Normalize punctuation and whitespace.
        text = re.sub(r'[!?:]+', ' ', text)
        text = re.sub(r'\s+', ' ', text).strip()

        return text

    def extract_publication_year(self, text: str):
        """Extract an explicit publication year near the article metadata."""
        if not text:
            return None

        metadata_text = text[:4000]
        match = re.search(
            r"(?:published(?:\s+online)?|publication date|date published|"
            r"published on|publication year)[^0-9]{0,50}(20[0-2][0-9])",
            metadata_text,
            flags=re.IGNORECASE,
        )
        if not match:
            match = re.search(r"\b(20[0-2][0-9])\b", text[:900])
        return int(match.group(1)) if match else None

    def extract_relevant_passages(
        self,
        claim: str,
        text: str,
        max_chars: int = 1800,
    ) -> str:
        """Select a small set of sentences that overlap with the claim."""
        sentences = [
            sentence.strip()
            for sentence in re.split(r"(?<=[.!?])\s+", text)
            if len(sentence.strip()) >= 35
        ]
        if not sentences:
            return text[:max_chars]

        stop_words = {
            "the", "and", "for", "with", "that", "this", "from", "into",
            "are", "was", "were", "can", "could", "would", "should",
            "has", "have", "had", "based", "using", "their", "there",
            "about", "than", "then", "also", "such", "these", "those",
        }
        terms = {
            token.lower()
            for token in re.findall(r"[A-Za-z0-9][A-Za-z0-9'-]*", claim)
            if len(token) > 2 and token.lower() not in stop_words
        }
        if not terms:
            return text[:max_chars]

        ranked = []
        for index, sentence in enumerate(sentences):
            words = {
                token.lower()
                for token in re.findall(r"[A-Za-z0-9][A-Za-z0-9'-]*", sentence)
            }
            overlap = len(terms.intersection(words))
            if overlap:
                ranked.append((overlap, index, sentence))

        if not ranked:
            return " ".join(sentences[:5])[:max_chars]

        # Select strongest sentences, then restore their original article order.
        selected = sorted(ranked, key=lambda item: (-item[0], item[1]))[:6]
        selected.sort(key=lambda item: item[1])
        passage = " ".join(item[2] for item in selected)
        return passage[:max_chars].rsplit(" ", 1)[0] if len(passage) > max_chars else passage

    def ingest_from_web(
        self,
        query: str,
        max_results: int = 5,
        claim_id: str = None,
    ):
        """Search, clean, classify, and store web evidence."""

        search_results = self.web_search.search_web(
            query=query,
            max_results=max_results
        )

        documents = []
        ids = []
        metadatas = []

        for result in search_results:

            raw_text = result.get("text", "")
            text = self.clean_text(raw_text)
            url = result.get("url", "")

            if len(text) < 100 or not url:
                continue

            evidence_id = "web_" + hashlib.sha256(
                url.encode("utf-8")
            ).hexdigest()[:16]

            relevant_text = self.extract_relevant_passages(query, text)
            if len(relevant_text) < 80:
                relevant_text = text[:1800]

            documents.append(relevant_text)
            ids.append(evidence_id)

            metadata = {
                "source": result.get("source", "unknown"),
                "url": url,
                "title": result.get("title", ""),
                "source_type": self.classify_source(url),
                "publication_year": self.extract_publication_year(raw_text),
                "search_score": float(
                    result.get("search_score") or 0.0
                ),
                "collection_method": "web_search"
            }
            if claim_id:
                metadata["claim_id"] = claim_id
            metadatas.append(metadata)

        if not documents:
            return 0

        return self.retriever.add_evidence(
            documents=documents,
            ids=ids,
            metadatas=metadatas
        )
