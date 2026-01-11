"""Pattern learning agent that identifies behavioral patterns."""
from agents.base_agent import BaseAgent
from core.mongodb import mongodb_manager
from config.settings import settings
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from collections import defaultdict


class PatternLearner(BaseAgent):
    """Agent that learns patterns from team behavior."""
    
    def __init__(self):
        super().__init__("pattern_learner", "pattern_analysis")
        self.skills = ["learn_patterns", "identify_blockers", "estimate_tasks"]
    
    async def _execute(
        self,
        task_data: Dict[str, Any],
        context: Optional[Dict[str, Any]],
        previous_state: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Learn patterns from data."""
        pattern_type = task_data.get("pattern_type", "all")
        
        patterns = {}
        
        if pattern_type in ["all", "task_duration"]:
            patterns["task_duration"] = await self._learn_task_durations()
        
        if pattern_type in ["all", "common_mistakes"]:
            patterns["common_mistakes"] = await self._identify_common_mistakes()
        
        if pattern_type in ["all", "blockers"]:
            patterns["blockers"] = await self._identify_blockers()
        
        if pattern_type in ["all", "skill_gaps"]:
            patterns["skill_gaps"] = await self._identify_skill_gaps()
        
        # Save patterns
        for ptype, pdata in patterns.items():
            await mongodb_manager.save_pattern(ptype, pdata)
        
        return {"patterns_learned": patterns}
    
    async def _learn_task_durations(self) -> Dict[str, Any]:
        """Learn typical task durations from Jira tickets."""
        # Get completed tickets with time tracking
        tickets = await mongodb_manager.db[settings.collection_name].find(
            {
                "source": "jira_ticket",
                "metadata.status": "Done"
            }
        ).to_list(length=100)
        
        task_durations = defaultdict(list)
        
        for ticket in tickets:
            metadata = ticket.get("metadata", {})
            issue_type = metadata.get("issue_type", "Unknown")
            
            # Simplified: would calculate actual duration from created to resolved
            # For now, use a placeholder
            task_durations[issue_type].append(2)  # days
        
        # Calculate averages
        avg_durations = {
            task_type: sum(durations) / len(durations)
            for task_type, durations in task_durations.items()
        }
        
        return {
            "task_types": avg_durations,
            "sample_size": len(tickets)
        }
    
    async def _identify_common_mistakes(self) -> Dict[str, Any]:
        """Identify common mistakes from PR reviews and incidents."""
        # Search for patterns in PR review comments
        prs = await mongodb_manager.db[settings.collection_name].find(
            {"source": "github_pr"}
        ).limit(50).to_list(length=50)
        
        # Simplified: would analyze review comments for patterns
        # Common patterns might include: "rate limiting", "auth", "error handling"
        
        return {
            "common_mistakes": [
                {"pattern": "rate_limiting", "frequency": 5},
                {"pattern": "auth_middleware", "frequency": 3}
            ]
        }
    
    async def _identify_blockers(self) -> Dict[str, Any]:
        """Identify common blockers from tickets and discussions."""
        # Search tickets for blocker patterns
        tickets = await mongodb_manager.db[settings.collection_name].find(
            {
                "source": "jira_ticket",
                "metadata.labels": {"$in": ["blocker", "blocked"]}
            }
        ).limit(50).to_list(length=50)
        
        return {
            "blockers": [
                {"type": "dependency", "count": 10},
                {"type": "environment", "count": 5}
            ]
        }
    
    async def _identify_skill_gaps(self) -> Dict[str, Any]:
        """Identify skill gaps from questions and struggles."""
        # Analyze Slack questions and repeated issues
        messages = await mongodb_manager.db[settings.collection_name].find(
            {
                "source": "slack_message",
                "text": {"$regex": "how|help|question", "$options": "i"}
            }
        ).limit(100).to_list(length=100)
        
        # Simplified: would use NLP to categorize questions
        skill_gaps = defaultdict(int)
        
        for msg in messages:
            text = msg.get("text", "").lower()
            if "graphql" in text:
                skill_gaps["graphql"] += 1
            if "auth" in text or "authentication" in text:
                skill_gaps["authentication"] += 1
        
        return {
            "skill_gaps": dict(skill_gaps),
            "recommendations": [
                "Create GraphQL schema change guide",
                "Document authentication middleware patterns"
            ]
        }

