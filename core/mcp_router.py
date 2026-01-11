"""Dynamic MCP tool router that discovers and calls tools based on intent."""
from typing import Dict, Any, List, Optional
from core.mcp_client import mcp_manager, MCPClient
from langchain_ollama import ChatOllama
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from pydantic import BaseModel, Field
from config.settings import settings
import logging
import json

logger = logging.getLogger(__name__)


class MCPRouter:
    """Routes requests to appropriate MCP tools dynamically."""
    
    def __init__(self):
        self.llm = ChatOllama(
            model=settings.ollama_model,
            base_url=settings.ollama_base_url,
            temperature=0.0,  # Deterministic
            format="json"  # Force JSON output
        )
        self.tool_cache: Dict[str, List[Dict[str, Any]]] = {}
    
    async def discover_tools(self, server_name: str) -> List[Dict[str, Any]]:
        """Discover all available tools from an MCP server."""
        if server_name in self.tool_cache:
            return self.tool_cache[server_name]
        
        client = mcp_manager.get_client(server_name)
        if not client or not client.initialized:
            return []
        
        tools = []
        for tool_name in client.get_available_tools():
            tool_info = client.tools.get(tool_name, {})
            tools.append({
                "name": tool_name,
                "description": tool_info.get("description", ""),
                "inputSchema": tool_info.get("inputSchema", {})
            })
        
        self.tool_cache[server_name] = tools
        return tools
    
    async def find_tool(
        self,
        server_name: str,
        intent: str,
        context: Optional[Dict[str, Any]] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Find the best tool for a given intent.
        
        Args:
            server_name: MCP server name (e.g., "github", "slack", "jira")
            intent: Natural language description of what to do
            context: Additional context for tool selection
        
        Returns:
            Tool info with name and parameters, or None if not found
        """
        logger.info(f"[MCP_ROUTER] {server_name}: Finding tool for intent: '{intent}'")
        tools = await self.discover_tools(server_name)
        logger.info(f"[MCP_ROUTER] {server_name}: Discovered {len(tools)} tools")
        if not tools:
            logger.warning(f"[MCP_ROUTER] {server_name}: No tools available")
            return None
        
        # Use LLM to match intent to tool
        tool_descriptions = "\n".join([
            f"- {t['name']}: {t.get('description', 'No description')}"
            for t in tools
        ])
        
        # Define Pydantic model for structured output
        class ToolSelection(BaseModel):
            tool_name: str = Field(description="Exact name of the tool to use")
            parameters: Dict[str, Any] = Field(default_factory=dict, description="Parameters for the tool")
            confidence: float = Field(default=0.5, description="Confidence score 0-1")
        
        # Create parser
        parser = PydanticOutputParser(pydantic_object=ToolSelection)
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a tool selector. Given a user intent and available tools, 
            select the best tool and determine its parameters.
            
            Available tools:
            {tools}
            
            {format_instructions}"""),
            ("human", "Intent: {intent}\nContext: {context}")
        ]).partial(format_instructions=parser.get_format_instructions())
        
        chain = prompt | self.llm | parser
        
        try:
            logger.info(f"[MCP_ROUTER] {server_name}: Calling LLM to match intent to tool...")
            # Get structured output
            result = await chain.ainvoke({
                "tools": tool_descriptions,
                "intent": intent,
                "context": json.dumps(context or {})
            })
            logger.info(f"[MCP_ROUTER] {server_name}: LLM returned tool selection")
            
            # Convert Pydantic model to dict
            result_dict = result.dict() if hasattr(result, 'dict') else result.model_dump()
            tool_name = result_dict.get("tool_name")
            
            # Find the actual tool
            tool = next((t for t in tools if t["name"] == tool_name), None)
            if tool:
                return {
                    "tool": tool,
                    "parameters": result_dict.get("parameters", {}),
                    "confidence": result_dict.get("confidence", 0.5)
                }
        except Exception as e:
            logger.warning(f"Error parsing tool selection: {e}")
            import traceback
            logger.debug(traceback.format_exc())
        
        # Fallback: simple keyword matching
        return await self._fallback_tool_match(intent, tools, context)
    
    async def _fallback_tool_match(
        self,
        intent: str,
        tools: List[Dict[str, Any]],
        context: Optional[Dict[str, Any]]
    ) -> Optional[Dict[str, Any]]:
        """Fallback tool matching using keywords."""
        # Handle dict intents (extract action string)
        if isinstance(intent, dict):
            intent = intent.get('action', str(intent))
        
        intent_lower = str(intent).lower()
        
        # Simple keyword matching
        for tool in tools:
            tool_name = tool["name"].lower()
            description = tool.get("description", "").lower()
            
            # Check if intent keywords match tool
            keywords = intent_lower.split()
            matches = sum(1 for kw in keywords if kw in tool_name or kw in description)
            
            if matches > 0:
                # Try to extract parameters from intent/context
                params = self._extract_parameters(intent, tool.get("inputSchema", {}), context)
                return {
                    "tool": tool,
                    "parameters": params,
                    "confidence": matches / len(keywords) if keywords else 0.5
                }
        
        return None
    
    def _extract_parameters(
        self,
        intent: str,
        schema: Dict[str, Any],
        context: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Extract parameters from intent and context based on schema."""
        params = {}
        properties = schema.get("properties", {})
        
        # Use context if available
        if context:
            for param_name in properties.keys():
                if param_name in context:
                    params[param_name] = context[param_name]
        
        # Try to extract from intent (simple keyword extraction)
        intent_lower = intent.lower()
        
        # Common parameter patterns
        if "user" in intent_lower or "username" in intent_lower:
            # Try to find username in intent
            words = intent.split()
            for i, word in enumerate(words):
                if word.lower() in ["user", "username", "for"] and i + 1 < len(words):
                    params["user"] = words[i + 1]
                    break
        
        if "repo" in intent_lower or "repository" in intent_lower:
            words = intent.split()
            for i, word in enumerate(words):
                if word.lower() in ["repo", "repository", "in"] and i + 1 < len(words):
                    params["repository"] = words[i + 1]
                    break
        
        if "channel" in intent_lower:
            words = intent.split()
            for i, word in enumerate(words):
                if word.lower() == "channel" and i + 1 < len(words):
                    params["channel"] = words[i + 1]
                    break
        
        return params
    
    async def execute_intent(
        self,
        server_name: str,
        intent: str,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Execute an intent by finding and calling the appropriate MCP tool.
        
        Args:
            server_name: MCP server name
            intent: Natural language description of what to do
            context: Additional context for execution
        
        Returns:
            Result from the MCP tool call
        """
        logger.info(f"[MCP_ROUTER] {server_name}: execute_intent called for: '{intent}'")
        # Find the right tool
        tool_match = await self.find_tool(server_name, intent, context)
        logger.info(f"[MCP_ROUTER] {server_name}: Tool match result: {tool_match is not None}")
        
        if not tool_match or tool_match["confidence"] < 0.3:
            return {
                "success": False,
                "error": f"No suitable tool found for intent: {intent}",
                "available_tools": [t["name"] for t in await self.discover_tools(server_name)]
            }
        
        tool = tool_match["tool"]
        parameters = tool_match["parameters"]
        
        # Call the tool
        try:
            client = mcp_manager.get_client(server_name)
            if not client:
                return {"success": False, "error": f"MCP server {server_name} not available"}
            
            result = await client.call_tool(tool["name"], parameters)
            
            return {
                "success": True,
                "tool": tool["name"],
                "result": result,
                "confidence": tool_match["confidence"]
            }
            
        except Exception as e:
            logger.error(f"Error executing tool {tool['name']}: {e}")
            return {
                "success": False,
                "error": str(e),
                "tool": tool["name"]
            }
    
    async def execute_multi_intent(
        self,
        intents: List[Dict[str, str]],
        context: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Execute multiple intents across different servers.
        
        Args:
            intents: List of {"server": "github", "intent": "get PRs for user X"}
            context: Shared context
        
        Returns:
            List of results
        """
        results = []
        for intent_spec in intents:
            server = intent_spec.get("server")
            intent = intent_spec.get("intent")
            
            if not server or not intent:
                continue
            
            result = await self.execute_intent(server, intent, context)
            results.append({
                "server": server,
                "intent": intent,
                **result
            })
        
        return results


# Global router instance
mcp_router = MCPRouter()

