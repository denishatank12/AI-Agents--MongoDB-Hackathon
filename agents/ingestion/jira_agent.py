"""Jira data ingestion agent."""
from agents.base_agent import BaseAgent
from integrations.mcp_jira import mcp_jira_integration
from integrations.jira import jira_integration  # Fallback
from core.mongodb import mongodb_manager
from core.embeddings import embedding_service
from typing import Dict, Any, Optional
from datetime import datetime, timedelta


class JiraIngestionAgent(BaseAgent):
    """Agent that continuously ingests data from Jira."""
    
    def __init__(self):
        super().__init__("jira_ingestion", "data_ingestion")
        self.skills = ["jira_tickets", "jira_patterns"]
        self.last_ingestion = None
    
    async def _execute(
        self,
        task_data: Dict[str, Any],
        context: Optional[Dict[str, Any]],
        previous_state: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Ingest Jira tickets."""
        jql = task_data.get("jql", "ORDER BY updated DESC")
        limit = task_data.get("limit", 50)
        
        # Try MCP first, fallback to direct API
        try:
            tickets = await mcp_jira_integration.get_recent_tickets(jql, limit)
        except Exception:
            tickets = await jira_integration.get_recent_tickets(jql, limit)
        
        ingested_count = 0
        for ticket in tickets:
            await self._store_ticket(ticket)
            ingested_count += 1
        
        return {
            "ingested": ingested_count,
            "tickets": [t["key"] for t in tickets]
        }
    
    async def _store_ticket(self, ticket: Dict[str, Any]):
        """Store Jira ticket with embedding."""
        text = f"{ticket['summary']}\n{ticket.get('description', '')}"
        
        # Generate embedding
        embedding = embedding_service.embed_text(text)
        
        # Store in MongoDB
        await mongodb_manager.save_embedding(
            text=text,
            embedding=embedding,
            source="jira_ticket",
            metadata={
                "key": ticket["key"],
                "status": ticket["status"],
                "assignee": ticket["assignee"],
                "reporter": ticket["reporter"],
                "issue_type": ticket["issue_type"],
                "priority": ticket["priority"],
                "labels": ticket["labels"]
            }
        )
        
        # Update knowledge graph
        if ticket.get("assignee"):
            await mongodb_manager.save_knowledge_entity(
                entity_type="team_member",
                entity_id=ticket["assignee"],
                properties={"name": ticket["assignee"]},
                relationships=[{
                    "type": "assigned_to",
                    "target": ticket["key"],
                    "status": ticket["status"]
                }]
            )

