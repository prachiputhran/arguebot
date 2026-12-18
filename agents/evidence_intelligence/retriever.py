from typing import List, Dict, Optional

import chromadb
from sentence_transformers import SentenceTransformer


class EvidenceRetriever:

    def __init__(self, collection_name="arguebot_evidence"):
        """Initialize the evidence database and embedding model."""

        self.client = chromadb.PersistentClient(
            path="./data/chroma_db"
        )

        self.collection = self.client.get_or_create_collection(
            name=collection_name
        )

        self.embedding_model = SentenceTransformer(
            "all-MiniLM-L6-v2"
        )

    def add_evidence(
        self,
        documents: List[str],
        ids: List[str],
        metadatas: Optional[List[Dict]] = None
    ):
        """Generate embeddings and store evidence documents."""

        if not documents or not ids:
            raise ValueError("Documents and IDs cannot be empty.")

        if len(documents) != len(ids):
            raise ValueError("Each document must have one ID.")

        if any(not doc.strip() for doc in documents):
            raise ValueError("Evidence documents cannot be empty.")

        if len(set(ids)) != len(ids):
            raise ValueError("Evidence IDs must be unique.")

        if metadatas is None:
            metadatas = [
                {"source": "unspecified"}
                for _ in documents
            ]

        if len(metadatas) != len(documents):
            raise ValueError("Each document must have metadata.")

        embeddings = self.embedding_model.encode(
            documents
        ).tolist()

        self.collection.upsert(
            ids=ids,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas
        )

        return len(documents)

    def retrieve_evidence(
        self,
        claim: str,
        top_k: int = 5,
        max_distance: float = 1.0,
        claim_id: Optional[str] = None
    ) -> List[Dict]:
        """Retrieve evidence using the shared team evidence contract."""

        if not claim or not claim.strip():
            raise ValueError("Claim cannot be empty.")

        if top_k < 1:
            raise ValueError("top_k must be at least 1.")

        if max_distance < 0:
            raise ValueError("max_distance cannot be negative.")

        collection_count = self.collection.count()

        if collection_count == 0:
            return []

        query_embedding = self.embedding_model.encode(
            claim
        ).tolist()

        query_args = {
            "query_embeddings": [query_embedding],
            "n_results": min(top_k, collection_count),
        }
        # Web-ingested evidence is tagged with its originating claim so older
        # records from other debates cannot crowd out the current claim.
        if claim_id:
            query_args["where"] = {"claim_id": claim_id}

        results = self.collection.query(**query_args)

        evidence = []

        for i in range(len(results["ids"][0])):

            metadata = results["metadatas"][0][i] or {}
            distance = float(results["distances"][0][i])

            if distance > max_distance:
                continue

            evidence.append({
                "evidence_id": results["ids"][0][i],
                "claim_id": claim_id,
                "evidence_text": results["documents"][0][i],
                "source_type": metadata.get(
                    "source_type", "unclassified"
                ),
                "source_name": metadata.get(
                    "source", "unknown"
                ),
                "url": metadata.get("url"),
                "title": metadata.get("title"),
                "publication_year": metadata.get(
                    "publication_year",
                    metadata.get("year")
                ),
                "retrieval_distance": distance,
                "relevance_score": float(
                    metadata.get("search_score")
                    if metadata.get("search_score") is not None
                    else 1.0 / (1.0 + distance)
                )
            })

        return evidence
