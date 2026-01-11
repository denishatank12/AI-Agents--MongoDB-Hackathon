"""Slack data ingestion agent."""
from agents.base_agent import BaseAgent
from integrations.mcp_slack import mcp_slack_integration
from integrations.slack import slack_integration  # Fallback
from core.mongodb import mongodb_manager
from core.embeddings import embedding_service
from typing import Dict, Any, Optional
from datetime import datetime, timedelta


class SlackIngestionAgent(BaseAgent):
    """Agent that continuously ingests data from Slack."""
    
    def __init__(self):
        super().__init__("slack_ingestion", "data_ingestion")
        self.skills = ["slack_messages", "slack_discussions"]
        self.last_ingestion = {}
    
    async def _execute(
        self,
        task_data: Dict[str, Any],
        context: Optional[Dict[str, Any]],
        previous_state: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Ingest Slack messages."""
        channels = task_data.get("channels", [])
        if not channels:
            # Try MCP first, fallback to direct API
            try:
                channel_list = await mcp_slack_integration.get_channels()
                channels = [c.get("id") or c.get("name") for c in channel_list]
            except Exception:
                channel_list = await slack_integration.get_channels()
                channels = [c["id"] for c in channel_list]
        
        ingested_messages = []
        
        for channel in channels:
            # Get messages since last ingestion
            since = self.last_ingestion.get(channel, datetime.utcnow() - timedelta(days=7))
            
            # Try MCP first, fallback to direct API
            try:
                messages = await mcp_slack_integration.get_recent_messages(channel, since=since)
            except Exception:
                messages = await slack_integration.get_recent_messages(channel, since=since)
            
            ingested_messages.extend(messages)
            
            # Store messages
            for msg in messages:
                await self._store_message(channel, msg)
            
            # Update last ingestion time
            self.last_ingestion[channel] = datetime.utcnow()
        
        return {
            "ingested": len(ingested_messages),
            "channels": len(channels)
        }
    
    async def _store_message(self, channel: str, message: Dict[str, Any]):
        """Store Slack message with embedding."""
        text = message.get("text", "")
        if not text:
            return
        
        # Generate embedding
        embedding = embedding_service.embed_text(text)
        
        # Get user info
        user_info = None
        if message.get("user"):
            # Try MCP first, fallback to direct API
            try:
                user_info = await mcp_slack_integration.get_user_info(message["user"])
            except Exception:
                user_info = await slack_integration.get_user_info(message["user"])
        
        # Store in MongoDB
        await mongodb_manager.save_embedding(
            text=text,
            embedding=embedding,
            source="slack_message",
            metadata={
                "channel": channel,
                "user": message.get("user"),
                "user_name": user_info.get("name") if user_info else None,
                "ts": message["ts"],
                "thread_ts": message.get("thread_ts")
            }
        )
        
        # Update knowledge graph if user info available
        if user_info:
            await mongodb_manager.save_knowledge_entity(
                entity_type="team_member",
                entity_id=user_info["id"],
                properties={
                    "name": user_info.get("real_name") or user_info["name"],
                    "email": user_info.get("email")
                },
                relationships=[{
                    "type": "posted_in",
                    "target": channel,
                    "timestamp": message["ts"]
                }]
            )

