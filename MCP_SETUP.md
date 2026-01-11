# MCP (Model Context Protocol) Setup Guide

This system uses MCP (Model Context Protocol) for integrations, providing a more modular and extensible architecture.

## What is MCP?

MCP is an open protocol that enables AI systems to connect to external tools and data sources through standardized servers. This allows for:
- **Modularity**: Each integration is a separate MCP server
- **Extensibility**: Easy to add new integrations
- **Standardization**: Consistent interface across all integrations
- **Flexibility**: Can use official MCP servers or custom implementations

## Setup Instructions

### 1. Install Node.js and npm

MCP servers are typically distributed as npm packages, so you need Node.js:

```bash
# Check if Node.js is installed
node --version
npm --version

# If not installed, install from https://nodejs.org/
```

### 2. MCP Server Options

#### Option A: Use Official MCP Servers (Recommended)

The system will automatically try to use official MCP servers via `npx`:

- **GitHub**: `@modelcontextprotocol/server-github`
- **Slack**: `@modelcontextprotocol/server-slack` (if available)
- **Jira**: `@modelcontextprotocol/server-jira` (if available)

These are automatically downloaded and run when needed.

#### Option B: Use Custom MCP Servers

You can configure custom MCP servers by modifying the command in:
- `integrations/mcp_github.py`
- `integrations/mcp_slack.py`
- `integrations/mcp_jira.py`

Example:
```python
command = ["python", "path/to/custom/mcp_server.py"]
```

### 3. Environment Variables

Set up your API tokens in `.env`:

```bash
# GitHub
GITHUB_TOKEN=your_github_token

# Slack
SLACK_BOT_TOKEN=xoxb-your-token
SLACK_APP_TOKEN=xapp-your-token

# Jira
JIRA_SERVER=https://your-domain.atlassian.net
JIRA_EMAIL=your_email@example.com
JIRA_API_TOKEN=your_jira_token
```

### 4. Fallback Mechanism

The system includes a **fallback mechanism**:
- If MCP connection fails, it automatically falls back to direct API integrations
- This ensures the system works even if MCP servers aren't available
- Direct API integrations are in `integrations/github.py`, `integrations/slack.py`, `integrations/jira.py`

## How It Works

1. **MCP Client** (`core/mcp_client.py`)
   - Manages connections to MCP servers
   - Handles JSON-RPC protocol communication
   - Provides tool calling and resource access

2. **MCP Integrations** (`integrations/mcp_*.py`)
   - Wrapper around MCP clients
   - Provides same interface as direct API integrations
   - Handles fallback to direct APIs if MCP fails

3. **Agents** (`agents/ingestion/*.py`)
   - Use MCP integrations first
   - Automatically fall back to direct APIs if needed
   - No code changes needed in agents

## Testing MCP Connections

The system will log MCP connection status on startup:

```
MCP connections initialized
```

Or if MCP fails:

```
Warning: MCP initialization failed, using fallback APIs: [error]
```

## Adding New MCP Integrations

To add a new integration via MCP:

1. Create a new MCP integration file: `integrations/mcp_newservice.py`
2. Set up the MCP client with appropriate command and env vars
3. Implement methods that match the existing integration interface
4. Update agents to use the new MCP integration

Example:
```python
from core.mcp_client import MCPClient, mcp_manager

class MCPNewServiceIntegration:
    def __init__(self):
        command = ["npx", "-y", "@modelcontextprotocol/server-newservice"]
        env = {"API_KEY": settings.newservice_key}
        self.client = MCPClient("newservice", command, env)
        mcp_manager.register_client("newservice", self.client)
```

## Benefits of MCP

1. **Standardized Interface**: All integrations use the same protocol
2. **Easy Updates**: Update MCP servers independently
3. **Community Servers**: Use community-maintained MCP servers
4. **Custom Servers**: Build custom MCP servers for proprietary tools
5. **Better Testing**: Test integrations independently
6. **Extensibility**: Add new integrations without changing core code

## Troubleshooting

### MCP Server Not Found

If you see errors about MCP servers not being found:
- Ensure Node.js and npm are installed
- Check internet connection (npx downloads packages)
- Verify the MCP server package name is correct

### Connection Timeout

If MCP connections timeout:
- Check API tokens are set correctly
- Verify network connectivity
- System will automatically fall back to direct APIs

### Tool Not Available

If a specific tool isn't available:
- Check the MCP server's available tools: `client.get_available_tools()`
- The integration includes fallback methods that try multiple tool names
- Direct API integration will be used as final fallback

## Resources

- [MCP Specification](https://modelcontextprotocol.io/)
- [MCP Servers Directory](https://github.com/modelcontextprotocol/servers)
- [Building MCP Servers](https://modelcontextprotocol.io/docs)


