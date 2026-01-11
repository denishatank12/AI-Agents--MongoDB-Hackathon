# Quick Start Guide

## Prerequisites

- Python 3.10+
- MongoDB Atlas account (free tier works)
- Voyage AI API key (200M free tokens)
- OpenAI API key (for LLM)
- Optional: Slack, GitHub, Jira API tokens

## Setup Steps

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
# Create .env file (see CREDENTIALS.md for detailed instructions)
cp .env.example .env
# Edit .env with your API keys
```

**Required Credentials:**
- MongoDB Atlas connection string
- Voyage AI API key (200M free tokens!)
- Ollama installed locally (free LLM!)

**Optional (but recommended):**
- GitHub token
- Slack tokens
- Jira credentials

See [CREDENTIALS.md](CREDENTIALS.md) for detailed setup instructions for each service.

### 3. Install Ollama (Local LLM)

```bash
# Install Ollama from https://ollama.ai
# Then pull a model:
ollama pull mistral
```

**Recommended models:**
- `phi3:mini` (3.8B) - **Best small model** - strong reasoning (recommended)
- `llama3.2:1b` (1B) - Very small
- `gemma2:2b` (2B) - Good balance

### 4. MongoDB Atlas Setup

1. Create a MongoDB Atlas cluster (free tier: M0)
2. Get your connection string from Atlas dashboard
3. Add it to `.env` as `MONGODB_URI`
4. Create a Vector Search Index (see below)

### 5. Create Vector Search Index

In MongoDB Atlas, go to your database and create a vector search index:

**Index Name:** `vector_index`

**Index Definition:**
```json
{
  "fields": [
    {
      "type": "vector",
      "path": "embedding",
      "numDimensions": 1536,
      "similarity": "cosine"
    },
    {
      "type": "filter",
      "path": "source"
    },
    {
      "type": "filter",
      "path": "timestamp"
    }
  ]
}
```

### 6. Run the System

```bash
python main.py
```

Or run just the API server:

```bash
python -m api.server
```

## API Endpoints

- `GET /` - System status
- `POST /api/answer` - Answer a question
- `POST /api/find-expert` - Find expert in domain
- `POST /api/proactive-help` - Get proactive help
- `GET /api/patterns` - View learned patterns
- `GET /api/health` - Health check

## Example Usage

### Answer a Question

```bash
curl -X POST http://localhost:8000/api/answer \
  -H "Content-Type: application/json" \
  -d '{
    "question": "How do we handle authentication?",
    "user_id": "user123"
  }'
```

### Find an Expert

```bash
curl -X POST http://localhost:8000/api/find-expert \
  -H "Content-Type: application/json" \
  -d '{
    "domain": "payment"
  }'
```

## Architecture

The system runs three continuous background loops:

1. **Data Ingestion** (every 10 minutes)
   - Fetches new commits from GitHub
   - Monitors Slack channels
   - Syncs Jira tickets

2. **Pattern Learning** (every hour)
   - Analyzes task durations
   - Identifies common mistakes
   - Detects skill gaps

3. **Knowledge Graph Updates** (every 5 minutes)
   - Builds relationships
   - Maps expertise
   - Updates dependencies

## Troubleshooting

- **Vector Search not working**: Ensure the vector index is created in Atlas
- **No data ingested**: Check API tokens in `.env`
- **Agents not running**: Check MongoDB connection string

