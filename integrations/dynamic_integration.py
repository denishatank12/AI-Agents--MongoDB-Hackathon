"""Dynamic integration wrapper that uses MCP router for intent-based requests."""
from typing import Dict, Any, List, Optional
from core.mcp_router import mcp_router
from datetime import datetime
import logging
import json

logger = logging.getLogger(__name__)


class DynamicIntegration:
    """Dynamic integration that routes requests to MCP tools based on intent."""
    
    def __init__(self, server_name: str):
        """
        Initialize dynamic integration.
        
        Args:
            server_name: Name of the MCP server (e.g., "github", "slack", "jira")
        """
        self.server_name = server_name
    
    async def request(
        self,
        intent: str,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Make a request using natural language intent.
        
        Args:
            intent: What you want to do (e.g., "get PRs for user john", "get recent commits in repo X", "list channels")
            context: Additional context (e.g., {"user": "john", "repo": "myrepo"})
        
        Returns:
            Result from the MCP tool or direct API fallback
        """
        # Handle dict intents (extract action string)
        if isinstance(intent, dict):
            intent_str = intent.get('action', str(intent))
            # Merge intent parameters with context
            if context is None:
                context = {}
            context = {**context, **intent.get('parameters', {})}
            # Normalize parameter names
            if 'repository_name' in context:
                context['repo_name'] = context.pop('repository_name')
            if 'repository' in context:
                context['repo_name'] = context.pop('repository')
            intent = intent_str
        else:
            intent_str = str(intent)
        
        logger.info(f"[DYNAMIC_INTEGRATION] {self.server_name}: request() called with intent: '{intent}', context: {context}")
        
        # Try MCP first with timeout
        try:
            logger.info(f"[DYNAMIC_INTEGRATION] {self.server_name}: Trying MCP router first...")
            import asyncio
            try:
                result = await asyncio.wait_for(
                    mcp_router.execute_intent(self.server_name, intent, context),
                    timeout=10.0  # 10 second timeout
                )
                logger.info(f"[DYNAMIC_INTEGRATION] {self.server_name}: MCP router result: success={result.get('success')}")
                if result.get("success"):
                    return result
            except asyncio.TimeoutError:
                logger.warning(f"[DYNAMIC_INTEGRATION] {self.server_name}: MCP router timed out after 10s, falling back to direct API")
        except Exception as e:
            logger.warning(f"[DYNAMIC_INTEGRATION] {self.server_name}: MCP router failed: {e}", exc_info=True)
        
        # Fallback to direct API if MCP fails
        logger.info(f"[DYNAMIC_INTEGRATION] {self.server_name}: Falling back to direct API...")
        return await self._fallback_request(intent, context)
    
    def _discover_available_methods(self) -> List[Dict[str, Any]]:
        """Dynamically discover available methods from the integration class."""
        methods = []
        
        try:
            if self.server_name == "slack":
                from integrations.slack import slack_integration
                integration = slack_integration
            elif self.server_name == "github":
                from integrations.github import github_integration
                integration = github_integration
            elif self.server_name == "jira":
                from integrations.jira import jira_integration
                integration = jira_integration
            else:
                return []
            
            # Discover all async methods (excluding private methods and special methods)
            import inspect
            for name, method in inspect.getmembers(integration, predicate=inspect.iscoroutinefunction):
                if not name.startswith('_'):
                    # Get method signature for parameter info
                    sig = inspect.signature(method)
                    params = {}
                    for param_name, param in sig.parameters.items():
                        if param_name != 'self':
                            params[param_name] = {
                                "type": str(param.annotation) if param.annotation != inspect.Parameter.empty else "Any",
                                "default": param.default if param.default != inspect.Parameter.empty else None,
                                "required": param.default == inspect.Parameter.empty
                            }
                    
                    # Get docstring for description
                    doc = inspect.getdoc(method) or ""
                    
                    methods.append({
                        "name": name,
                        "description": doc.split('\n')[0] if doc else f"{name} method",
                        "parameters": params
                    })
        except Exception as e:
            logger.warning(f"[DYNAMIC_INTEGRATION] Error discovering methods: {e}")
        
        return methods
    
    async def _fallback_request(
        self,
        intent: str,
        context: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Fallback to direct API integration using LLM to determine action dynamically."""
        from langchain_ollama import ChatOllama
        from langchain_core.prompts import ChatPromptTemplate
        from langchain_core.output_parsers import PydanticOutputParser
        from pydantic import BaseModel, Field
        from config.settings import settings
        import json
        import inspect
        
        # Dynamically discover available methods
        logger.info(f"[DYNAMIC_INTEGRATION] {self.server_name}: Starting method discovery...")
        methods = self._discover_available_methods()
        logger.info(f"[DYNAMIC_INTEGRATION] {self.server_name}: Method discovery complete, found {len(methods)} methods")
        
        if not methods:
            logger.warning(f"[DYNAMIC_INTEGRATION] {self.server_name}: No methods discovered")
            return {"success": False, "error": f"No available methods found for {self.server_name}"}
        
        method_names = [m["name"] for m in methods]
        method_descriptions = "\n".join([
            f"- {m['name']}: {m['description']} (params: {', '.join(m['parameters'].keys())})"
            for m in methods
        ])
        
        logger.info(f"[DYNAMIC_INTEGRATION] {self.server_name}: Discovered {len(methods)} methods: {method_names}")
        
        # Use LLM with structured output and deterministic settings
        llm = ChatOllama(
            model=settings.ollama_model, 
            base_url=settings.ollama_base_url, 
            temperature=0.0,  # Deterministic
            format="json"  # Force JSON output
        )
        
        context_str = json.dumps(context or {})
        
        # Define Pydantic model for structured output
        class MethodDecision(BaseModel):
            method: str = Field(description="Exact method name to call (e.g., 'get_channels', 'get_recent_messages')")
            parameters: Dict[str, Any] = Field(default_factory=dict, description="Parameters for the method (e.g., {'channel': 'project-product'})")
        
        # Create parser (but we'll parse manually, not use in chain)
        parser = PydanticOutputParser(pydantic_object=MethodDecision)
        
        # Build system message - avoid curly braces in examples to prevent LangChain template variable issues
        system_msg = f"""You are determining which API method to call for {self.server_name}.
Available methods:
{method_descriptions}

Return ONLY a JSON object with two fields:
1. method: exact method name from the list above (as a string)
2. parameters: object with parameters extracted from the intent (as an object/dict)

Return ONLY valid JSON, no schema, no explanation, just the JSON object.

Example format:
method: "get_channels"
parameters: empty object if no parameters needed"""
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", system_msg),
            ("human", """Intent: {intent}
Context: {context}

Return JSON only:""")
        ])
        
        try:
            logger.info(f"[DYNAMIC_INTEGRATION] {self.server_name}: Analyzing intent: {intent}")
            # Get raw response (don't use parser in chain - parse manually)
            raw_response = await (prompt | llm).ainvoke({"intent": intent, "context": context_str})
            response_text = raw_response.content if hasattr(raw_response, 'content') else str(raw_response)
            
            logger.debug(f"[DYNAMIC_INTEGRATION] {self.server_name}: Raw response: {response_text[:300]}")
            
            # Clean up response
            import re
            if "```json" in response_text:
                response_text = response_text.split("```json")[1].split("```")[0].strip()
            elif "```" in response_text:
                response_text = response_text.split("```")[1].split("```")[0].strip()
            
            # Extract JSON object (not schema) - look for actual data (method or action field)
            json_match = re.search(r'\{"(method|action)"[^}]*\}', response_text, re.DOTALL)
            if json_match:
                response_text = json_match.group(0)
            
            # Parse JSON
            try:
                decision = json.loads(response_text)
                # Handle both "method" and "action" fields
                if "method" not in decision and "action" in decision:
                    # Map action to method name
                    action = decision.get("action", "").lower().replace(" ", "_").replace("-", "_")
                    # Try to match action to method name
                    decision["method"] = action
                if "method" not in decision:
                    raise ValueError("Missing method field")
            except (json.JSONDecodeError, ValueError) as e:
                logger.warning(f"[DYNAMIC_INTEGRATION] {self.server_name}: JSON parse failed, trying Pydantic: {e}")
                try:
                    decision_obj = parser.parse(response_text)
                    decision = decision_obj.dict() if hasattr(decision_obj, 'dict') else decision_obj.model_dump()
                except:
                    decision = {}
            
            method_name = decision.get("method")
            params = decision.get("parameters", {})
            logger.info(f"[DYNAMIC_INTEGRATION] {self.server_name}: Decided on method: {method_name}, params: {params}")
            
            # Normalize method name (handle spaces, underscores, case)
            if method_name:
                method_name = str(method_name).lower().replace(" ", "_").replace("-", "_")
            else:
                logger.warning(f"[DYNAMIC_INTEGRATION] {self.server_name}: No method name extracted from decision: {decision}")
                return {"success": False, "error": f"Could not determine method from intent: {intent}. Available methods: {', '.join([m['name'] for m in methods])}"}
            
            # Find the method in discovered methods
            method_info = next((m for m in methods if m["name"] == method_name), None)
            if not method_info:
                # Try fuzzy matching
                for m in methods:
                    if method_name and (method_name in m["name"] or m["name"] in method_name):
                        method_info = m
                        method_name = m["name"]  # Use exact name
                        break
            
            if not method_info:
                logger.warning(f"[DYNAMIC_INTEGRATION] {self.server_name}: Method '{method_name}' not found in discovered methods")
                return {"success": False, "error": f"Method '{method_name}' not available. Available: {', '.join([m['name'] for m in methods])}"}
            
            # Get the integration instance
            if self.server_name == "slack":
                from integrations.slack import slack_integration
                integration = slack_integration
            elif self.server_name == "github":
                from integrations.github import github_integration
                integration = github_integration
            elif self.server_name == "jira":
                from integrations.jira import jira_integration
                integration = jira_integration
            else:
                return {"success": False, "error": f"Unknown server: {self.server_name}"}
            
            # Dynamically call the method
            if not hasattr(integration, method_name):
                return {"success": False, "error": f"Method '{method_name}' not found on {self.server_name} integration"}
            
            method_func = getattr(integration, method_name)
            logger.info(f"[DYNAMIC_INTEGRATION] {self.server_name}: Calling {method_name} with params: {params}")
            
            # Prepare parameters - merge params and context, filter by method signature
            import inspect
            sig = inspect.signature(method_func)
            call_params = {}
            
            # Add params from decision (filter out empty strings)
            for param_name in sig.parameters.keys():
                if param_name == 'self':
                    continue
                    
                # Check params dict first
                if param_name in params and params[param_name] and params[param_name] != '':
                    call_params[param_name] = params[param_name]
                # Then check context
                elif context and param_name in context and context[param_name] and context[param_name] != '':
                    call_params[param_name] = context[param_name]
            
            # Special handling for common parameter names
            if 'channel' in sig.parameters and not call_params.get('channel'):
                channel = params.get("channel") or params.get("channel_name") or params.get("channel_id") or (context.get("channel") if context else None)
                if channel and channel != '':
                    call_params['channel'] = channel
            
            if 'repo' in sig.parameters and not call_params.get('repo'):
                repo = params.get("repo") or params.get("repository") or params.get("repo_name") or (context.get("repo") if context else None)
                if repo and repo != '':
                    call_params['repo'] = repo
            
            if 'repo_name' in sig.parameters and not call_params.get('repo_name'):
                repo = params.get("repo") or params.get("repository") or params.get("repo_name") or (context.get("repo") if context else None)
                if repo and repo != '':
                    call_params['repo_name'] = repo
            
            # Filter out empty string values
            call_params = {k: v for k, v in call_params.items() if v != '' and v is not None}
            
            # Call the method
            try:
                result = await method_func(**call_params)
                
                # Handle special cases (e.g., Slack get_channels returns dict with error field)
                if isinstance(result, dict) and "error" in result and not result.get("channels"):
                    logger.warning(f"[DYNAMIC_INTEGRATION] {self.server_name}.{method_name} returned error: {result['error']}")
                    return {"success": False, "error": result["error"], "result": result}
                
                return {"success": True, "result": result}
            except Exception as e:
                logger.error(f"[DYNAMIC_INTEGRATION] {self.server_name}.{method_name} exception: {e}", exc_info=True)
                return {"success": False, "error": f"Error calling {method_name}: {str(e)}"}
        
        except Exception as e:
            logger.error(f"[DYNAMIC_INTEGRATION] {self.server_name}: Exception in _fallback_request: {e}", exc_info=True)
            return {"success": False, "error": f"Error processing request: {str(e)}"}
        
        return {"success": False, "error": f"Could not process intent: {intent}"}
    
    async def request_batch(
        self,
        intents: List[str],
        context: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Make multiple requests.
        
        Args:
            intents: List of intents to execute
            context: Shared context
        
        Returns:
            List of results
        """
        results = []
        for intent in intents:
            result = await self.request(intent, context)
            results.append(result)
        return results


# Convenience functions for each service
class DynamicGitHub(DynamicIntegration):
    """Dynamic GitHub integration."""
    def __init__(self):
        super().__init__("github")


class DynamicSlack(DynamicIntegration):
    """Dynamic Slack integration."""
    def __init__(self):
        super().__init__("slack")


class DynamicJira(DynamicIntegration):
    """Dynamic Jira integration."""
    def __init__(self):
        super().__init__("jira")


# Global instances
dynamic_github = DynamicGitHub()
dynamic_slack = DynamicSlack()
dynamic_jira = DynamicJira()

