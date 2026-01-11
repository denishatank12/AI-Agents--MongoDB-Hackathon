"""Base agent class for all agents in the system."""
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List, Union
from datetime import datetime
from core.mongodb import mongodb_manager
import uuid


class BaseAgent(ABC):
    """Base class for all agents with state management."""
    
    def __init__(self, agent_id: str, agent_type: str):
        self.agent_id = agent_id
        self.agent_type = agent_type
        self.skills = []
        self.status = "idle"
    
    async def execute_task(
        self,
        task_id: str,
        task_data: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Execute a task with state persistence and error recovery.
        
        Returns:
            Dict with 'status', 'result', and 'error' keys
        """
        try:
            # Load previous state if exists (if MongoDB is available)
            previous_state = None
            if mongodb_manager.db is not None:
                previous_state = await mongodb_manager.get_agent_state(
                    self.agent_id,
                    task_id
                )
                
                # Update status - remove callbacks before saving
                self.status = "working"
                clean_task_data = {k: v for k, v in task_data.items() if not callable(v)}
                clean_context = {k: v for k, v in (context or {}).items() if not callable(v)}
                await mongodb_manager.save_agent_state(
                    self.agent_id,
                    task_id,
                    {"task_data": clean_task_data, "context": clean_context},
                    "in_progress"
                )
            else:
                self.status = "working"
            
            # Execute task
            result = await self._execute(task_data, context, previous_state)
            
            # Save successful state (if MongoDB is available)
            if mongodb_manager.db is not None:
                # Clean result - remove any callable objects
                clean_result = self._clean_for_mongodb(result)
                await mongodb_manager.save_agent_state(
                    self.agent_id,
                    task_id,
                    {"result": clean_result},
                    "completed"
                )
            
            self.status = "idle"
            return {"status": "success", "result": result}
            
        except Exception as e:
            # Save error state for recovery (if MongoDB is available)
            if mongodb_manager.db is not None:
                clean_task_data = {k: v for k, v in task_data.items() if not callable(v)}
                await mongodb_manager.save_agent_state(
                    self.agent_id,
                    task_id,
                    {"error": str(e), "task_data": clean_task_data},
                    "failed"
                )
            
            self.status = "idle"
            return {"status": "error", "error": str(e)}
    
    @abstractmethod
    async def _execute(
        self,
        task_data: Dict[str, Any],
        context: Optional[Dict[str, Any]],
        previous_state: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Implement task execution logic."""
        pass
    
    def get_skills(self) -> List[str]:
        """Return list of agent skills."""
        return self.skills
    
    def _clean_for_mongodb(self, obj: Any) -> Any:
        """Remove callable objects from dict/list for MongoDB serialization."""
        if callable(obj):
            return None
        elif isinstance(obj, dict):
            return {k: self._clean_for_mongodb(v) for k, v in obj.items() if not callable(v)}
        elif isinstance(obj, list):
            return [self._clean_for_mongodb(item) for item in obj if not callable(item)]
        else:
            return obj
    
    def can_handle(self, task_type: str) -> bool:
        """Check if agent can handle a task type."""
        return task_type in self.skills

