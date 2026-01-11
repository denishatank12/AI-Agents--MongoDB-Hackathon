#!/usr/bin/env python3
"""Test script to see what Slack API calls work with current permissions."""
import asyncio
import os
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError
from config.settings import settings

async def test_slack_api():
    """Test various Slack API calls to see what works."""
    
    if not settings.slack_bot_token:
        print("❌ No SLACK_BOT_TOKEN found in settings")
        return
    
    client = WebClient(token=settings.slack_bot_token)
    
    print("=" * 60)
    print("Testing Slack API with current permissions")
    print("=" * 60)
    print()
    
    tests = [
        ("List Channels", lambda: client.conversations_list(types="public_channel,private_channel")),
        ("List Public Channels Only", lambda: client.conversations_list(types="public_channel")),
        ("List Private Channels Only", lambda: client.conversations_list(types="private_channel")),
        ("Get Channel Info (general)", lambda: client.conversations_info(channel="general")),
        ("Get Users List", lambda: client.users_list()),
        ("Get Current User Info", lambda: client.auth_test()),
        ("Get Team Info", lambda: client.team_info()),
        ("Search Messages", lambda: client.search_messages(query="test", count=5)),
        ("List Conversations (all types)", lambda: client.conversations_list()),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        print(f"Testing: {test_name}...", end=" ")
        try:
            response = test_func()
            if response.get("ok"):
                print("✅ SUCCESS")
                # Show some useful info
                if "channels" in response:
                    channels = response["channels"]
                    print(f"   Found {len(channels)} channels")
                    if channels:
                        print(f"   First channel: {channels[0].get('name')} (ID: {channels[0].get('id')})")
                elif "members" in response:
                    members = response["members"]
                    print(f"   Found {len(members)} users")
                elif "user" in response:
                    user = response["user"]
                    print(f"   User: {user}")
                elif "team" in response:
                    team = response["team"]
                    print(f"   Team: {team.get('name')}")
                elif "messages" in response:
                    messages = response["messages"]["matches"] if isinstance(response["messages"], dict) else response["messages"]
                    print(f"   Found {len(messages)} messages")
                else:
                    print(f"   Response keys: {list(response.keys())[:5]}")
                results.append((test_name, "SUCCESS", response))
            else:
                error = response.get("error", "Unknown error")
                print(f"❌ FAILED: {error}")
                results.append((test_name, "FAILED", error))
        except SlackApiError as e:
            error_msg = str(e.response.get("error", str(e))) if hasattr(e, 'response') else str(e)
            print(f"❌ ERROR: {error_msg}")
            results.append((test_name, "ERROR", error_msg))
        except Exception as e:
            print(f"❌ EXCEPTION: {str(e)}")
            results.append((test_name, "EXCEPTION", str(e)))
        print()
    
    # Try to get messages from channels
    print("=" * 60)
    print("Testing Channel Message Access")
    print("=" * 60)
    print()
    
    # First, try to get channel list to find channels
    try:
        channels_response = client.conversations_list(types="public_channel", limit=10)
        if channels_response.get("ok") and channels_response.get("channels"):
            channels = channels_response["channels"]
            print(f"Found {len(channels)} channels. Testing message access...")
            print()
            
            for channel in channels[:5]:  # Test first 5 channels
                channel_id = channel["id"]
                channel_name = channel["name"]
                is_member = channel.get("is_member", False)
                
                print(f"Channel: #{channel_name} (ID: {channel_id})")
                print(f"  Is member: {is_member}")
                print(f"  Testing messages...", end=" ")
                
                try:
                    messages_response = client.conversations_history(channel=channel_id, limit=5)
                    if messages_response.get("ok"):
                        messages = messages_response.get("messages", [])
                        print(f"✅ SUCCESS - Found {len(messages)} messages")
                        if messages:
                            latest = messages[0]
                            print(f"    Latest: {latest.get('text', '')[:60]}...")
                    else:
                        error = messages_response.get('error')
                        print(f"❌ FAILED: {error}")
                        if error == "not_in_channel":
                            print(f"    → Bot needs to be invited to this channel")
                except SlackApiError as e:
                    error = str(e.response.get('error', str(e))) if hasattr(e, 'response') else str(e)
                    print(f"❌ ERROR: {error}")
                print()
            
            # Try to join a channel
            if channels:
                test_channel = channels[0]
                print(f"Testing: Join channel #{test_channel['name']}...", end=" ")
                try:
                    join_response = client.conversations_join(channel=test_channel["id"])
                    if join_response.get("ok"):
                        print("✅ SUCCESS - Bot joined channel")
                        # Now try to get messages
                        print(f"  Testing messages after join...", end=" ")
                        messages_response = client.conversations_history(channel=test_channel["id"], limit=5)
                        if messages_response.get("ok"):
                            messages = messages_response.get("messages", [])
                            print(f"✅ SUCCESS - Found {len(messages)} messages")
                        else:
                            print(f"❌ Still can't read: {messages_response.get('error')}")
                    else:
                        print(f"❌ FAILED: {join_response.get('error')}")
                except SlackApiError as e:
                    error = str(e.response.get('error', str(e))) if hasattr(e, 'response') else str(e)
                    print(f"❌ ERROR: {error}")
        else:
            print("❌ Could not list channels to test message access")
    except Exception as e:
        print(f"❌ Could not test message access: {str(e)}")
        import traceback
        traceback.print_exc()
    
    print()
    print("=" * 60)
    print("Summary")
    print("=" * 60)
    print()
    
    success_count = sum(1 for _, status, _ in results if status == "SUCCESS")
    print(f"✅ Successful: {success_count}/{len(results)}")
    print(f"❌ Failed: {len(results) - success_count}/{len(results)}")
    print()
    
    print("What works:")
    for test_name, status, _ in results:
        if status == "SUCCESS":
            print(f"  ✅ {test_name}")
    
    print()
    print("What doesn't work:")
    for test_name, status, error in results:
        if status != "SUCCESS":
            print(f"  ❌ {test_name}: {error}")

if __name__ == "__main__":
    asyncio.run(test_slack_api())

