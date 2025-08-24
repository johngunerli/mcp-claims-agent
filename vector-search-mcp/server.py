"""
Vector Search MCP Server

FastMCP server for semantic search and similarity matching of claims.
"""

import json
import numpy as np
from pathlib import Path
from typing import Dict, List, Any
import pickle

from fastmcp import FastMCP


# Simple in-memory vector store for demonstration
# In production, you'd use a proper vector database like ChromaDB, Pinecone, etc.
class SimpleVectorStore:
    def __init__(self, store_path: str = "../data/vector_store.pkl"):
        self.store_path = Path(store_path)
        self.store_path.parent.mkdir(parents=True, exist_ok=True)
        self.vectors = {}
        self.metadata = {}
        self.load_store()
        self.init_sample_data()

    def load_store(self):
        """Load vector store from disk."""
        if self.store_path.exists():
            try:
                with open(self.store_path, "rb") as f:
                    data = pickle.load(f)
                    self.vectors = data.get("vectors", {})
                    self.metadata = data.get("metadata", {})
            except Exception as e:
                print(f"Warning: Could not load vector store: {e}")

    def save_store(self):
        """Save vector store to disk."""
        try:
            with open(self.store_path, "wb") as f:
                pickle.dump({"vectors": self.vectors, "metadata": self.metadata}, f)
        except Exception as e:
            print(f"Warning: Could not save vector store: {e}")

    def simple_embed(self, text: str) -> List[float]:
        """Simple text embedding using character frequencies (for demo purposes).
        In production, use proper embeddings like sentence-transformers."""
        # Normalize text
        text = text.lower()

        # Create a simple feature vector based on character frequencies
        features = {}
        for char in "abcdefghijklmnopqrstuvwxyz ":
            features[char] = text.count(char) / len(text) if text else 0

        # Add word-based features
        words = text.split()
        features["word_count"] = len(words)
        features["avg_word_length"] = (
            sum(len(word) for word in words) / len(words) if words else 0
        )

        # Keywords that might indicate fraud or risk
        risk_keywords = [
            "suspicious",
            "unusual",
            "multiple",
            "recent",
            "expensive",
            "damage",
            "injury",
            "pain",
        ]
        features["risk_keywords"] = sum(
            1 for keyword in risk_keywords if keyword in text
        ) / len(risk_keywords)

        return list(features.values())

    def cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """Calculate cosine similarity between two vectors."""
        vec1 = np.array(vec1)
        vec2 = np.array(vec2)

        dot_product = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)

        if norm1 == 0 or norm2 == 0:
            return 0.0

        return dot_product / (norm1 * norm2)

    def add_document(self, doc_id: str, text: str, metadata: Dict[str, Any]):
        """Add a document to the vector store."""
        vector = self.simple_embed(text)
        self.vectors[doc_id] = vector
        self.metadata[doc_id] = metadata
        self.save_store()

    def search(
        self, query: str, limit: int = 5, threshold: float = 0.5
    ) -> List[Dict[str, Any]]:
        """Search for similar documents."""
        query_vector = self.simple_embed(query)

        similarities = []
        for doc_id, vector in self.vectors.items():
            similarity = self.cosine_similarity(query_vector, vector)
            if similarity >= threshold:
                similarities.append(
                    {
                        "doc_id": doc_id,
                        "similarity": similarity,
                        "metadata": self.metadata.get(doc_id, {}),
                    }
                )

        # Sort by similarity and return top results
        similarities.sort(key=lambda x: x["similarity"], reverse=True)
        return similarities[:limit]

    def init_sample_data(self):
        """Initialize with sample claims data if empty."""
        if not self.vectors:
            sample_claims = [
                {
                    "id": "CLM-2023-001",
                    "text": "Auto Accident: Rear-end collision at traffic light. Minor damage to bumper and whiplash injury.",
                    "metadata": {
                        "claim_type": "Auto Accident",
                        "amount": 5000,
                        "outcome": "Paid",
                        "fraud_indicators": [],
                    },
                },
                {
                    "id": "CLM-2023-002",
                    "text": "Property Damage: Storm damage to roof and windows. Multiple claims in area due to severe weather.",
                    "metadata": {
                        "claim_type": "Property Damage",
                        "amount": 12000,
                        "outcome": "Paid",
                        "fraud_indicators": [],
                    },
                },
                {
                    "id": "CLM-2023-003",
                    "text": "Auto Accident: Multi-vehicle collision on highway. Suspicious circumstances and inconsistent statements.",
                    "metadata": {
                        "claim_type": "Auto Accident",
                        "amount": 25000,
                        "outcome": "Denied",
                        "fraud_indicators": [
                            "inconsistent_statements",
                            "suspicious_circumstances",
                        ],
                    },
                },
                {
                    "id": "CLM-2023-004",
                    "text": "Theft: Expensive electronics stolen from vehicle. No signs of forced entry.",
                    "metadata": {
                        "claim_type": "Theft",
                        "amount": 3200,
                        "outcome": "Under Investigation",
                        "fraud_indicators": ["no_forced_entry"],
                    },
                },
                {
                    "id": "CLM-2023-005",
                    "text": "Auto Accident: Vehicle collision at intersection. Multiple recent claims from same claimant.",
                    "metadata": {
                        "claim_type": "Auto Accident",
                        "amount": 18000,
                        "outcome": "Denied",
                        "fraud_indicators": [
                            "multiple_recent_claims",
                            "frequent_claimant",
                        ],
                    },
                },
            ]

            for claim in sample_claims:
                self.add_document(claim["id"], claim["text"], claim["metadata"])


# Initialize vector store
vector_store = SimpleVectorStore()

# Initialize server
mcp = FastMCP("vector-search-mcp")


@mcp.tool
def similarity_search(
    query: str, limit: int = 5, threshold: float = 0.5
) -> Dict[str, Any]:
    """Search for similar claims using semantic similarity."""
    results = vector_store.search(query, limit, threshold)

    # Format results for claims analysis
    similar_claims = []
    for result in results:
        similar_claims.append(
            {
                "claim_id": result["doc_id"],
                "similarity_score": result["similarity"],
                "claim_type": result["metadata"].get("claim_type", "Unknown"),
                "amount": result["metadata"].get("amount", 0),
                "outcome": result["metadata"].get("outcome", "Unknown"),
                "fraud_indicators": result["metadata"].get("fraud_indicators", []),
            }
        )

    return {
        "query": query,
        "total_results": len(similar_claims),
        "similar_claims": similar_claims,
    }


@mcp.tool
def add_claim_to_index(
    claim_id: str, description: str, metadata: Dict[str, Any] = None
) -> Dict[str, str]:
    """Add a new claim to the search index."""
    vector_store.add_document(claim_id, description, metadata or {})

    return {
        "status": "success",
        "message": f"Claim {claim_id} added to search index",
        "claim_id": claim_id,
    }


@mcp.tool
def get_fraud_patterns(
    claim_description: str, min_similarity: float = 0.6
) -> Dict[str, Any]:
    """Analyze fraud patterns in similar claims."""
    # Search for similar claims
    similar_claims = vector_store.search(
        claim_description, limit=10, threshold=min_similarity
    )

    # Analyze fraud patterns
    fraud_indicators = {}
    total_similar = len(similar_claims)
    denied_claims = 0
    under_investigation = 0

    for claim in similar_claims:
        metadata = claim["metadata"]
        outcome = metadata.get("outcome", "")

        if outcome == "Denied":
            denied_claims += 1
        elif outcome == "Under Investigation":
            under_investigation += 1

        # Count fraud indicators
        for indicator in metadata.get("fraud_indicators", []):
            fraud_indicators[indicator] = fraud_indicators.get(indicator, 0) + 1

    # Calculate fraud risk score
    fraud_risk_score = 0.0
    if total_similar > 0:
        denial_rate = denied_claims / total_similar
        investigation_rate = under_investigation / total_similar
        fraud_risk_score = (denial_rate * 0.7) + (investigation_rate * 0.3)

    return {
        "total_similar_claims": total_similar,
        "denied_claims": denied_claims,
        "under_investigation": under_investigation,
        "fraud_risk_score": fraud_risk_score,
        "common_fraud_indicators": fraud_indicators,
        "risk_assessment": (
            "High"
            if fraud_risk_score > 0.4
            else "Medium" if fraud_risk_score > 0.2 else "Low"
        ),
    }


@mcp.tool
def get_vector_store_stats() -> Dict[str, Any]:
    """Get statistics about the vector store."""
    stats = {
        "total_documents": len(vector_store.vectors),
        "vector_dimensions": (
            len(next(iter(vector_store.vectors.values())))
            if vector_store.vectors
            else 0
        ),
        "claim_types": {},
        "outcomes": {},
    }

    # Analyze metadata
    for doc_id, metadata in vector_store.metadata.items():
        claim_type = metadata.get("claim_type", "Unknown")
        outcome = metadata.get("outcome", "Unknown")

        stats["claim_types"][claim_type] = stats["claim_types"].get(claim_type, 0) + 1
        stats["outcomes"][outcome] = stats["outcomes"].get(outcome, 0) + 1

    return stats


if __name__ == "__main__":
    mcp.run(
        transport="http", host="127.0.0.1", port=8002, path="/mcp", stateless_http=True
    )
