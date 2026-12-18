import sys
import types

from intelligence.rre.reliability import score_source_reliability
from orchestration.ddoe.devil_advocate import analyze_claim
from orchestration.ddoe.handlers import _fallback_search_query


def _load_evidence_components(monkeypatch):
    """Import evidence modules with optional heavyweight services stubbed."""
    chromadb = types.ModuleType("chromadb")
    chromadb.PersistentClient = lambda **_kwargs: None
    sentence_transformers = types.ModuleType("sentence_transformers")
    sentence_transformers.SentenceTransformer = lambda *_args, **_kwargs: None
    tavily = types.ModuleType("tavily")
    tavily.TavilyClient = lambda *_args, **_kwargs: None

    monkeypatch.setitem(sys.modules, "chromadb", chromadb)
    monkeypatch.setitem(sys.modules, "sentence_transformers", sentence_transformers)
    monkeypatch.setitem(sys.modules, "tavily", tavily)

    from agents.evidence_intelligence.retriever import EvidenceRetriever
    from agents.evidence_intelligence.evidence_ingestion import EvidenceIngestion

    return EvidenceRetriever, EvidenceIngestion


class FakeEmbedding:
    def tolist(self):
        return [0.1, 0.2]


class FakeEmbeddingModel:
    def encode(self, _text):
        return FakeEmbedding()


class FakeCollection:
    def __init__(self):
        self.query_args = None

    def count(self):
        return 3

    def query(self, **kwargs):
        self.query_args = kwargs
        return {
            "ids": [["evidence-1"]],
            "metadatas": [[{"source": "example.org"}]],
            "distances": [[0.2]],
            "documents": [["Evidence text"]],
        }


def test_retrieval_filters_persistent_database_by_claim_id(monkeypatch):
    EvidenceRetriever, _ = _load_evidence_components(monkeypatch)
    retriever = EvidenceRetriever.__new__(EvidenceRetriever)
    retriever.collection = FakeCollection()
    retriever.embedding_model = FakeEmbeddingModel()

    evidence = retriever.retrieve_evidence(
        claim="A factual claim",
        top_k=5,
        claim_id="claim-42",
    )

    assert retriever.collection.query_args["where"] == {"claim_id": "claim-42"}
    assert evidence[0]["claim_id"] == "claim-42"


def test_ingestion_tags_documents_with_claim_id(monkeypatch):
    _, EvidenceIngestion = _load_evidence_components(monkeypatch)
    ingestion = EvidenceIngestion.__new__(EvidenceIngestion)

    class FakeSearch:
        def search_web(self, query, max_results):
            return [{
                "title": "Example",
                "url": "https://example.org/article",
                "source": "example.org",
                "text": "A sufficiently long evidence passage. " * 8,
                "search_score": 0.9,
            }]

    class FakeRetriever:
        def add_evidence(self, documents, ids, metadatas):
            self.metadatas = metadatas
            return len(documents)

    ingestion.web_search = FakeSearch()
    ingestion.retriever = FakeRetriever()

    count = ingestion.ingest_from_web(
        "a claim",
        max_results=5,
        claim_id="claim-42",
    )

    assert count == 1
    assert ingestion.retriever.metadatas[0]["claim_id"] == "claim-42"


def test_fallback_query_removes_common_words_but_keeps_core_terms():
    query = _fallback_search_query(
        "Artificial intelligence improves education by making learning more accessible and personalized."
    )

    assert query.lower() == "artificial intelligence improves education making learning more accessible personalized"


def test_devils_advocate_does_not_mistake_makes_for_causal_language():
    claim = {
        "id": "claim-1",
        "text": "AI makes personalized learning more accessible.",
        "claim_type": "factual",
    }
    result = analyze_claim(claim, {"argument_graph": {"premises": []}, "agent_results": {}})

    assert not any("causal wording" in finding.lower() for finding in result.findings)


def test_devils_advocate_asks_for_measurement_of_outcome_claims():
    claim = {
        "id": "claim-1",
        "text": "AI improves student learning outcomes.",
        "claim_type": "factual",
    }
    result = analyze_claim(claim, {"argument_graph": {"premises": []}, "agent_results": {}})

    assert any("outcome" in finding.lower() and "measured" in finding.lower()
               for finding in result.findings)


def test_source_quality_deduplicates_multiple_pages_from_one_publisher():
    citations = [
        {"url": "https://example.org/a", "source_type": "blog"},
        {"url": "https://www.example.org/b", "source_type": "blog"},
        {"url": "https://reuters.com/story", "source_type": "news_major"},
    ]

    assert score_source_reliability(citations) == 0.60


def test_linkedin_is_classified_as_social_media(monkeypatch):
    _, EvidenceIngestion = _load_evidence_components(monkeypatch)
    ingestion = EvidenceIngestion.__new__(EvidenceIngestion)

    assert ingestion.classify_source("https://www.linkedin.com/posts/example") == "social_media"


def test_research_fallback_query_adds_research_terms():
    from orchestration.ddoe.handlers import _research_search_query

    query = _research_search_query("AI improves student learning outcomes.")

    assert query == "AI improves student learning outcomes research study evidence"



def test_mdpi_is_classified_as_peer_reviewed(monkeypatch):
    _, EvidenceIngestion = _load_evidence_components(monkeypatch)
    ingestion = EvidenceIngestion.__new__(EvidenceIngestion)

    assert ingestion.classify_source("https://www.mdpi.com/2076-3417/14/1/123") == "peer_reviewed"


def test_publication_year_is_extracted_from_article_metadata(monkeypatch):
    _, EvidenceIngestion = _load_evidence_components(monkeypatch)
    ingestion = EvidenceIngestion.__new__(EvidenceIngestion)

    text = "Article title. Published online 14 March 2024. Abstract begins here."
    assert ingestion.extract_publication_year(text) == 2024


def test_relevant_passage_extraction_omits_unrelated_article_sections(monkeypatch):
    _, EvidenceIngestion = _load_evidence_components(monkeypatch)
    ingestion = EvidenceIngestion.__new__(EvidenceIngestion)

    text = (
        "The article begins with unrelated institutional information that is not "
        "useful for the question. "
        "Adaptive learning systems adjust lesson difficulty based on student "
        "performance and provide immediate feedback to learners. "
        "The bibliography lists many unrelated publications and historical titles."
    )
    passage = ingestion.extract_relevant_passages(
        "Adaptive learning systems adjust lesson difficulty based on student performance",
        text,
    )

    assert "adjust lesson difficulty" in passage
    assert "bibliography" not in passage
