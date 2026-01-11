"""Adaptive retrieval system with query refinement."""
from typing import List, Dict, Any, Optional
from core.mongodb import mongodb_manager
from core.embeddings import embedding_service
from config.settings import settings
from datetime import datetime
import json


class AdaptiveRetrieval:
    """Adaptive retrieval system that improves over time."""
    
    def __init__(self):
        self.query_history = []
        self.feedback_scores = {}
    
    async def retrieve(
        self,
        query: str,
        sources: Optional[List[str]] = None,
        limit: int = 10,
        context: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieve relevant information with adaptive query refinement.
        
        Args:
            query: User query
            sources: Optional list of sources to filter by
            limit: Number of results to return
            context: Additional context for query refinement
        """
        # Generate query embedding
        query_embedding = embedding_service.embed_query(query)
        
        # Build filter if sources specified
        filter_dict = {"source": {"$in": sources}} if sources else None
        
        # Perform vector search
        results = await mongodb_manager.vector_search(
            query_embedding,
            limit=limit * 2,  # Get more results for reranking
            filter_dict=filter_dict
        )
        
        # Rerank based on context and learned patterns
        reranked = await self._rerank(query, results, context)
        
        # Store query for learning
        await self._store_query(query, reranked[:limit])
        
        return reranked[:limit]
    
    async def _rerank(
        self,
        query: str,
        results: List[Dict[str, Any]],
        context: Optional[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Rerank results based on learned patterns and context."""
        # Simple reranking: boost results that match context
        if context:
            for result in results:
                score = result.get("score", 0)
                # Boost if metadata matches context
                metadata = result.get("metadata", {})
                if any(k in metadata and metadata[k] == context.get(k) for k in context):
                    result["score"] = score * 1.2
        
        # Sort by score
        return sorted(results, key=lambda x: x.get("score", 0), reverse=True)
    
    async def _store_query(self, query: str, results: List[Dict[str, Any]]):
        """Store query for learning patterns."""
        await mongodb_manager.db.query_history.insert_one({
            "query": query,
            "results_count": len(results),
            "timestamp": datetime.utcnow(),
            "results": [r.get("_id") for r in results]
        })
    
    async def record_feedback(
        self,
        query_id: str,
        result_id: str,
        helpful: bool
    ):
        """Record user feedback to improve retrieval."""
        score = 1 if helpful else -1
        await mongodb_manager.db.feedback.insert_one({
            "query_id": query_id,
            "result_id": result_id,
            "helpful": helpful,
            "score": score,
            "timestamp": datetime.utcnow()
        })
        
        # Update result score based on feedback
        await mongodb_manager.db[settings.collection_name].update_one(
            {"_id": result_id},
            {"$inc": {"feedback_score": score}}
        )
    
    async def refine_query(self, original_query: str, failed_results: List[str]) -> str:
        """Refine query based on failed retrieval attempts."""
        # Analyze why results failed and adjust query
        # This is a simplified version - could use LLM for better refinement
        patterns = await mongodb_manager.get_recent_patterns("query_refinement", limit=5)
        
        # Simple keyword expansion based on patterns
        refined = original_query
        # In production, this would use LLM to understand context better
        
        return refined
    
    async def get_related_queries(self, query: str, limit: int = 5) -> List[str]:
        """Get similar queries that were successful."""
        query_embedding = embedding_service.embed_query(query)
        
        # Find similar queries from history
        similar_queries = await mongodb_manager.vector_search(
            query_embedding,
            limit=limit,
            filter_dict={"source": "query_history"}
        )
        
        return [q.get("query") for q in similar_queries if q.get("query")]


# Global instance
adaptive_retrieval = AdaptiveRetrieval()

