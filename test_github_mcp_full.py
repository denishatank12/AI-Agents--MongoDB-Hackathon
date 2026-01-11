#!/usr/bin/env python3
"""Full test of GitHub MCP integration."""
import asyncio
import logging
import sys

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def test_full_integration():
    """Test the full GitHub MCP integration."""
    print("=" * 60)
    print("Full GitHub MCP Integration Test")
    print("=" * 60)
    
    from integrations.mcp_github import mcp_github_integration
    from config.settings import settings
    
    # Initialize
    print("\n1. Initializing MCP GitHub integration...")
    try:
        await mcp_github_integration.initialize()
        
        if mcp_github_integration.client and mcp_github_integration.client.initialized:
            print("   ✅ MCP GitHub client initialized successfully")
        else:
            print("   ❌ MCP GitHub client failed to initialize")
            return
    except Exception as e:
        print(f"   ❌ Error initializing: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # List available tools
    print("\n2. Checking available tools...")
    if mcp_github_integration.client:
        tools = mcp_github_integration.client.get_available_tools()
        print(f"   Found {len(tools)} tools:")
        for tool in tools[:10]:  # Show first 10
            tool_info = mcp_github_integration.client.tools.get(tool, {})
            desc = tool_info.get("description", "No description")[:60]
            print(f"   - {tool}: {desc}...")
    
    # Test getting repository list
    print("\n3. Testing get_repository_list()...")
    try:
        repos = await mcp_github_integration.get_repository_list()
        if repos:
            print(f"   ✅ Successfully retrieved {len(repos)} repositories")
            print(f"   Sample repos: {repos[:3]}")
        else:
            print("   ⚠️  No repositories returned (this might be expected)")
    except Exception as e:
        print(f"   ❌ Error getting repository list: {e}")
        import traceback
        traceback.print_exc()
    
    # Test getting commits (if we have a repo)
    if settings.github_org:
        test_repo = f"{settings.github_org}/.github"  # Try a common repo
        print(f"\n4. Testing get_recent_commits() for {test_repo}...")
        try:
            commits = await mcp_github_integration.get_recent_commits(test_repo, limit=5)
            if commits:
                print(f"   ✅ Successfully retrieved {len(commits)} commits")
                if commits:
                    first_commit = commits[0]
                    print(f"   Sample commit: {first_commit.get('message', 'N/A')[:50]}...")
            else:
                print("   ⚠️  No commits returned")
        except Exception as e:
            print(f"   ❌ Error getting commits: {e}")
            import traceback
            traceback.print_exc()
    
    # Test getting PRs
    if settings.github_org:
        test_repo = f"{settings.github_org}/.github"
        print(f"\n5. Testing get_recent_prs() for {test_repo}...")
        try:
            prs = await mcp_github_integration.get_recent_prs(test_repo, limit=5)
            if prs:
                print(f"   ✅ Successfully retrieved {len(prs)} PRs")
            else:
                print("   ⚠️  No PRs returned (this might be expected)")
        except Exception as e:
            print(f"   ❌ Error getting PRs: {e}")
            import traceback
            traceback.print_exc()
    
    print("\n" + "=" * 60)
    print("Test completed")
    print("=" * 60)


if __name__ == "__main__":
    try:
        asyncio.run(test_full_integration())
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user")
    except Exception as e:
        print(f"\n\nTest failed with error: {e}")
        import traceback
        traceback.print_exc()

