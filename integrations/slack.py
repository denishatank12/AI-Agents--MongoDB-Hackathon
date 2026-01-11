"""Slack integration for monitoring discussions and providing help."""
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from config.settings import settings
import asyncio


class SlackIntegration:
    """Slack API integration for monitoring and interaction."""
    
    def __init__(self):
        if settings.slack_bot_token:
            self.client = WebClient(token=settings.slack_bot_token)
        else:
            self.client = None
    
    async def get_recent_messages(
        self,
        channel: str,
        since: Optional[datetime] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Get recent messages from a channel. Channel can be name (e.g., 'general') or ID."""
        if not self.client:
            return []
        
        # Remove # prefix if present
        channel = channel.lstrip('#')
        
        try:
            oldest = since.timestamp() if since else None
            response = self.client.conversations_history(
                channel=channel,
                oldest=oldest,
                limit=limit
            )
            
            messages = []
            for msg in response["messages"]:
                messages.append({
                    "ts": msg["ts"],
                    "user": msg.get("user"),
                    "text": msg.get("text"),
                    "channel": channel,
                    "thread_ts": msg.get("thread_ts"),
                    "reactions": msg.get("reactions", [])
                })
            
            return messages
        except SlackApiError as e:
            error_msg = str(e)
            print(f"Error fetching messages: {e}")
            # Provide helpful error message
            if "channel_not_found" in error_msg.lower():
                return []  # Return empty, let caller handle the error message
            return []
    
    async def send_message(
        self,
        channel: str,
        text: str,
        thread_ts: Optional[str] = None
    ) -> bool:
        """Send a message to a channel."""
        if not self.client:
            return False
        
        try:
            response = self.client.chat_postMessage(
                channel=channel,
                text=text,
                thread_ts=thread_ts
            )
            return response["ok"]
        except SlackApiError as e:
            print(f"Error sending message: {e}")
            return False
    
    async def get_user_info(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get user information."""
        if not self.client:
            return None
        
        try:
            response = self.client.users_info(user=user_id)
            if response["ok"]:
                return {
                    "id": response["user"]["id"],
                    "name": response["user"]["name"],
                    "real_name": response["user"].get("real_name"),
                    "email": response["user"].get("profile", {}).get("email")
                }
        except SlackApiError as e:
            print(f"Error fetching user info: {e}")
        
        return None
    
    async def get_channels(self) -> Dict[str, Any]:
        """Get list of channels. Returns dict with 'channels' list and optional 'error'."""
        if not self.client:
            return {"channels": [], "error": "Slack client not initialized"}
        
        try:
            response = self.client.conversations_list(types="public_channel,private_channel")
            channels = []
            for channel in response["channels"]:
                channels.append({
                    "id": channel["id"],
                    "name": channel["name"],
                    "is_private": channel.get("is_private", False),
                    "is_member": channel.get("is_member", False)
                })
            return {"channels": channels}
        except SlackApiError as e:
            error_msg = str(e)
            print(f"Error fetching channels: {e}")
            # Check if it's a scope error
            if "missing_scope" in error_msg.lower():
                return {
                    "channels": [],
                    "error": f"Missing Slack API scopes. Error: {error_msg}. Please add 'channels:read' scope in your Slack app settings."
                }
            return {"channels": [], "error": f"Slack API error: {error_msg}"}
    
    async def find_channel_by_name(self, channel_name: str) -> Optional[Dict[str, Any]]:
        """Find a channel by name and return its info."""
        if not self.client:
            return None
        
        # Remove # prefix if present
        channel_name = channel_name.lstrip('#')
        
        try:
            response = self.client.conversations_list(types="public_channel,private_channel")
            if response.get("ok"):
                for channel in response.get("channels", []):
                    if channel.get("name") == channel_name:
                        return {
                            "id": channel["id"],
                            "name": channel["name"],
                            "is_member": channel.get("is_member", False),
                            "is_private": channel.get("is_private", False)
                        }
        except SlackApiError as e:
            print(f"Error finding channel: {e}")
        
        return None


# Global instance
slack_integration = SlackIntegration()

