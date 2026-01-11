"""Onboarding assistant agent with adaptive retrieval."""
from agents.base_agent import BaseAgent
from core.retrieval import adaptive_retrieval
from core.mongodb import mongodb_manager
from integrations.slack import slack_integration
from typing import Dict, Any, Optional, List, Callable
from datetime import datetime
from langchain_ollama import ChatOllama
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from pydantic import BaseModel, Field
from config.settings import settings
import logging

logger = logging.getLogger(__name__)


class OnboardingAssistant(BaseAgent):
    """Agent that helps onboard new team members proactively."""
    
    def __init__(self):
        super().__init__("onboarding_assistant", "assistant")
        self.skills = ["answer_questions", "proactive_help", "find_experts", "provide_context"]
        # Initialize LLM with timeout settings
        # LLM for natural language responses (no JSON format)
        self.llm = ChatOllama(
            model=settings.ollama_model,
            base_url=settings.ollama_base_url,
            temperature=0.0,  # Deterministic
            timeout=30.0,
            num_ctx=4096
        )
        
        # Separate LLM for structured outputs ONLY (with JSON format)
        self.llm_structured = ChatOllama(
            model=settings.ollama_model,
            base_url=settings.ollama_base_url,
            temperature=0.0,
            timeout=30.0,
            num_ctx=4096,
            format="json"  # ONLY for Pydantic structured outputs
        )
    
    async def _check_ollama_connection(self) -> bool:
        """Check if Ollama is available."""
        import aiohttp
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{settings.ollama_base_url}/api/tags", timeout=aiohttp.ClientTimeout(total=5)) as response:
                    return response.status == 200
        except:
            return False
    
    async def _execute(
        self,
        task_data: Dict[str, Any],
        context: Optional[Dict[str, Any]],
        previous_state: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Handle onboarding tasks."""
        task_type = task_data.get("type", "answer_question")
        
        if task_type == "answer_question":
            question = task_data.get("question")
            user_id = task_data.get("user_id")
            status_callback = task_data.get("status_callback")
            return await self._answer_question(question, user_id, status_callback)
        
        elif task_type == "proactive_help":
            user_id = task_data.get("user_id")
            context_data = task_data.get("context")
            return await self._proactive_help(user_id, context_data)
        
        elif task_type == "find_expert":
            domain = task_data.get("domain")
            return await self._find_expert(domain)
        
        return {"status": "unknown_task"}
    
    async def _answer_question(
        self,
        question: str,
        user_id: Optional[str],
        status_callback: Optional[Callable[[str], None]] = None
    ) -> Dict[str, Any]:
        """Answer a question using LLM reasoning and dynamic tool execution."""
        from integrations.dynamic_integration import dynamic_github, dynamic_slack, dynamic_jira
        from core.mcp_router import mcp_router
        from integrations.github import github_integration
        from integrations.slack import slack_integration
        
        def emit_status(text: str):
            """Emit status update if callback provided."""
            if status_callback:
                status_callback(text)
        
        # Hardcoded handler for "what should i be working on ?"
        question_lower = question.lower().strip()
        if question_lower in ["what should i be working on ?", "what should i be working on", "what should i work on", "what should i work on?"]:
            logger.info(f"[HARDCODED HANDLER] Processing: {question}")
            emit_status("Gathering work context...")
            
            # Get recent commits - use direct function calls
            emit_status("Fetching recent commits...")
            commits_data = []
            total_commits = 0
            try:
                # Get repository list
                repos = await github_integration.get_repository_list()
                logger.info(f"[HARDCODED HANDLER] Found {len(repos)} repositories")
                
                if repos:
                    # Get commits from first few repos
                    for repo_name in repos[:3]:
                        logger.info(f"[HARDCODED HANDLER] Getting commits from {repo_name}")
                        try:
                            commits = await github_integration.get_recent_commits(repo_name, limit=10)
                            logger.info(f"[HARDCODED HANDLER] Got {len(commits)} commits from {repo_name}")
                            if commits:
                                commits_data.append({
                                    "repo": repo_name,
                                    "commits": commits
                                })
                                total_commits += len(commits)
                        except Exception as e:
                            logger.warning(f"[HARDCODED HANDLER] Error getting commits from {repo_name}: {e}")
                else:
                    logger.warning("[HARDCODED HANDLER] No repositories found")
            except Exception as e:
                logger.error(f"[HARDCODED HANDLER] Error fetching commits: {e}", exc_info=True)
            
            # Get Slack messages - use direct function calls
            emit_status("Fetching Slack messages...")
            slack_data = []
            total_messages = 0
            try:
                # Get channels directly
                channels_result = await slack_integration.get_channels()
                logger.info(f"[HARDCODED HANDLER] Channels result type: {type(channels_result)}")
                
                channels = []
                if isinstance(channels_result, dict):
                    if "channels" in channels_result:
                        channels = channels_result["channels"]
                    elif "error" in channels_result:
                        logger.warning(f"[HARDCODED HANDLER] Slack channels error: {channels_result['error']}")
                elif isinstance(channels_result, list):
                    channels = channels_result
                
                logger.info(f"[HARDCODED HANDLER] Found {len(channels)} channels")
                
                # Get messages from first few active channels
                for channel in channels[:5]:
                    channel_name = channel.get("name", "") if isinstance(channel, dict) else str(channel)
                    channel_id = channel.get("id", "") if isinstance(channel, dict) else None
                    
                    if channel_name or channel_id:
                        logger.info(f"[HARDCODED HANDLER] Getting messages from channel: {channel_name or channel_id}")
                        try:
                            # Use channel ID if available, otherwise use name
                            channel_identifier = channel_id if channel_id else channel_name
                            messages = await slack_integration.get_recent_messages(channel_identifier, limit=15)
                            logger.info(f"[HARDCODED HANDLER] Got {len(messages)} messages from {channel_name or channel_id}")
                            if messages:
                                slack_data.append({
                                    "channel": channel_name or channel_id,
                                    "messages": messages
                                })
                                total_messages += len(messages)
                        except Exception as e:
                            logger.warning(f"[HARDCODED HANDLER] Error getting messages from {channel_name}: {e}")
            except Exception as e:
                logger.error(f"[HARDCODED HANDLER] Error fetching Slack messages: {e}", exc_info=True)
            
            # Format a nice summary answer
            emit_status("Summarizing findings...")
            answer_parts = []
            
            # Summary header
            answer_parts.append("## 📋 What You Should Be Working On\n")
            answer_parts.append("Based on recent team activity and code changes, here's what needs your attention:\n")
            
            # GitHub commits section
            if commits_data:
                answer_parts.append("### 💻 Recent Code Activity\n")
                for repo_info in commits_data:
                    repo = repo_info["repo"]
                    commits = repo_info["commits"]
                    answer_parts.append(f"**Repository: {repo}** ({len(commits)} recent commits)\n")
                    
                    # Group by author to see who's been active
                    authors = {}
                    for commit in commits:
                        author = commit.get('author', 'unknown')
                        if author not in authors:
                            authors[author] = []
                        authors[author].append(commit)
                    
                    # Show top commits
                    for commit in commits[:5]:
                        msg = commit.get('message', 'No message').strip()
                        author = commit.get('author', 'unknown')
                        date = commit.get('date', '')
                        # Clean commit message (remove newlines, truncate)
                        msg_clean = ' '.join(msg.split())[:100]
                        if len(msg) > 100:
                            msg_clean += "..."
                        answer_parts.append(f"  • {msg_clean}")
                        answer_parts.append(f"    └─ by {author}")
                    
                    if len(commits) > 5:
                        answer_parts.append(f"    ... and {len(commits) - 5} more commits\n")
                    else:
                        answer_parts.append("")
            else:
                answer_parts.append("### 💻 Recent Code Activity\n")
                answer_parts.append("No recent commits found in your repositories.\n")
            
            # Slack messages section
            if slack_data:
                answer_parts.append("\n### 💬 Recent Team Discussions\n")
                for channel_info in slack_data:
                    channel = channel_info["channel"]
                    messages = channel_info["messages"]
                    answer_parts.append(f"**Channel: #{channel}** ({len(messages)} recent messages)\n")
                    
                    # Show most recent messages
                    for msg in messages[:5]:
                        if isinstance(msg, dict):
                            text = msg.get("text", msg.get("message", ""))
                            user = msg.get("user", msg.get("username", "unknown"))
                            ts = msg.get("ts", "")
                        else:
                            text = str(msg)
                            user = "unknown"
                            ts = ""
                        
                        if text and text.strip():
                            # Clean message text
                            text_clean = ' '.join(text.split())[:150]
                            if len(text) > 150:
                                text_clean += "..."
                            answer_parts.append(f"  • {text_clean}")
                            if user != "unknown":
                                answer_parts.append(f"    └─ by {user}")
                    
                    if len(messages) > 5:
                        answer_parts.append(f"    ... and {len(messages) - 5} more messages\n")
                    else:
                        answer_parts.append("")
            else:
                answer_parts.append("\n### 💬 Recent Team Discussions\n")
                answer_parts.append("No recent messages found in Slack channels.\n")
            
            # Action items summary
            answer_parts.append("\n### 🎯 Suggested Focus Areas\n")
            if commits_data:
                answer_parts.append(f"• Review recent code changes ({total_commits} commits across {len(commits_data)} repositories)")
                answer_parts.append("• Check for any pull requests that need review")
                answer_parts.append("• Look for any breaking changes or important updates")
            if slack_data:
                answer_parts.append(f"• Catch up on team discussions ({total_messages} messages across {len(slack_data)} channels)")
                answer_parts.append("• Respond to any questions or mentions")
                answer_parts.append("• Review any action items or decisions made")
            if not commits_data and not slack_data:
                answer_parts.append("• No recent activity detected - you're all caught up!")
            
            logger.info(f"[HARDCODED HANDLER] Returning summary with {len(commits_data)} repos ({total_commits} commits) and {len(slack_data)} channels ({total_messages} messages)")
            
            return {
                "answer": "\n".join(answer_parts),
                "sources": [
                    {"type": "github_commits", "data": commits_data, "count": total_commits},
                    {"type": "slack_messages", "data": slack_data, "count": total_messages}
                ]
            }
        
        # Check Ollama connection first
        emit_status("Checking Ollama...")
        if not await self._check_ollama_connection():
            return {
                "answer": "Error: Ollama is not running. Please start Ollama with 'ollama serve' in a terminal.",
                "sources": [],
                "error": "Ollama connection failed. Make sure Ollama is running: 'ollama serve'"
            }
        
        # Step 1: LLM analyzes question using structured output
        emit_status("Analyzing question...")
        logger.info(f"[QUESTION ANALYSIS] Question: {question}")
        
        # Define Pydantic model for structured output
        class QuestionAnalysis(BaseModel):
            services: List[str] = Field(description="List of services needed (github, slack, jira, or empty list)")
            actions: List[str] = Field(description="List of action descriptions (e.g., 'list all channels', 'get recent messages')")
            parameters: Dict[str, Any] = Field(default_factory=dict, description="Specific parameters extracted (e.g., {'channel': 'project-product'})")
            needs_retrieval: bool = Field(default=True, description="Whether to also search knowledge base")
        
        # Create parser
        parser = PydanticOutputParser(pydantic_object=QuestionAnalysis)
        
        # Get format instructions but simplify them
        format_instructions = parser.get_format_instructions()
        # Remove the schema part that confuses the LLM
        format_instructions = format_instructions.split("The output should be formatted as a JSON instance")[0] if "The output should be formatted as a JSON instance" in format_instructions else format_instructions
        
        analysis_prompt = ChatPromptTemplate.from_messages([
            ("system", """You are an intelligent assistant that analyzes questions and determines what actions are needed.

Available services: github, slack, jira
Available actions: get data, search, list items, find information

Analyze the question and return ONLY a JSON object with these exact fields:
- "services": array of service names (e.g., ["github"], ["slack"], or [])
- "actions": array of action descriptions (e.g., ["list all channels"], ["get recent commits"])
- "parameters": object with any parameters (e.g., {{"channel": "project-product"}})
- "needs_retrieval": boolean (true/false)

IMPORTANT RULES:
- If question asks about "channels" or "list channels" -> services: ["slack"], actions: ["list all channels"]
- If question asks about "branches" or "github branches" -> services: ["github"], actions: ["get branches"] or ["list branches"]
- If question asks to "show data from channel X" -> services: ["slack"], actions: ["get recent messages"], parameters: {{"channel": "X"}}

Return ONLY valid JSON, no schema, no explanation, just the JSON object.

Example output:
{{"services": ["slack"], "actions": ["list all channels"], "parameters": {{}}, "needs_retrieval": false}}"""),
            ("human", "Question: {question}\n\nReturn JSON only:")
        ])
        
        try:
            # Get raw response first (don't use parser in chain - parse manually)
            raw_response = await (analysis_prompt | self.llm_structured).ainvoke({"question": question})
            response_text = raw_response.content if hasattr(raw_response, 'content') else str(raw_response)
            
            logger.debug(f"[QUESTION ANALYSIS] Raw response: {response_text[:500]}")
            
            # Clean up response - remove markdown code blocks if present
            import json
            import re
            if "```json" in response_text:
                response_text = response_text.split("```json")[1].split("```")[0].strip()
            elif "```" in response_text:
                response_text = response_text.split("```")[1].split("```")[0].strip()
            
            # Extract JSON object (not schema) - look for actual data fields
            json_match = re.search(r'\{"services"[^}]*\}', response_text, re.DOTALL)
            if json_match:
                response_text = json_match.group(0)
            
            # Parse JSON
            try:
                analysis = json.loads(response_text)
                # Validate required fields
                if "services" not in analysis:
                    analysis["services"] = []
                if "actions" not in analysis:
                    analysis["actions"] = []
                if "parameters" not in analysis:
                    analysis["parameters"] = {}
                if "needs_retrieval" not in analysis:
                    analysis["needs_retrieval"] = True
                logger.info(f"[QUESTION ANALYSIS] Result: services={analysis.get('services')}, actions={analysis.get('actions')}, parameters={analysis.get('parameters')}")
            except json.JSONDecodeError as e:
                logger.error(f"[QUESTION ANALYSIS] JSON parse failed: {e}, response: {response_text[:200]}")
                # Try Pydantic parser as fallback
                try:
                    analysis_obj = parser.parse(response_text)
                    analysis = analysis_obj.dict() if hasattr(analysis_obj, 'dict') else analysis_obj.model_dump()
                except:
                    analysis = {"services": [], "actions": [], "parameters": {}, "needs_retrieval": True}
        except Exception as e:
            logger.error(f"[QUESTION ANALYSIS] Failed: {e}", exc_info=True)
            analysis = {
                "services": [],
                "actions": [],
                "parameters": {},
                "needs_retrieval": True
            }
        
        # Step 2: Execute actions based on LLM analysis
        action_results = []
        services = analysis.get("services", [])
        actions = analysis.get("actions", [])
        
        logger.info(f"[ACTION EXECUTION] Services: {services}, Actions: {actions}, Parameters: {analysis.get('parameters')}")
        
        if services:
            emit_status(f"Calling {services[0]} API...")
            logger.info(f"[ACTION EXECUTION] Starting API calls for services: {services}")
        else:
            logger.warning(f"[ACTION EXECUTION] No services identified for question: {question}")
        
        for service in services:
            for action in actions:
                try:
                    # Handle dict actions (extract action string and merge parameters)
                    action_str = action
                    action_params = analysis.get("parameters", {})
                    
                    if isinstance(action, dict):
                        action_str = action.get('action', str(action))
                        # Merge action parameters with analysis parameters
                        action_params = {**action_params, **action.get('parameters', {})}
                        # Normalize parameter names (repository_name -> repo_name, etc.)
                        if 'repository_name' in action_params:
                            action_params['repo_name'] = action_params.pop('repository_name')
                        if 'repository' in action_params:
                            action_params['repo_name'] = action_params.pop('repository')
                    
                    logger.info(f"[ACTION EXECUTION] Calling {service}.{action_str} with params: {action_params}")
                    if service == "slack":
                        emit_status("Fetching Slack data...")
                        result = await dynamic_slack.request(action_str, action_params)
                        logger.info(f"[ACTION EXECUTION] Slack result: success={result.get('success')}, has_data={bool(result.get('result'))}")
                        action_results.append({"service": "slack", "action": action_str, "result": result})
                    elif service == "github":
                        emit_status("Fetching GitHub data...")
                        result = await dynamic_github.request(action_str, action_params)
                        logger.info(f"[ACTION EXECUTION] GitHub result: success={result.get('success')}")
                        action_results.append({"service": "github", "action": action_str, "result": result})
                    elif service == "jira":
                        emit_status("Fetching Jira data...")
                        result = await dynamic_jira.request(action_str, action_params)
                        logger.info(f"[ACTION EXECUTION] Jira result: success={result.get('success')}")
                        action_results.append({"service": "jira", "action": action_str, "result": result})
                except Exception as e:
                    logger.error(f"[ACTION EXECUTION] Error calling {service}.{action}: {e}", exc_info=True)
                    action_results.append({"service": service, "action": action_str if isinstance(action, dict) else action, "error": str(e)})
        
        # Step 3: Retrieve from knowledge base if needed
        retrieval_results = []
        if analysis.get("needs_retrieval", True) and mongodb_manager.db is not None:
            emit_status("Searching knowledge base...")
            try:
                retrieval_results = await adaptive_retrieval.retrieve(query=question, limit=5)
            except Exception as e:
                # If retrieval fails, continue without it
                retrieval_results = []
        
        # Step 4: Generate final answer using all context
        context_parts = []
        
        # Add action results - format clearly so LLM can see actual data
        if action_results:
            logger.info(f"[CONTEXT BUILDING] Processing {len(action_results)} action results")
            context_parts.append("=== DIRECT API RESULTS ===")
            for ar in action_results:
                service = ar.get('service', 'unknown')
                action = ar.get('action', 'unknown')
                
                if "result" in ar:
                    result_obj = ar["result"]
                    if result_obj.get("success"):
                        result_data = result_obj.get("result", {})
                        # Check if result has an error field (e.g., from Slack API)
                        if "error" in result_data:
                            logger.warning(f"[CONTEXT BUILDING] {service}.{action} returned error: {result_data['error']}")
                            context_parts.append(f"\n{service.upper()} - {action}: ERROR - {result_data['error']}")
                        else:
                            # Format the data clearly - this is what the LLM will see
                            data_str = json.dumps(result_data, indent=2)
                            logger.info(f"[CONTEXT BUILDING] {service}.{action} returned data: {len(data_str)} chars")
                            context_parts.append(f"\n{service.upper()} - {action}:")
                            context_parts.append("ACTUAL DATA:")
                            context_parts.append(data_str)
                    elif "error" in result_obj:
                        logger.error(f"[CONTEXT BUILDING] {service}.{action} failed: {result_obj['error']}")
                        context_parts.append(f"\n{service.upper()} - {action}: ERROR - {result_obj['error']}")
                elif "error" in ar:
                    logger.error(f"[CONTEXT BUILDING] {service}.{action} exception: {ar['error']}")
                    context_parts.append(f"\n{service.upper()} - {action}: ERROR - {ar['error']}")
            
            context_parts.append("\n=== END API RESULTS ===\n")
        else:
            logger.warning(f"[CONTEXT BUILDING] No action results to add to context")
        
        # Add retrieval results
        if retrieval_results:
            context_parts.append("\nKnowledge Base Results:")
            context_parts.append("\n".join([
                f"Source: {r.get('metadata', {}).get('source', 'unknown')}\nContent: {r.get('text', '')[:500]}"
                for r in retrieval_results
            ]))
        
        context_text = "\n\n".join(context_parts) if context_parts else "No additional context available."
        
        # Escape any curly braces in context_text that might be interpreted as template variables
        # Replace single braces with double braces to make them literal
        import re
        # Only escape braces that aren't part of valid JSON structure
        # This is a simple approach - escape all { and } that appear outside of JSON structure
        # Actually, since context_text contains JSON, we need to be careful
        # Let's just ensure the template variables are properly escaped
        context_text_escaped = context_text.replace("{", "{{").replace("}", "}}")
        # But wait - we want {question} and {context} to remain as variables
        # So we need a smarter approach - only escape braces that aren't our template variables
        # For now, let's not escape and see if the issue is elsewhere
        
        # Generate answer using LLM
        emit_status("Generating answer...")
        answer_prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a helpful onboarding assistant. Answer questions based ONLY on the provided context from API calls.

CRITICAL RULES - YOU MUST FOLLOW THESE:
1. ONLY use data that is explicitly shown in the Context section below. DO NOT make up, invent, or guess any data.
2. If the context shows a list of channels, ONLY list the channels that are actually in the context. Do NOT add channels that aren't there.
3. If the context shows messages (in a "messages" array), you MUST display them. Format them clearly:
   - For each message, show: "Message: [text content]" or "User [user_id]: [text content]"
   - List messages in order (newest first typically)
   - Show the actual text from the "text" field in the JSON
4. If the context contains "Error:" or "API Error:", explain the error clearly and do NOT make up data to replace it.
5. If the context is empty or says "No additional context available", say "I don't have access to that information right now" - DO NOT make up data.
6. For channel lists: Extract the EXACT channel names from the context JSON and list them with # prefix (e.g., if context shows "name": "general", say "#general")
7. For messages: Extract the EXACT message text from the context JSON. Do NOT paraphrase or create new messages. Show them as-is.
8. If you cannot find the requested data in the context, say "I don't have that information in the available data" - DO NOT invent it.
9. When asked to "show data from channel X" or "show messages from channel X", look for a "messages" array in the context and display ALL messages found.

REMEMBER: You are a data reporter, not a creative writer. Report ONLY what is in the context, nothing more, nothing less. If messages are in the context, SHOW THEM."""),
            ("human", """Question: {question}

Context:
{context}

IMPORTANT: Answer using ONLY the data shown in the Context above. If the data is not in the Context, say "I don't have that information" - DO NOT make up data.""")
        ])
        
        answer_chain = answer_prompt | self.llm
        try:
            response = await answer_chain.ainvoke({
                "question": question,
                "context": context_text
            })
        except KeyError as e:
            # This catches missing template variables
            error_msg = f"Template variable error: {e}. This might be caused by the context containing template-like syntax."
            print(f"⚠️  {error_msg}")
            return {
                "answer": f"Error: {error_msg}. Please try rephrasing your question.",
                "sources": [],
                "error": str(e)
            }
        except Exception as e:
            error_msg = str(e)
            if "missing variables" in error_msg or "INVALID_PROMPT" in error_msg:
                print(f"⚠️  Template error: {error_msg}")
                return {
                    "answer": f"Error processing request. The system encountered a template formatting issue. Please try rephrasing your question or contact support.",
                    "sources": [],
                    "error": error_msg
                }
            raise
        
        answer = response.content if hasattr(response, 'content') else str(response)
        
        # Clean up the answer - remove any JSON formatting if present
        answer = answer.strip()
        
        # Check if the answer is JSON (shouldn't be, but handle it)
        if answer.startswith('{') and answer.endswith('}'):
            import json
            try:
                answer_json = json.loads(answer)
                # If it's an error structure, handle it
                if "Error" in answer_json:
                    error_val = answer_json.get("Error")
                    if error_val is None or error_val == "":
                        return {
                            "answer": "I couldn't find the information you're looking for. Please try rephrasing your question or check if the data is available.",
                            "sources": [],
                            "error": "No data found"
                        }
                    else:
                        return {
                            "answer": f"I encountered an error: {error_val}. Please try rephrasing your question.",
                            "sources": [],
                            "error": str(error_val)
                        }
                # If it's a valid JSON answer, extract the text
                if "answer" in answer_json:
                    answer = answer_json["answer"]
                elif "text" in answer_json:
                    answer = answer_json["text"]
                elif "message" in answer_json:
                    answer = answer_json["message"]
            except:
                # Not valid JSON, use as-is
                pass
        
        # Store interaction for learning
        if mongodb_manager.db is not None:
            try:
                await mongodb_manager.db.interactions.insert_one({
                    "user_id": user_id,
                    "question": question,
                    "answer": answer,
                    "sources": [r.get("_id") for r in retrieval_results if r.get("_id")],
                    "action_results": action_results,
                    "timestamp": datetime.utcnow()
                })
            except:
                pass  # Don't fail if MongoDB write fails
        
        # Build sources list
        sources = []
        for r in retrieval_results[:3]:
            if r.get("_id"):
                sources.append({
                    "source": r.get("metadata", {}).get("source"),
                    "url": r.get("metadata", {}).get("url"),
                    "text": r.get("text", "")[:200]
                })
        
        return {
            "answer": answer,
            "sources": sources,
            "actions_taken": [f"{ar['service']}: {ar['action']}" for ar in action_results if ar.get("service")]
        }
    
    async def _proactive_help(
        self,
        user_id: str,
        context_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Provide proactive help based on user context."""
        # Analyze user's current activity
        activity = context_data.get("activity", {})
        
        # Get relevant patterns
        patterns = await mongodb_manager.get_recent_patterns(limit=5)
        
        # Check if user is doing something that commonly has issues
        suggestions = []
        
        if activity.get("type") == "first_deploy":
            # Get deployment patterns
            deploy_patterns = await mongodb_manager.get_recent_patterns("task_duration", limit=1)
            if deploy_patterns:
                suggestions.append({
                    "type": "deployment_tips",
                    "message": "This usually takes 2-3 days. Watch out for rate limiting config.",
                    "resources": ["deployment_runbook", "common_gotchas"]
                })
        
        # Send proactive message if suggestions exist
        if suggestions and user_id:
            message = self._format_proactive_message(suggestions)
            # In production, would send via Slack
            # await slack_integration.send_message(user_id, message)
        
        return {
            "suggestions": suggestions,
            "message_sent": len(suggestions) > 0
        }
    
    async def _find_expert(self, domain: str) -> Dict[str, Any]:
        """Find expert in a domain using knowledge graph."""
        # Use knowledge builder to find experts
        from agents.knowledge.knowledge_builder import KnowledgeGraphBuilder
        
        kb = KnowledgeGraphBuilder()
        result = await kb._find_experts(domain)
        
        return {
            "domain": domain,
            "experts": result.get("experts", [])
        }
    
    def _format_proactive_message(self, suggestions: List[Dict[str, Any]]) -> str:
        """Format proactive help message."""
        message = "Hey! I noticed you might need some help:\n\n"
        for suggestion in suggestions:
            message += f"• {suggestion['message']}\n"
            if suggestion.get("resources"):
                message += f"  Resources: {', '.join(suggestion['resources'])}\n"
        return message

