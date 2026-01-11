# AI Onboarding Agent - Continuous Learning System

An intelligent multi-agent system that continuously learns from team interactions (Slack, GitHub, Jira) to help onboard new team members and answer questions proactively.

## 🎯 Core Features

### Three Hackathon Tracks Integration

1. **Prolonged Coordination**
   - Multi-step workflows lasting hours/days
   - MongoDB Atlas as context engine
   - Failure recovery and state persistence
   - Task consistency across restarts

2. **Multi-Agent Collaboration**
   - Specialized agents (Data Ingestion, Knowledge Builder, Pattern Learner, Onboarding Assistant)
   - Agent communication and task delegation
   - MongoDB for context organization
   - Skill-based agent matching

3. **Adaptive Retrieval**
   - Dynamic retrieval from multiple sources (GitHub, Slack, Jira, MongoDB)
   - Query refinement based on feedback
   - Voyage AI embeddings for semantic search
   - Continuous improvement from user interactions

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│              Multi-Agent Coordinator                     │
│         (MongoDB Atlas State Management)                 │
└─────────────────────────────────────────────────────────┘
                    │
        ┌───────────┼───────────┐
        │           │           │
┌───────▼───┐ ┌────▼────┐ ┌───▼────────┐
│  Data     │ │Knowledge│ │  Pattern   │
│ Ingestion │ │  Graph  │ │  Learner  │
│  Agents   │ │ Builder │ │   Agent   │
└───────┬───┘ └────┬────┘ └───┬────────┘
        │           │           │
        └───────────┼───────────┘
                    │
        ┌───────────▼───────────┐
        │   MongoDB Atlas       │
        │  - Vector Search      │
        │  - Knowledge Graph    │
        │  - Agent State        │
        │  - Learning Patterns  │
        └───────────┬───────────┘
                    │
        ┌───────────▼───────────┐
        │  Onboarding Assistant │
        │  (Adaptive Retrieval) │
        └───────────────────────┘
```

## 🔌 Integrations

- **Slack**: Real-time monitoring, proactive help, Q&A (via MCP)
- **GitHub**: Code patterns, PR reviews, commit analysis (via MCP)
- **Jira**: Ticket patterns, skill gaps, task estimation (via MCP)
- **MongoDB Atlas**: Vector search, state management, knowledge graph
- **Voyage AI**: Embeddings for semantic search

### MCP (Model Context Protocol)

All integrations use **MCP (Model Context Protocol)** for a modular, extensible architecture:
- Standardized interface across all integrations
- Easy to add new integrations
- Automatic fallback to direct APIs if MCP unavailable
- See [MCP_SETUP.md](MCP_SETUP.md) for setup instructions

## 📦 Project Structure

```
hackathon_01_10/
├── agents/              # Multi-agent system
│   ├── coordinator.py   # Main coordinator
│   ├── ingestion/       # Data ingestion agents
│   ├── knowledge/       # Knowledge graph builder
│   ├── pattern/         # Pattern learner
│   └── assistant/       # Onboarding assistant
├── core/                # Core utilities
│   ├── mongodb.py       # MongoDB Atlas integration
│   ├── retrieval.py    # Adaptive retrieval system
│   └── embeddings.py    # Voyage AI integration
├── integrations/        # External service integrations
│   ├── slack.py
│   ├── github.py
│   └── jira.py
├── api/                 # REST API server
├── config/              # Configuration files
└── requirements.txt
```

## 🚀 Quick Start

See [QUICKSTART.md](QUICKSTART.md) for detailed setup instructions.

**Note**: The system uses MCP (Model Context Protocol) for integrations. See [MCP_SETUP.md](MCP_SETUP.md) for MCP-specific setup. The system will automatically fall back to direct API integrations if MCP is unavailable.

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Set up environment variables:**
   ```bash
   cp .env.example .env
   # Fill in your API keys and MongoDB connection string
   ```
   
   **See [CREDENTIALS.md](CREDENTIALS.md) for detailed instructions on getting all credentials.**

3. **Set up MongoDB Atlas Vector Search:**
   - Create a vector search index as described in QUICKSTART.md

4. **Run the system:**
   ```bash
   python main.py
   ```

For detailed use cases, see [USE_CASES.md](USE_CASES.md).

## 📝 Use Cases

- **Living Documentation**: Auto-updates from commits, PRs, discussions
- **Team Knowledge Graph**: Maps relationships, expertise, dependencies
- **Behavioral Patterns**: Learns task durations, common mistakes, blockers
- **Context-Aware Alerts**: Proactive help based on past incidents
- **Skill Gap Analysis**: Identifies learning needs automatically
- **Anticipatory Helper**: Proactive guidance for new members
- **Cross-Project Insights**: Discovers hidden connections

## 🔧 Technology Stack

- **Python 3.10+**
- **MongoDB Atlas** (Vector Search, State Management)
- **Voyage AI** (Embeddings)
- **Ollama** (Local LLM - free, runs locally)
- **LangChain** (Agent framework)
- **FastAPI** (API server)
- **Slack SDK** (Slack integration - fallback)
- **PyGithub** (GitHub integration - fallback)
- **Jira API** (Jira integration - fallback)

## 📄 License

MIT License - Fully Open Source

