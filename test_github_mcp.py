#!/usr/bin/env python3
"""Test script to diagnose GitHub MCP connection issues."""
import asyncio
import logging
import sys
from integrations.mcp_github import mcp_github_integration
from config.settings import settings

# Set up logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def test_github_mcp():
    """Test GitHub MCP connection and functionality."""
    print("=" * 60)
    print("Testing GitHub MCP Integration")
    print("=" * 60)
    
    # Check configuration
    print("\n1. Checking configuration...")
    if settings.github_token:
        print(f"   ✅ GitHub token is set (length: {len(settings.github_token)})")
    else:
        print("   ❌ GitHub token is NOT set in environment")
        print("   Set GITHUB_TOKEN in your .env file")
        return
    
    if settings.github_org:
        print(f"   ✅ GitHub org is set: {settings.github_org}")
    else:
        print("   ⚠️  GitHub org is not set (optional)")
    
    # Test MCP client initialization
    print("\n2. Testing MCP client initialization...")
    try:
        await mcp_github_integration.initialize()
        
        if mcp_github_integration.client:
            print(f"   ✅ MCP client created: {mcp_github_integration.client.server_name}")
            print(f"   ✅ Client initialized: {mcp_github_integration.client.initialized}")
            
            if mcp_github_integration.client.initialized:
                print("\n3. Checking available tools...")
                tools = mcp_github_integration.client.get_available_tools()
                print(f"   Found {len(tools)} tools:")
                for tool in tools:
                    tool_info = mcp_github_integration.client.tools.get(tool, {})
                    desc = tool_info.get("description", "No description")
                    print(f"   - {tool}: {desc}")
                
                print("\n4. Checking available resources...")
                resources = mcp_github_integration.client.get_available_resources()
                print(f"   Found {len(resources)} resources:")
                for resource in resources:
                    print(f"   - {resource}")
                
                # Test a simple tool call if available
                print("\n5. Testing tool call...")
                if tools:
                    # Try to get repository list
                    try:
                        repos = await mcp_github_integration.get_repository_list()
                        print(f"   ✅ Successfully got repository list: {len(repos)} repos")
                        if repos:
                            print(f"   Sample repos: {repos[:3]}")
                    except Exception as e:
                        print(f"   ❌ Error getting repository list: {e}")
                        import traceback
                        traceback.print_exc()
                else:
                    print("   ⚠️  No tools available to test")
            else:
                print("   ❌ MCP client failed to initialize")
                print("   Check if Node.js and npm are installed")
                print("   Check if @modelcontextprotocol/server-github can be run")
        else:
            print("   ❌ MCP client is None")
            
    except Exception as e:
        print(f"   ❌ Error during initialization: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "=" * 60)
    print("Test completed")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(test_github_mcp())

