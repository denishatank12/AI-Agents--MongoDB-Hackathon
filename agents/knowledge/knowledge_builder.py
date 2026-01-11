"""Knowledge graph builder agent."""
from agents.base_agent import BaseAgent
from core.mongodb import mongodb_manager
from config.settings import settings
from typing import Dict, Any, Optional
from datetime import datetime


class KnowledgeGraphBuilder(BaseAgent):
    """Agent that builds and maintains the knowledge graph."""
    
    def __init__(self):
        super().__init__("knowledge_builder", "knowledge_management")
        self.skills = ["build_graph", "update_relationships", "find_experts"]
    
    async def _execute(
        self,
        task_data: Dict[str, Any],
        context: Optional[Dict[str, Any]],
        previous_state: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Build or update knowledge graph."""
        task_type = task_data.get("type", "analyze_relationships")
        
        if task_type == "analyze_relationships":
            return await self._analyze_relationships()
        elif task_type == "find_experts":
            domain = task_data.get("domain")
            return await self._find_experts(domain)
        elif task_type == "map_dependencies":
            return await self._map_dependencies()
        
        return {"status": "unknown_task"}
    
    async def _analyze_relationships(self) -> Dict[str, Any]:
        """Analyze and update relationships in knowledge graph."""
        # Query recent data to build relationships
        # This is simplified - in production would use graph algorithms
        
        # Find developers with most commits
        commits = await mongodb_manager.db[settings.collection_name].find(
            {"source": "github_commit"}
        ).limit(100).to_list(length=100)
        
        developer_stats = {}
        for commit in commits:
            author = commit.get("metadata", {}).get("author")
            if author:
                developer_stats[author] = developer_stats.get(author, 0) + 1
        
        # Update knowledge graph with expertise
        for developer, count in developer_stats.items():
            await mongodb_manager.save_knowledge_entity(
                entity_type="developer",
                entity_id=developer,
                properties={"commit_count": count},
                relationships=[]
            )
        
        return {
            "relationships_analyzed": len(developer_stats),
            "top_contributors": sorted(
                developer_stats.items(),
                key=lambda x: x[1],
                reverse=True
            )[:10]
        }
    
    async def _find_experts(self, domain: str) -> Dict[str, Any]:
        """Find experts in a specific domain."""
        # Search for experts based on domain keywords
        # This would use vector search in production
        
        # Simplified: search by labels, keywords in commits/PRs
        query = {"metadata": {"$regex": domain, "$options": "i"}}
        
        results = await mongodb_manager.db[settings.collection_name].find(
            query
        ).limit(50).to_list(length=50)
        
        expert_scores = {}
        for result in results:
            author = result.get("metadata", {}).get("author")
            if author:
                expert_scores[author] = expert_scores.get(author, 0) + 1
        
        experts = sorted(
            expert_scores.items(),
            key=lambda x: x[1],
            reverse=True
        )[:10]
        
        return {
            "domain": domain,
            "experts": [{"name": name, "score": score} for name, score in experts]
        }
    
    async def _map_dependencies(self) -> Dict[str, Any]:
        """Map system dependencies from code and tickets."""
        # Analyze PRs and tickets to find dependencies
        # This is simplified - would use code analysis in production
        
        return {
            "dependencies_mapped": 0,
            "status": "simplified_implementation"
        }

