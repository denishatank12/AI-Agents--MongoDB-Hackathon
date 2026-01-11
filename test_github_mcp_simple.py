#!/usr/bin/env python3
"""Simple test script to diagnose GitHub MCP connection issues."""
import asyncio
import logging
import sys
import os

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def test_basic_connection():
    """Test basic MCP connection with timeout."""
    print("=" * 60)
    print("Testing GitHub MCP Integration (Simple)")
    print("=" * 60)
    
    # Check Node.js
    print("\n1. Checking Node.js installation...")
    try:
        import subprocess
        result = subprocess.run(["node", "--version"], capture_output=True, text=True, timeout=5)
        if result.returncode == 0:
            print(f"   ✅ Node.js installed: {result.stdout.strip()}")
        else:
            print("   ❌ Node.js not found")
            return
    except FileNotFoundError:
        print("   ❌ Node.js not installed - required for MCP GitHub server")
        print("   Install from: https://nodejs.org/")
        return
    except Exception as e:
        print(f"   ⚠️  Error checking Node.js: {e}")
    
    # Check npm
    print("\n2. Checking npm installation...")
    try:
        result = subprocess.run(["npm", "--version"], capture_output=True, text=True, timeout=5)
        if result.returncode == 0:
            print(f"   ✅ npm installed: {result.stdout.strip()}")
        else:
            print("   ❌ npm not found")
            return
    except FileNotFoundError:
        print("   ❌ npm not installed")
        return
    except Exception as e:
        print(f"   ⚠️  Error checking npm: {e}")
    
    # Check GitHub token
    print("\n3. Checking GitHub token...")
    from config.settings import settings
    if settings.github_token:
        print(f"   ✅ GitHub token is set (length: {len(settings.github_token)})")
    else:
        print("   ❌ GitHub token is NOT set")
        print("   Set GITHUB_TOKEN in your .env file")
        return
    
    # Test MCP server can be started
    print("\n4. Testing if MCP GitHub server can be started...")
    try:
        env = {**os.environ}
        if settings.github_token:
            env["GITHUB_PERSONAL_ACCESS_TOKEN"] = settings.github_token
        
        # Try to start the server with a short timeout
        process = await asyncio.create_subprocess_exec(
            "npx", "-y", "@modelcontextprotocol/server-github",
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=env
        )
        
        # Give it a moment to start
        await asyncio.sleep(2)
        
        # Check if process is still running
        if process.returncode is None:
            print("   ✅ MCP server process started successfully")
            # Try to send initialize
            try:
                import json
                init_msg = {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "initialize",
                    "params": {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {"tools": {}},
                        "clientInfo": {"name": "test-client", "version": "1.0.0"}
                    }
                }
                init_str = json.dumps(init_msg) + "\n"
                process.stdin.write(init_str.encode())
                await process.stdin.drain()
                
                # Wait for response with timeout
                try:
                    response_line = await asyncio.wait_for(process.stdout.readline(), timeout=5.0)
                    if response_line:
                        response = json.loads(response_line.decode().strip())
                        if response.get("result"):
                            print("   ✅ MCP server responded to initialize")
                            print(f"   Server info: {response.get('result', {}).get('serverInfo', {})}")
                        else:
                            print(f"   ⚠️  MCP server returned error: {response.get('error')}")
                    else:
                        print("   ⚠️  No response from MCP server")
                except asyncio.TimeoutError:
                    print("   ⚠️  Timeout waiting for MCP server response")
                except json.JSONDecodeError as e:
                    print(f"   ⚠️  Failed to parse response: {e}")
                    print(f"   Response was: {response_line.decode()[:200]}")
                
            except Exception as e:
                print(f"   ⚠️  Error communicating with MCP server: {e}")
            
            # Clean up
            try:
                process.terminate()
                await asyncio.wait_for(process.wait(), timeout=2.0)
            except:
                process.kill()
        else:
            print(f"   ❌ MCP server process exited with code: {process.returncode}")
            stderr = await process.stderr.read()
            if stderr:
                print(f"   Error output: {stderr.decode()[:500]}")
        
    except FileNotFoundError:
        print("   ❌ npx command not found")
        print("   Make sure Node.js and npm are properly installed")
    except Exception as e:
        print(f"   ❌ Error starting MCP server: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "=" * 60)
    print("Basic test completed")
    print("=" * 60)


if __name__ == "__main__":
    try:
        asyncio.run(test_basic_connection())
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user")
    except Exception as e:
        print(f"\n\nTest failed with error: {e}")
        import traceback
        traceback.print_exc()

