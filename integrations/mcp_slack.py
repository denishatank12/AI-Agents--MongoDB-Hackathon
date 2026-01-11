"""Slack integration using MCP (Model Context Protocol)."""
from core.mcp_client import MCPClient, mcp_manager
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from config.settings import settings
import logging

logger = logging.getLogger(__name__)


class MCPSlackIntegration:
    """Slack integration via MCP server."""
    
    def __init__(self):
        self.client: Optional[MCPClient] = None
        self._setup_client()
    
    def _setup_client(self):
        """Set up MCP client for Slack."""
        # MCP Slack server command
        # Using npx to run an MCP Slack server (if available)
        # Or use a custom MCP server implementation
        command = [
            "npx", "-y", "@modelcontextprotocol/server-slack"
        ]
        
        env = {}
        if settings.slack_bot_token:
            env["SLACK_BOT_TOKEN"] = settings.slack_bot_token
        if settings.slack_app_token:
            env["SLACK_APP_TOKEN"] = settings.slack_app_token
        
        self.client = MCPClient("slack", command, env)
        mcp_manager.register_client("slack", self.client)
    
    async def initialize(self):
        """Initialize the MCP connection."""
        if self.client:
            await self.client.connect()
    
    async def get_recent_messages(
        self,
        channel: str,
        since: Optional[datetime] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Get recent messages from a channel using MCP."""
        if not self.client or not self.client.initialized:
            logger.warning("MCP Slack client not initialized")
            return []
        
        try:
            result = await self.client.call_tool(
                "get_channel_messages",
                {
                    "channel": channel,
                    "oldest": since.timestamp() if since else None,
                    "limit": limit
                }
            )
            
            return result.get("messages", [])
            
        except Exception as e:
            logger.error(f"Error fetching messages via MCP: {e}")
            return await self._fallback_get_messages(channel, since, limit)
    
    async def _fallback_get_messages(
        self,
        channel: str,
        since: Optional[datetime],
        limit: int
    ) -> List[Dict[str, Any]]:
        """Fallback method for getting messages."""
        tool_names = [
            "slack_get_messages",
            "get_messages",
            "read_channel_history",
            "conversations_history"
        ]
        
        for tool_name in tool_names:
            if tool_name in self.client.get_available_tools():
                try:
                    result = await self.client.call_tool(
                        tool_name,
                        {
                            "channel_id": channel,
                            "oldest": since.timestamp() if since else None,
                            "limit": limit
                        }
                    )
                    return result.get("messages", [])
                except:
                    continue
        
        return []
    
    async def send_message(
        self,
        channel: str,
        text: str,
        thread_ts: Optional[str] = None
    ) -> bool:
        """Send a message to a channel using MCP."""
        if not self.client or not self.client.initialized:
            return False
        
        try:
            result = await self.client.call_tool(
                "send_message",
                {
                    "channel": channel,
                    "text": text,
                    "thread_ts": thread_ts
                }
            )
            
            return result.get("ok", False)
            
        except Exception as e:
            logger.error(f"Error sending message via MCP: {e}")
            return False
    
    async def get_user_info(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get user information using MCP."""
        if not self.client or not self.client.initialized:
            return None
        
        try:
            result = await self.client.call_tool(
                "get_user_info",
                {
                    "user": user_id
                }
            )
            
            return result.get("user")
            
        except Exception as e:
            logger.error(f"Error getting user info via MCP: {e}")
            return None
    
    async def get_channels(self) -> List[Dict[str, Any]]:
        """Get list of channels using MCP."""
        if not self.client or not self.client.initialized:
            return []
        
        try:
            # Try as resource first
            resources = self.client.get_available_resources()
            channel_resources = [r for r in resources if "channel" in r.lower()]
            
            if channel_resources:
                result = await self.client.get_resource(channel_resources[0])
                return result.get("channels", [])
            
            # Or use tool
            if "list_channels" in self.client.get_available_tools():
                result = await self.client.call_tool("list_channels", {})
                return result.get("channels", [])
            
            return []
            
        except Exception as e:
            logger.error(f"Error getting channels via MCP: {e}")
            return []


# Global instance
mcp_slack_integration = MCPSlackIntegration()


