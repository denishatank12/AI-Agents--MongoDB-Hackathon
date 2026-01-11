"""Jira integration using MCP (Model Context Protocol)."""
from core.mcp_client import MCPClient, mcp_manager
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from config.settings import settings
import logging

logger = logging.getLogger(__name__)


class MCPJiraIntegration:
    """Jira integration via MCP server."""
    
    def __init__(self):
        self.client: Optional[MCPClient] = None
        self._setup_client()
    
    def _setup_client(self):
        """Set up MCP client for Jira."""
        # MCP Jira server command
        # Using npx to run an MCP Jira server (if available)
        # Or use a custom MCP server implementation
        command = [
            "npx", "-y", "@modelcontextprotocol/server-jira"
        ]
        
        env = {}
        if settings.jira_server:
            env["JIRA_SERVER"] = settings.jira_server
        if settings.jira_email:
            env["JIRA_EMAIL"] = settings.jira_email
        if settings.jira_api_token:
            env["JIRA_API_TOKEN"] = settings.jira_api_token
        
        self.client = MCPClient("jira", command, env)
        mcp_manager.register_client("jira", self.client)
    
    async def initialize(self):
        """Initialize the MCP connection."""
        if self.client:
            await self.client.connect()
    
    async def get_recent_tickets(
        self,
        jql: str = "ORDER BY updated DESC",
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Get recent tickets using JQL query via MCP."""
        if not self.client or not self.client.initialized:
            logger.warning("MCP Jira client not initialized")
            return []
        
        try:
            result = await self.client.call_tool(
                "search_issues",
                {
                    "jql": jql,
                    "maxResults": limit
                }
            )
            
            return result.get("issues", [])
            
        except Exception as e:
            logger.error(f"Error fetching tickets via MCP: {e}")
            return await self._fallback_get_tickets(jql, limit)
    
    async def _fallback_get_tickets(
        self,
        jql: str,
        limit: int
    ) -> List[Dict[str, Any]]:
        """Fallback method for getting tickets."""
        tool_names = [
            "jira_search",
            "search_issues",
            "get_issues",
            "jql_search"
        ]
        
        for tool_name in tool_names:
            if tool_name in self.client.get_available_tools():
                try:
                    result = await self.client.call_tool(
                        tool_name,
                        {
                            "jql": jql,
                            "maxResults": limit
                        }
                    )
                    return result.get("issues", [])
                except:
                    continue
        
        return []
    
    async def get_ticket_comments(self, ticket_key: str) -> List[Dict[str, Any]]:
        """Get comments for a ticket using MCP."""
        if not self.client or not self.client.initialized:
            return []
        
        try:
            result = await self.client.call_tool(
                "get_issue_comments",
                {
                    "issue_key": ticket_key
                }
            )
            
            return result.get("comments", [])
            
        except Exception as e:
            logger.error(f"Error fetching comments via MCP: {e}")
            return []
    
    async def get_user_tickets(
        self,
        username: str,
        status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Get tickets assigned to a user using MCP."""
        jql = f"assignee = {username}"
        if status:
            jql += f" AND status = {status}"
        return await self.get_recent_tickets(jql)


# Global instance
mcp_jira_integration = MCPJiraIntegration()


