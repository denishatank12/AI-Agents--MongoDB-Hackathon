"""Jira integration for monitoring tickets and patterns."""
from jira import JIRA
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from config.settings import settings


class JiraIntegration:
    """Jira API integration for ticket monitoring."""
    
    def __init__(self):
        if settings.jira_server and settings.jira_email and settings.jira_api_token:
            self.jira = JIRA(
                server=settings.jira_server,
                basic_auth=(settings.jira_email, settings.jira_api_token)
            )
        else:
            self.jira = None
    
    async def get_recent_tickets(
        self,
        jql: str = "ORDER BY updated DESC",
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Get recent tickets using JQL query."""
        if not self.jira:
            return []
        
        try:
            issues = self.jira.search_issues(jql, maxResults=limit)
            
            tickets = []
            for issue in issues:
                tickets.append({
                    "key": issue.key,
                    "summary": issue.fields.summary,
                    "description": issue.fields.description,
                    "status": issue.fields.status.name,
                    "assignee": issue.fields.assignee.name if issue.fields.assignee else None,
                    "reporter": issue.fields.reporter.name if issue.fields.reporter else None,
                    "created": issue.fields.created,
                    "updated": issue.fields.updated,
                    "labels": issue.fields.labels,
                    "issue_type": issue.fields.issuetype.name,
                    "priority": issue.fields.priority.name if issue.fields.priority else None
                })
            
            return tickets
        except Exception as e:
            print(f"Error fetching tickets: {e}")
            return []
    
    async def get_ticket_comments(self, ticket_key: str) -> List[Dict[str, Any]]:
        """Get comments for a ticket."""
        if not self.jira:
            return []
        
        try:
            issue = self.jira.issue(ticket_key)
            comments = []
            for comment in issue.fields.comment.comments:
                comments.append({
                    "author": comment.author.displayName,
                    "body": comment.body,
                    "created": comment.created
                })
            return comments
        except Exception as e:
            print(f"Error fetching comments: {e}")
            return []
    
    async def get_user_tickets(
        self,
        username: str,
        status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Get tickets assigned to a user."""
        jql = f"assignee = {username}"
        if status:
            jql += f" AND status = {status}"
        return await self.get_recent_tickets(jql)


# Global instance
jira_integration = JiraIntegration()


