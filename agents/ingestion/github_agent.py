"""GitHub data ingestion agent - uses dynamic intent-based requests."""
from agents.base_agent import BaseAgent
from integrations.dynamic_integration import dynamic_github
from integrations.github import github_integration  # Fallback
from integrations.mcp_github import mcp_github_integration  # MCP integration
from core.mongodb import mongodb_manager
from core.embeddings import embedding_service
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
import asyncio


class GitHubIngestionAgent(BaseAgent):
    """Agent that continuously ingests data from GitHub."""
    
    def __init__(self):
        super().__init__("github_ingestion", "data_ingestion")
        self.skills = ["github_commits", "github_prs", "github_patterns"]
        self.last_ingestion = {}
    
    async def _execute(
        self,
        task_data: Dict[str, Any],
        context: Optional[Dict[str, Any]],
        previous_state: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Ingest GitHub data."""
        repos = task_data.get("repos", [])
        if not repos:
            # Try MCP first, fallback to direct API
            try:
                repos = await mcp_github_integration.get_repository_list()
            except Exception:
                repos = await github_integration.get_repository_list()
        
        ingested_data = {
            "commits": [],
            "prs": [],
            "patterns": []
        }
        
        for repo in repos:
            # Get commits since last ingestion
            since = self.last_ingestion.get(repo, datetime.utcnow() - timedelta(days=7))
            
            # Try MCP first, fallback to direct API
            try:
                commits = await mcp_github_integration.get_recent_commits(repo, since=since)
                prs = await mcp_github_integration.get_recent_prs(repo)
            except Exception as e:
                # Fallback to direct API integration
                commits = await github_integration.get_recent_commits(repo, since=since)
                prs = await github_integration.get_recent_prs(repo)
            
            ingested_data["commits"].extend(commits)
            ingested_data["prs"].extend(prs)
            
            # Store and embed data
            for commit in commits:
                await self._store_commit(repo, commit)
            
            for pr in prs:
                await self._store_pr(repo, pr)
            
            # Update last ingestion time
            self.last_ingestion[repo] = datetime.utcnow()
        
        return {
            "ingested": {
                "commits": len(ingested_data["commits"]),
                "prs": len(ingested_data["prs"])
            },
            "repos": repos
        }
    
    async def _store_commit(self, repo: str, commit: Dict[str, Any]):
        """Store commit with embedding."""
        text = f"{commit['message']} by {commit['author']}"
        
        # Generate embedding
        embedding = embedding_service.embed_text(text)
        
        # Store in MongoDB
        await mongodb_manager.save_embedding(
            text=text,
            embedding=embedding,
            source="github_commit",
            metadata={
                "repo": repo,
                "sha": commit["sha"],
                "author": commit["author"],
                "date": commit["date"],
                "url": commit["url"],
                "files": commit["files"]
            }
        )
        
        # Update knowledge graph
        await mongodb_manager.save_knowledge_entity(
            entity_type="developer",
            entity_id=commit["author"],
            properties={"name": commit["author"]},
            relationships=[{
                "type": "committed",
                "target": commit["sha"],
                "repo": repo
            }]
        )
    
    async def _store_pr(self, repo: str, pr: Dict[str, Any]):
        """Store PR with embedding."""
        text = f"{pr['title']}\n{pr.get('body', '')}"
        
        # Generate embedding
        embedding = embedding_service.embed_text(text)
        
        # Store in MongoDB
        await mongodb_manager.save_embedding(
            text=text,
            embedding=embedding,
            source="github_pr",
            metadata={
                "repo": repo,
                "number": pr["number"],
                "author": pr["author"],
                "state": pr["state"],
                "url": pr["url"],
                "labels": pr["labels"]
            }
        )
        
        # Update knowledge graph
        await mongodb_manager.save_knowledge_entity(
            entity_type="developer",
            entity_id=pr["author"],
            properties={"name": pr["author"]},
            relationships=[{
                "type": "created_pr",
                "target": pr["number"],
                "repo": repo
            }]
        )

