"""Multi-agent coordinator for task management and orchestration."""
import asyncio
from typing import Dict, Any, List, Optional
from datetime import datetime
from core.mongodb import mongodb_manager
from agents.ingestion.github_agent import GitHubIngestionAgent
from agents.ingestion.slack_agent import SlackIngestionAgent
from agents.ingestion.jira_agent import JiraIngestionAgent
from agents.knowledge.knowledge_builder import KnowledgeGraphBuilder
from agents.pattern.pattern_learner import PatternLearner
from agents.assistant.onboarding_assistant import OnboardingAssistant
from config.settings import settings
import uuid


class MultiAgentCoordinator:
    """Coordinates multiple agents for complex workflows."""
    
    def __init__(self):
        self.agents = {
            "github_ingestion": GitHubIngestionAgent(),
            "slack_ingestion": SlackIngestionAgent(),
            "jira_ingestion": JiraIngestionAgent(),
            "knowledge_builder": KnowledgeGraphBuilder(),
            "pattern_learner": PatternLearner(),
            "onboarding_assistant": OnboardingAssistant()
        }
        
        self.agent_skills = {}
        self._build_skill_index()
        self.running = False
    
    def _build_skill_index(self):
        """Build index of agent skills for task routing."""
        for agent_id, agent in self.agents.items():
            skills = agent.get_skills()
            for skill in skills:
                if skill not in self.agent_skills:
                    self.agent_skills[skill] = []
                self.agent_skills[skill].append(agent_id)
    
    async def start(self):
        """Start the coordinator with continuous background tasks."""
        # Connect to MongoDB (with error handling)
        try:
            if mongodb_manager.client is None:
                await mongodb_manager.connect()
        except Exception as e:
            print(f"⚠️  MongoDB connection failed in coordinator: {e}")
            print("⚠️  Some features requiring MongoDB may not work")
        
        # Initialize MCP connections
        from core.mcp_client import mcp_manager
        from integrations.mcp_github import mcp_github_integration
        from integrations.mcp_slack import mcp_slack_integration
        from integrations.mcp_jira import mcp_jira_integration
        
        # Initialize MCP connections (optional - will fallback to direct APIs if unavailable)
        mcp_connected = []
        mcp_failed = []
        
        try:
            await mcp_github_integration.initialize()
            if mcp_github_integration.client and mcp_github_integration.client.initialized:
                mcp_connected.append("github")
            else:
                mcp_failed.append("github")
        except Exception as e:
            mcp_failed.append("github")
        
        try:
            await mcp_slack_integration.initialize()
            if mcp_slack_integration.client and mcp_slack_integration.client.initialized:
                mcp_connected.append("slack")
            else:
                mcp_failed.append("slack")
        except Exception as e:
            mcp_failed.append("slack")
        
        try:
            await mcp_jira_integration.initialize()
            if mcp_jira_integration.client and mcp_jira_integration.client.initialized:
                mcp_connected.append("jira")
            else:
                mcp_failed.append("jira")
        except Exception as e:
            mcp_failed.append("jira")
        
        if mcp_connected:
            print(f"✅ MCP connections: {', '.join(mcp_connected)}")
        if mcp_failed:
            print(f"ℹ️  MCP servers not available (using direct APIs): {', '.join(mcp_failed)}")
        
        self.running = True
        
        # Start background tasks
        asyncio.create_task(self._ingestion_loop())
        asyncio.create_task(self._learning_loop())
        asyncio.create_task(self._knowledge_update_loop())
        
        print("Multi-Agent Coordinator started")
    
    async def stop(self):
        """Stop the coordinator."""
        self.running = False
        
        # Disconnect MCP connections
        from core.mcp_client import mcp_manager
        await mcp_manager.disconnect_all()
        
        await mongodb_manager.close()
    
    async def _ingestion_loop(self):
        """Continuous data ingestion loop."""
        while self.running:
            try:
                # Ingest from GitHub
                task_id = str(uuid.uuid4())
                await self.agents["github_ingestion"].execute_task(
                    task_id,
                    {"repos": []}  # Empty list means all repos
                )
                
                # Ingest from Slack
                task_id = str(uuid.uuid4())
                await self.agents["slack_ingestion"].execute_task(
                    task_id,
                    {"channels": []}  # Empty list means all channels
                )
                
                # Ingest from Jira
                task_id = str(uuid.uuid4())
                await self.agents["jira_ingestion"].execute_task(
                    task_id,
                    {"jql": "ORDER BY updated DESC", "limit": 50}
                )
                
                await asyncio.sleep(settings.ingestion_interval)
            except Exception as e:
                print(f"Error in ingestion loop: {e}")
                await asyncio.sleep(60)  # Wait before retry
    
    async def _learning_loop(self):
        """Continuous pattern learning loop."""
        while self.running:
            try:
                task_id = str(uuid.uuid4())
                await self.agents["pattern_learner"].execute_task(
                    task_id,
                    {"pattern_type": "all"}
                )
                
                await asyncio.sleep(settings.learning_interval)
            except Exception as e:
                print(f"Error in learning loop: {e}")
                await asyncio.sleep(60)
    
    async def _knowledge_update_loop(self):
        """Continuous knowledge graph update loop."""
        while self.running:
            try:
                task_id = str(uuid.uuid4())
                await self.agents["knowledge_builder"].execute_task(
                    task_id,
                    {"type": "analyze_relationships"}
                )
                
                await asyncio.sleep(settings.coordinator_interval)
            except Exception as e:
                print(f"Error in knowledge update loop: {e}")
                await asyncio.sleep(60)
    
    async def execute_workflow(
        self,
        workflow_type: str,
        workflow_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Execute a multi-step workflow with state persistence.
        
        Supports:
        - answer_question: Answer user question with context
        - find_expert: Find expert in domain
        - proactive_help: Provide proactive assistance
        """
        # Validate workflow_type
        if not workflow_type:
            return {
                "workflow_id": str(uuid.uuid4()),
                "status": "error",
                "result": {"error": "Workflow type is required"}
            }
        
        workflow_id = str(uuid.uuid4())
        
        # Extract status_callback before saving (can't serialize functions to MongoDB)
        status_callback = workflow_data.get("status_callback")
        
        # Create clean copy of workflow_data without callback for MongoDB
        clean_workflow_data = {k: v for k, v in workflow_data.items() if k != "status_callback"}
        
        try:
            # Save workflow state (if MongoDB is available) - without callback
            if mongodb_manager.db is not None:
                try:
                    # Ensure connection is still alive
                    if not await mongodb_manager.is_connected():
                        await mongodb_manager.ensure_connected()
                    await mongodb_manager.update_task_status(
                        workflow_id,
                        "started",
                        {"type": workflow_type, "data": clean_workflow_data}
                    )
                except Exception as e:
                    # Don't fail workflow if MongoDB write fails
                    print(f"⚠️  MongoDB write failed (workflow continues): {e}")
            
            # Keep callback in workflow_data for execution (but don't save it)
            workflow_data["status_callback"] = status_callback
            
            if workflow_type == "answer_question":
                result = await self._workflow_answer_question(workflow_id, workflow_data)
            
            elif workflow_type == "find_expert":
                result = await self._workflow_find_expert(workflow_id, workflow_data)
            
            elif workflow_type == "proactive_help":
                result = await self._workflow_proactive_help(workflow_id, workflow_data)
            
            else:
                result = {"error": f"Unknown workflow type: {workflow_type}"}
            
            # Update workflow status (if MongoDB is available)
            if mongodb_manager.db is not None:
                await mongodb_manager.update_task_status(workflow_id, "completed", result)
            
            return {"workflow_id": workflow_id, "status": "success", "result": result}
            
        except Exception as e:
            import traceback
            error_trace = traceback.format_exc()
            print(f"Error in execute_workflow: {e}")
            print(error_trace)
            
            # Save error state for recovery (if MongoDB is available)
            if mongodb_manager.db is not None:
                try:
                    # Only save error message, not the full workflow_data (which might have callback)
                    await mongodb_manager.update_task_status(
                        workflow_id,
                        "failed",
                        {"error": str(e), "type": workflow_type}
                    )
                except Exception as save_error:
                    print(f"Could not save error state: {save_error}")
                    pass  # Don't fail if we can't save error state
            
            # Return error directly instead of trying to recover
            return {
                "workflow_id": workflow_id,
                "status": "error",
                "result": {"error": str(e)}
            }
    
    async def _workflow_answer_question(
        self,
        workflow_id: str,
        workflow_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Multi-step workflow to answer a question."""
        question = workflow_data.get("question")
        user_id = workflow_data.get("user_id")
        
        # Step 1: Answer question
        task_id = str(uuid.uuid4())
        status_callback = workflow_data.get("status_callback")
        answer_result = await self.agents["onboarding_assistant"].execute_task(
            task_id,
            {"type": "answer_question", "question": question, "user_id": user_id, "status_callback": status_callback}
        )
        
        # Step 2: If answer needs expert, find one
        if answer_result.get("status") == "success":
            result = answer_result.get("result", {})
            answer = result.get("answer", "")
            if "expert" in answer.lower() or "who" in question.lower():
                # Extract domain from question
                domain = self._extract_domain(question)
                if domain:
                    task_id = str(uuid.uuid4())
                    expert_result = await self.agents["onboarding_assistant"].execute_task(
                        task_id,
                        {"type": "find_expert", "domain": domain}
                    )
                    if expert_result.get("status") == "success":
                        result["experts"] = expert_result.get("result", {}).get("experts", [])
            return result
        else:
            # Return error from answer_result
            error_msg = answer_result.get("error", "Unknown error occurred")
            return {"error": error_msg}
    
    async def _workflow_find_expert(
        self,
        workflow_id: str,
        workflow_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Workflow to find expert in domain."""
        domain = workflow_data.get("domain")
        
        # Use knowledge builder to find experts
        task_id = str(uuid.uuid4())
        result = await self.agents["knowledge_builder"].execute_task(
            task_id,
            {"type": "find_experts", "domain": domain}
        )
        
        return result.get("result", {})
    
    async def _workflow_proactive_help(
        self,
        workflow_id: str,
        workflow_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Workflow for proactive help."""
        user_id = workflow_data.get("user_id")
        context = workflow_data.get("context", {})
        
        # Get patterns
        patterns = await mongodb_manager.get_recent_patterns(limit=5)
        
        # Provide proactive help
        task_id = str(uuid.uuid4())
        result = await self.agents["onboarding_assistant"].execute_task(
            task_id,
            {"type": "proactive_help", "user_id": user_id, "context": context}
        )
        
        return result.get("result", {})
    
    async def _recover_workflow(self, workflow_id: str) -> Dict[str, Any]:
        """Recover a failed workflow from saved state."""
        # If MongoDB not available, can't recover
        if mongodb_manager.db is None:
            return {
                "workflow_id": workflow_id,
                "status": "error",
                "result": {"error": "Cannot recover workflow - MongoDB not available"}
            }
        
        try:
            # Load workflow state
            task = await mongodb_manager.db.tasks.find_one({"task_id": workflow_id})
            
            if not task:
                return {
                    "workflow_id": workflow_id,
                    "status": "error",
                    "result": {"error": "Workflow not found"}
                }
            
            workflow_type = task.get("result", {}).get("type")
            workflow_data = task.get("result", {}).get("data", {})
            
            if not workflow_type:
                return {
                    "workflow_id": workflow_id,
                    "status": "error",
                    "result": {"error": "Workflow type not found in saved state"}
                }
            
            # Retry workflow
            return await self.execute_workflow(workflow_type, workflow_data)
        except Exception as e:
            return {
                "workflow_id": workflow_id,
                "status": "error",
                "result": {"error": f"Recovery failed: {str(e)}"}
            }
    
    def _extract_domain(self, question: str) -> Optional[str]:
        """Extract domain from question (simplified)."""
        question_lower = question.lower()
        domains = ["payment", "auth", "api", "deployment", "database"]
        for domain in domains:
            if domain in question_lower:
                return domain
        return None
    
    def find_agent_for_task(self, task_type: str) -> Optional[str]:
        """Find best agent for a task type."""
        if task_type in self.agent_skills:
            # Return first available agent (could be improved with load balancing)
            return self.agent_skills[task_type][0]
        return None


# Global coordinator instance
coordinator = MultiAgentCoordinator()

