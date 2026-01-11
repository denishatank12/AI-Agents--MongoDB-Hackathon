"""GitHub integration using MCP (Model Context Protocol)."""
from core.mcp_client import MCPClient, mcp_manager
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from config.settings import settings
import os
import logging

logger = logging.getLogger(__name__)


class MCPGitHubIntegration:
    """GitHub integration via MCP server."""
    
    def __init__(self):
        self.client: Optional[MCPClient] = None
        self._setup_client()
    
    def _setup_client(self):
        """Set up MCP client for GitHub."""
        # MCP GitHub server command
        # Using npx to run the official MCP GitHub server
        command = [
            "npx", "-y", "@modelcontextprotocol/server-github"
        ]
        
        env = {}
        if settings.github_token:
            env["GITHUB_PERSONAL_ACCESS_TOKEN"] = settings.github_token
        
        self.client = MCPClient("github", command, env)
        mcp_manager.register_client("github", self.client)
    
    async def initialize(self):
        """Initialize the MCP connection."""
        if self.client:
            await self.client.connect()
    
    async def get_recent_commits(
        self,
        repo_name: str,
        since: Optional[datetime] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Get recent commits from a repository using MCP."""
        if not self.client or not self.client.initialized:
            logger.warning("MCP GitHub client not initialized")
            return []
        
        # Get available tools
        available_tools = self.client.get_available_tools()
        logger.debug(f"Available MCP GitHub tools: {available_tools}")
        
        # Try to find a commit-related tool
        commit_tools = [t for t in available_tools if "commit" in t.lower()]
        
        if not commit_tools:
            logger.warning("No commit-related tools found in MCP GitHub server")
            return await self._fallback_get_commits(repo_name, since, limit)
        
        # Try each commit tool
        for tool_name in commit_tools:
            try:
                # Parse repo_name to get owner and repo if needed
                if "/" in repo_name:
                    owner, repo = repo_name.split("/", 1)
                else:
                    owner = settings.github_org or ""
                    repo = repo_name
                
                # Try different parameter formats
                param_variants = [
                    {"repository": repo_name, "since": since.isoformat() if since else None, "limit": limit},
                    {"owner": owner, "repo": repo, "since": since.isoformat() if since else None, "per_page": limit},
                    {"owner": owner, "repository": repo, "since": since.isoformat() if since else None, "limit": limit},
                ]
                
                for params in param_variants:
                    try:
                        result = await self.client.call_tool(tool_name, params)
                        logger.debug(f"Successfully called {tool_name} with params: {params}")
                        
                        # Try different result formats
                        if isinstance(result, dict):
                            commits = result.get("commits") or result.get("data") or result.get("content", [])
                            if isinstance(commits, list):
                                return commits
                            elif isinstance(commits, str):
                                # Sometimes result is a string representation
                                import json
                                try:
                                    commits = json.loads(commits)
                                    if isinstance(commits, list):
                                        return commits
                                except:
                                    pass
                        elif isinstance(result, list):
                            return result
                    except Exception as e:
                        logger.debug(f"Failed to call {tool_name} with params {params}: {e}")
                        continue
            except Exception as e:
                logger.debug(f"Error trying tool {tool_name}: {e}")
                continue
        
        # If all tools failed, try fallback
        logger.warning("All commit tools failed, trying fallback")
        return await self._fallback_get_commits(repo_name, since, limit)
    
    async def _fallback_get_commits(
        self,
        repo_name: str,
        since: Optional[datetime],
        limit: int
    ) -> List[Dict[str, Any]]:
        """Fallback method if MCP tool name differs."""
        if not self.client:
            return []
        
        # Try common MCP tool names
        tool_names = [
            "github_list_commits",
            "github_get_commits", 
            "get_repository_commits", 
            "list_commits",
            "get_commits"
        ]
        
        available_tools = self.client.get_available_tools()
        
        # Parse repo_name
        if "/" in repo_name:
            owner, repo = repo_name.split("/", 1)
        else:
            owner = settings.github_org or ""
            repo = repo_name
        
        for tool_name in tool_names:
            if tool_name in available_tools:
                try:
                    # Try different parameter combinations
                    param_sets = [
                        {"owner": owner, "repo": repo, "per_page": limit},
                        {"repository": repo_name, "limit": limit},
                        {"owner": owner, "repository": repo, "limit": limit},
                    ]
                    
                    if since:
                        for params in param_sets:
                            params["since"] = since.isoformat()
                    
                    for params in param_sets:
                        try:
                            result = await self.client.call_tool(tool_name, params)
                            if isinstance(result, dict):
                                return result.get("commits") or result.get("data") or []
                            elif isinstance(result, list):
                                return result
                        except Exception as e:
                            logger.debug(f"Fallback tool {tool_name} failed with params {params}: {e}")
                            continue
                except Exception as e:
                    logger.debug(f"Error in fallback tool {tool_name}: {e}")
                    continue
        
        logger.warning(f"Could not find working commit tool. Available tools: {available_tools}")
        return []
    
    async def get_recent_prs(
        self,
        repo_name: str,
        state: str = "all",
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Get recent pull requests using MCP."""
        if not self.client or not self.client.initialized:
            logger.warning("MCP GitHub client not initialized")
            return []
        
        # Get available tools
        available_tools = self.client.get_available_tools()
        logger.debug(f"Available MCP GitHub tools for PRs: {available_tools}")
        
        # Try to find a PR-related tool
        pr_tools = [t for t in available_tools if "pr" in t.lower() or "pull" in t.lower()]
        
        if not pr_tools:
            logger.warning("No PR-related tools found in MCP GitHub server")
            return await self._fallback_get_prs(repo_name, state, limit)
        
        # Try each PR tool
        for tool_name in pr_tools:
            try:
                # Parse repo_name
                if "/" in repo_name:
                    owner, repo = repo_name.split("/", 1)
                else:
                    owner = settings.github_org or ""
                    repo = repo_name
                
                # Try different parameter formats
                param_variants = [
                    {"repository": repo_name, "state": state, "limit": limit},
                    {"owner": owner, "repo": repo, "state": state, "per_page": limit},
                    {"owner": owner, "repository": repo, "state": state, "limit": limit},
                ]
                
                for params in param_variants:
                    try:
                        result = await self.client.call_tool(tool_name, params)
                        logger.debug(f"Successfully called {tool_name} with params: {params}")
                        
                        # Try different result formats
                        if isinstance(result, dict):
                            prs = result.get("pull_requests") or result.get("pullRequests") or result.get("data") or result.get("content", [])
                            if isinstance(prs, list):
                                return prs
                        elif isinstance(result, list):
                            return result
                    except Exception as e:
                        logger.debug(f"Failed to call {tool_name} with params {params}: {e}")
                        continue
            except Exception as e:
                logger.debug(f"Error trying PR tool {tool_name}: {e}")
                continue
        
        # If all tools failed, try fallback
        logger.warning("All PR tools failed, trying fallback")
        return await self._fallback_get_prs(repo_name, state, limit)
    
    async def _fallback_get_prs(
        self,
        repo_name: str,
        state: str,
        limit: int
    ) -> List[Dict[str, Any]]:
        """Fallback method for getting PRs."""
        if not self.client:
            return []
        
        tool_names = [
            "github_list_pull_requests",
            "github_get_prs", 
            "get_pull_requests", 
            "list_pull_requests",
            "github_list_prs"
        ]
        
        available_tools = self.client.get_available_tools()
        
        # Parse repo_name
        if "/" in repo_name:
            owner, repo = repo_name.split("/", 1)
        else:
            owner = settings.github_org or ""
            repo = repo_name
        
        for tool_name in tool_names:
            if tool_name in available_tools:
                try:
                    # Try different parameter combinations
                    param_sets = [
                        {"owner": owner, "repo": repo, "state": state, "per_page": limit},
                        {"repository": repo_name, "state": state, "limit": limit},
                        {"owner": owner, "repository": repo, "state": state, "limit": limit},
                    ]
                    
                    for params in param_sets:
                        try:
                            result = await self.client.call_tool(tool_name, params)
                            if isinstance(result, dict):
                                return result.get("pull_requests") or result.get("data") or []
                            elif isinstance(result, list):
                                return result
                        except Exception as e:
                            logger.debug(f"Fallback PR tool {tool_name} failed with params {params}: {e}")
                            continue
                except Exception as e:
                    logger.debug(f"Error in fallback PR tool {tool_name}: {e}")
                    continue
        
        logger.warning(f"Could not find working PR tool. Available tools: {available_tools}")
        return []
    
    async def get_repository_list(self) -> List[str]:
        """Get list of repositories using MCP."""
        if not self.client or not self.client.initialized:
            logger.warning("MCP GitHub client not initialized")
            return []
        
        try:
            available_tools = self.client.get_available_tools()
            logger.debug(f"Available tools for repository list: {available_tools}")
            
            # Try repository-related tools
            repo_tools = [t for t in available_tools if "repo" in t.lower() or "repository" in t.lower()]
            
            for tool_name in repo_tools:
                try:
                    # Try different parameter formats
                    param_variants = [
                        {},
                        {"owner": settings.github_org or ""},
                        {"organization": settings.github_org or ""},
                    ]
                    
                    for params in param_variants:
                        try:
                            result = await self.client.call_tool(tool_name, params)
                            logger.debug(f"Repository tool {tool_name} returned: {type(result)}")
                            
                            # Try different result formats
                            if isinstance(result, dict):
                                repos = result.get("repositories") or result.get("data") or result.get("content", [])
                                if isinstance(repos, list):
                                    # Extract repo names if they're objects
                                    repo_names = []
                                    for repo in repos:
                                        if isinstance(repo, str):
                                            repo_names.append(repo)
                                        elif isinstance(repo, dict):
                                            # Try common field names
                                            name = repo.get("name") or repo.get("full_name") or repo.get("repository")
                                            if name:
                                                repo_names.append(name)
                                    return repo_names
                            elif isinstance(result, list):
                                # Extract names from list of objects
                                repo_names = []
                                for repo in result:
                                    if isinstance(repo, str):
                                        repo_names.append(repo)
                                    elif isinstance(repo, dict):
                                        name = repo.get("name") or repo.get("full_name") or repo.get("repository")
                                        if name:
                                            repo_names.append(name)
                                return repo_names
                        except Exception as e:
                            logger.debug(f"Failed to call {tool_name} with params {params}: {e}")
                            continue
                except Exception as e:
                    logger.debug(f"Error trying repository tool {tool_name}: {e}")
                    continue
            
            # Try resources
            resources = self.client.get_available_resources()
            repo_resources = [r for r in resources if "repository" in r.lower() or "repo" in r.lower()]
            
            for resource_uri in repo_resources:
                try:
                    result = await self.client.get_resource(resource_uri)
                    if isinstance(result, dict):
                        repos = result.get("repositories") or result.get("data") or []
                        if isinstance(repos, list):
                            return [r if isinstance(r, str) else r.get("name", "") for r in repos]
                except Exception as e:
                    logger.debug(f"Error getting resource {resource_uri}: {e}")
                    continue
            
            logger.warning(f"Could not get repository list. Available tools: {available_tools}, Resources: {resources}")
            return []
            
        except Exception as e:
            logger.error(f"Error getting repository list via MCP: {e}")
            import traceback
            logger.debug(traceback.format_exc())
            return []


# Global instance
mcp_github_integration = MCPGitHubIntegration()


