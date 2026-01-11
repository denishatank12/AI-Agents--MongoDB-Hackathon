"""Voyage AI embeddings integration."""
import voyageai
from typing import List, Dict, Any
from config.settings import settings


class EmbeddingService:
    """Service for generating embeddings using Voyage AI."""
    
    def __init__(self):
        voyageai.api_key = settings.voyage_api_key
        self.client = voyageai.Client()
        self.model = settings.embedding_model
    
    def embed_text(self, text: str) -> List[float]:
        """Generate embedding for a single text."""
        result = self.client.embed([text], model=self.model)
        return result.embeddings[0]
    
    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts."""
        result = self.client.embed(texts, model=self.model)
        return result.embeddings
    
    def embed_query(self, query: str) -> List[float]:
        """Generate embedding for a search query."""
        # Voyage AI supports input_type parameter for queries
        result = self.client.embed(
            [query],
            model=self.model,
            input_type="query"
        )
        return result.embeddings[0]


# Global instance
embedding_service = EmbeddingService()


