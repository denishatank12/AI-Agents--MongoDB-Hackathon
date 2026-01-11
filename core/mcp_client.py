"""MCP (Model Context Protocol) client for connecting to MCP servers."""
import json
import subprocess
import asyncio
import os
from typing import Dict, Any, List, Optional, Callable
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class MCPClient:
    """Client for connecting to MCP servers."""
    
    def __init__(self, server_name: str, command: List[str], env: Optional[Dict[str, str]] = None):
        """
        Initialize MCP client.
        
        Args:
            server_name: Name of the MCP server
            command: Command to start the MCP server (e.g., ["npx", "-y", "@modelcontextprotocol/server-github"])
            env: Environment variables for the server
        """
        self.server_name = server_name
        self.command = command
        self.env = env or {}
        self.process: Optional[subprocess.Popen] = None
        self.reader: Optional[asyncio.StreamReader] = None
        self.writer: Optional[asyncio.StreamWriter] = None
        self.initialized = False
        self.tools: Dict[str, Dict[str, Any]] = {}
        self.resources: Dict[str, Dict[str, Any]] = {}
    
    async def connect(self):
        """Connect to the MCP server."""
        try:
            # Merge environment variables
            env = {**os.environ, **self.env}
            
            logger.debug(f"Starting MCP server: {' '.join(self.command)}")
            
            # Start the MCP server process
            self.process = await asyncio.create_subprocess_exec(
                *self.command,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env=env
            )
            
            self.reader = self.process.stdout
            self.writer = self.process.stdin
            
            # Start stderr reader to capture errors
            asyncio.create_task(self._read_stderr())
            
            # Initialize the connection
            await self._initialize()
            
            if self.initialized:
                logger.info(f"✅ MCP client connected to {self.server_name}")
            else:
                logger.warning(f"⚠️  MCP server {self.server_name} connection failed - will use direct API fallback")
        except FileNotFoundError as e:
            logger.warning(f"MCP server command not found: {self.command[0]} - {e}")
            logger.warning(f"Make sure Node.js and npm are installed for MCP GitHub server")
            self.initialized = False
        except Exception as e:
            # Don't log as error - this is expected if MCP servers aren't configured
            logger.debug(f"MCP server {self.server_name} not available: {e} (using direct API fallback)")
            import traceback
            logger.debug(traceback.format_exc())
            # Don't raise - allow fallback to direct API
            self.initialized = False
    
    async def _read_stderr(self):
        """Read stderr from the MCP server process for debugging."""
        if not self.process or not self.process.stderr:
            return
        
        try:
            while True:
                line = await self.process.stderr.readline()
                if not line:
                    break
                line_str = line.decode().strip()
                if line_str:
                    logger.debug(f"[MCP {self.server_name} stderr] {line_str}")
        except Exception as e:
            logger.debug(f"Error reading stderr: {e}")
    
    async def _initialize(self):
        """Initialize the MCP connection."""
        try:
            # Send initialize request
            init_id = 1
            init_request = {
                "jsonrpc": "2.0",
                "id": init_id,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {
                        "tools": {}
                    },
                    "clientInfo": {
                        "name": "onboarding-agent",
                        "version": "1.0.0"
                    }
                }
            }
            
            await self._send_request(init_request)
            response = await self._read_response(expected_id=init_id, timeout=10.0)
            
            if response.get("error"):
                error_msg = response["error"].get("message", "Unknown error")
                logger.error(f"MCP initialize error: {error_msg}")
                self.initialized = False
                return
            
            if response.get("result"):
                # Send initialized notification (required by MCP protocol)
                initialized_notification = {
                    "jsonrpc": "2.0",
                    "method": "notifications/initialized"
                }
                await self._send_request(initialized_notification)
                
                self.initialized = True
                # List available tools and resources
                await self._list_tools()
                await self._list_resources()
            else:
                logger.warning("MCP initialize response missing result")
                self.initialized = False
        except TimeoutError as e:
            logger.error(f"Timeout during MCP initialization: {e}")
            self.initialized = False
        except Exception as e:
            logger.error(f"Error during MCP initialization: {e}")
            import traceback
            logger.debug(traceback.format_exc())
            self.initialized = False
    
    async def _list_tools(self):
        """List available tools from the MCP server."""
        request_id = 2
        request = {
            "jsonrpc": "2.0",
            "id": request_id,
            "method": "tools/list"
        }
        
        await self._send_request(request)
        try:
            response = await self._read_response(expected_id=request_id, timeout=10.0)
            
            if response.get("result") and response["result"].get("tools"):
                for tool in response["result"]["tools"]:
                    self.tools[tool["name"]] = tool
                logger.debug(f"Loaded {len(self.tools)} tools from MCP server")
            else:
                logger.warning("No tools in MCP server response")
        except TimeoutError:
            logger.warning("Timeout waiting for tools/list response")
        except Exception as e:
            logger.warning(f"Error listing tools: {e}")
    
    async def _list_resources(self):
        """List available resources from the MCP server."""
        request_id = 3
        request = {
            "jsonrpc": "2.0",
            "id": request_id,
            "method": "resources/list"
        }
        
        await self._send_request(request)
        try:
            response = await self._read_response(expected_id=request_id, timeout=10.0)
            
            if response.get("result") and response["result"].get("resources"):
                for resource in response["result"]["resources"]:
                    self.resources[resource["uri"]] = resource
                logger.debug(f"Loaded {len(self.resources)} resources from MCP server")
            else:
                logger.debug("No resources in MCP server response")
        except TimeoutError:
            logger.warning("Timeout waiting for resources/list response")
        except Exception as e:
            logger.warning(f"Error listing resources: {e}")
    
    async def _send_request(self, request: Dict[str, Any]):
        """Send a JSON-RPC request to the MCP server."""
        if not self.writer:
            raise RuntimeError("Not connected to MCP server")
        
        request_str = json.dumps(request) + "\n"
        self.writer.write(request_str.encode())
        await self.writer.drain()
    
    async def _read_response(self, expected_id: Optional[Any] = None, timeout: float = 30.0) -> Dict[str, Any]:
        """Read a JSON-RPC response from the MCP server.
        
        Args:
            expected_id: If provided, will skip notifications and wait for response with this ID
            timeout: Maximum time to wait for response
        """
        if not self.reader:
            raise RuntimeError("Not connected to MCP server")
        
        # Read until we get a complete JSON line with the expected ID (or any response if no ID expected)
        start_time = asyncio.get_event_loop().time()
        
        while True:
            # Check timeout
            elapsed = asyncio.get_event_loop().time() - start_time
            if elapsed > timeout:
                raise TimeoutError(f"Timeout waiting for MCP response (expected_id={expected_id})")
            
            try:
                line = await asyncio.wait_for(self.reader.readline(), timeout=max(1.0, timeout - elapsed))
            except asyncio.TimeoutError:
                raise TimeoutError(f"Timeout reading from MCP server")
            
            if not line:
                raise RuntimeError("Connection closed")
            
            line_str = line.decode().strip()
            if not line_str:
                continue  # Skip empty lines
            
            try:
                message = json.loads(line_str)
                
                # If this is a notification (no "id" field), skip it unless we're not expecting a specific ID
                if "id" not in message:
                    if expected_id is not None:
                        # This is a notification, skip it and continue reading
                        logger.debug(f"Skipping notification: {message.get('method', 'unknown')}")
                        continue
                    else:
                        # Return notification if we're not expecting a specific response
                        return message
                
                # If we're expecting a specific ID, check if this is the right response
                if expected_id is not None and message.get("id") != expected_id:
                    # This is a response to a different request, log it but continue
                    logger.debug(f"Received response with different ID: {message.get('id')} (expected {expected_id})")
                    continue
                
                # This is the response we're looking for
                return message
                
            except json.JSONDecodeError as e:
                logger.warning(f"Failed to parse JSON line: {line_str[:100]}... Error: {e}")
                # Try to read next line
                continue
    
    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Call a tool on the MCP server."""
        if tool_name not in self.tools:
            raise ValueError(f"Tool {tool_name} not available. Available tools: {list(self.tools.keys())}")
        
        request_id = datetime.now().timestamp()
        request = {
            "jsonrpc": "2.0",
            "id": request_id,
            "method": "tools/call",
            "params": {
                "name": tool_name,
                "arguments": arguments
            }
        }
        
        await self._send_request(request)
        response = await self._read_response(expected_id=request_id, timeout=30.0)
        
        if response.get("error"):
            error_info = response["error"]
            error_msg = error_info.get("message", "Unknown error")
            raise RuntimeError(f"MCP tool error: {error_msg}")
        
        result = response.get("result", {})
        # Handle different result formats
        if isinstance(result, dict):
            # Check for content field (MCP often returns content in a specific format)
            if "content" in result:
                content = result["content"]
                if isinstance(content, list) and len(content) > 0:
                    # Extract text from content
                    first_content = content[0]
                    if isinstance(first_content, dict) and "text" in first_content:
                        return {"text": first_content["text"], "raw": result}
            return result
        return {"result": result}
    
    async def get_resource(self, uri: str) -> Dict[str, Any]:
        """Get a resource from the MCP server."""
        request = {
            "jsonrpc": "2.0",
            "id": datetime.now().timestamp(),
            "method": "resources/read",
            "params": {
                "uri": uri
            }
        }
        
        await self._send_request(request)
        response = await self._read_response()
        
        if response.get("error"):
            raise RuntimeError(f"MCP resource error: {response['error']}")
        
        return response.get("result", {})
    
    async def disconnect(self):
        """Disconnect from the MCP server."""
        if self.process:
            self.process.terminate()
            await self.process.wait()
            self.process = None
            self.reader = None
            self.writer = None
            self.initialized = False
    
    def get_available_tools(self) -> List[str]:
        """Get list of available tool names."""
        return list(self.tools.keys())
    
    def get_available_resources(self) -> List[str]:
        """Get list of available resource URIs."""
        return list(self.resources.keys())


class MCPManager:
    """Manages multiple MCP client connections."""
    
    def __init__(self):
        self.clients: Dict[str, MCPClient] = {}
    
    def register_client(self, name: str, client: MCPClient):
        """Register an MCP client."""
        self.clients[name] = client
    
    async def connect_all(self):
        """Connect to all registered MCP servers."""
        for name, client in self.clients.items():
            try:
                await client.connect()
            except Exception as e:
                logger.error(f"Failed to connect to {name}: {e}")
    
    async def disconnect_all(self):
        """Disconnect from all MCP servers."""
        for client in self.clients.values():
            try:
                await client.disconnect()
            except Exception as e:
                logger.error(f"Error disconnecting: {e}")
    
    def get_client(self, name: str) -> Optional[MCPClient]:
        """Get an MCP client by name."""
        return self.clients.get(name)
    
    async def call_tool(self, server_name: str, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Call a tool on a specific MCP server."""
        client = self.get_client(server_name)
        if not client:
            raise ValueError(f"MCP server {server_name} not found")
        return await client.call_tool(tool_name, arguments)
    
    async def get_resource(self, server_name: str, uri: str) -> Dict[str, Any]:
        """Get a resource from a specific MCP server."""
        client = self.get_client(server_name)
        if not client:
            raise ValueError(f"MCP server {server_name} not found")
        return await client.get_resource(uri)


# Global MCP manager instance
mcp_manager = MCPManager()

