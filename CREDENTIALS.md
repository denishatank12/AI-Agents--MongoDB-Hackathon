# Credentials Guide

This document explains all the credentials needed for the AI Onboarding Agent system.

## Required Credentials

These credentials are **required** for the system to function:

### 1. MongoDB Atlas

**Required:** ✅ Yes

**Credentials Needed:**
- `MONGODB_URI` - MongoDB Atlas connection string

**How to Get:**
1. Sign up for [MongoDB Atlas](https://www.mongodb.com/cloud/atlas) (free tier available)
2. Create a cluster (M0 free tier works)
3. Go to "Database Access" → Create a database user
4. Go to "Network Access" → Add your IP (or 0.0.0.0/0 for development)
5. Click "Connect" on your cluster → "Connect your application"
6. Copy the connection string
7. Replace `<password>` with your database user password

**Format:**
```
MONGODB_URI=mongodb+srv://username:password@cluster.mongodb.net/?retryWrites=true&w=majority
```

**Example:**
```
MONGODB_URI=mongodb+srv://myuser:mypassword@cluster0.abc123.mongodb.net/?retryWrites=true&w=majority
```

---

### 2. Voyage AI

**Required:** ✅ Yes

**Credentials Needed:**
- `VOYAGE_API_KEY` - Voyage AI API key

**How to Get:**
1. Sign up at [Voyage AI Dashboard](https://dashboard.voyageai.com/)
2. Navigate to **Organization > API Keys**
3. Click **"Create new secret key"**
4. Give it a name (e.g., "Onboarding Agent")
5. Copy the API key (you won't see it again!)

**Note:** New accounts get **200 million free tokens** - more than enough for the hackathon!

**Format:**
```
VOYAGE_API_KEY=your_voyage_api_key_here
```

---

### 3. Ollama (Local LLM)

**Required:** ✅ Yes (for LLM question answering)

**Setup:**
1. Install Ollama from [ollama.ai](https://ollama.ai)
2. Pull a model: `ollama pull mistral` (or `llama2`, `codellama`, `phi-2`)
3. Start Ollama server (runs automatically on install)

**Configuration:**
- `OLLAMA_BASE_URL` - Default: `http://localhost:11434` (usually no change needed)
- `OLLAMA_MODEL` - Model name (default: `phi3:mini` - 3.8B, best small model)

**Recommended Models:**
- `phi3:mini` (3.8B) - **Best small model** - strong reasoning, efficient (recommended)
- `llama3.2:1b` (1B) - Very small, good for limited resources
- `gemma2:2b` (2B) - Good balance of size and quality
- `mistral` (7B) - Larger but high quality
- `codellama` (7B) - Good for code-related tasks

**Format:**
```
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=phi3:mini
```

**Note:** No API key needed! Runs locally, completely free.

---

## Optional Integrations

These are **optional** - the system will work without them, but you'll miss those features:

### 4. GitHub Integration

**Required:** ❌ No (optional)

**Credentials Needed:**
- `GITHUB_TOKEN` - GitHub Personal Access Token
- `GITHUB_ORG` - GitHub organization name (optional, for org-level access)

**How to Get GitHub Token:**
1. Go to GitHub → Settings → Developer settings → Personal access tokens → Tokens (classic)
2. Click **"Generate new token (classic)"**
3. Give it a name (e.g., "Onboarding Agent")
4. Select scopes:
   - `repo` - Full control of private repositories
   - `read:org` - Read org and team membership (if using org)
5. Click **"Generate token"**
6. Copy the token (you won't see it again!)

**Format:**
```
GITHUB_TOKEN=ghp_your_github_token_here
GITHUB_ORG=your-organization-name  # Optional
```

**What You Get:**
- Monitor commits and PRs
- Track code patterns
- Build knowledge graph from code activity

---

### 5. Slack Integration

**Required:** ❌ No (optional)

**Credentials Needed:**
- `SLACK_BOT_TOKEN` - Slack Bot User OAuth Token (starts with `xoxb-`)
- `SLACK_APP_TOKEN` - Slack App-Level Token (starts with `xapp-`)

**How to Get:**

1. **Create a Slack App:**
   - Go to [api.slack.com/apps](https://api.slack.com/apps)
   - Click **"Create New App"** → **"From scratch"**
   - Name it (e.g., "Onboarding Agent")
   - Select your workspace

2. **Get Bot Token:**
   - Go to **"OAuth & Permissions"** in sidebar
   - Scroll to **"Scopes"** → **"Bot Token Scopes"**
   - Add these scopes:
     - `channels:history` - View messages in public channels
     - `channels:read` - View basic information about public channels
     - `chat:write` - Send messages
     - `users:read` - View people in workspace
     - `im:read` - View basic information about direct messages
     - `im:write` - Send direct messages
   - Scroll up and click **"Install to Workspace"**
   - Copy the **"Bot User OAuth Token"** (starts with `xoxb-`)

3. **Get App Token:**
   - Go to **"Basic Information"** → Scroll to **"App-Level Tokens"**
   - Click **"Generate Token and Scopes"**
   - Name it (e.g., "socket-mode")
   - Add scope: `connections:write`
   - Click **"Generate"**
   - Copy the token (starts with `xapp-`)

**Format:**
```
SLACK_BOT_TOKEN=xoxb-your-bot-token-here
SLACK_APP_TOKEN=xapp-your-app-token-here
```

**What You Get:**
- Monitor Slack discussions
- Answer questions in Slack
- Proactive help via DMs
- Track team knowledge from conversations

---

### 6. Jira Integration

**Required:** ❌ No (optional)

**Credentials Needed:**
- `JIRA_SERVER` - Your Jira server URL
- `JIRA_EMAIL` - Your Jira account email
- `JIRA_API_TOKEN` - Jira API token

**How to Get:**

1. **Get Jira Server URL:**
   - Your Jira URL (e.g., `https://yourcompany.atlassian.net`)

2. **Get API Token:**
   - Go to [id.atlassian.com/manage-profile/security/api-tokens](https://id.atlassian.com/manage-profile/security/api-tokens)
   - Click **"Create API token"**
   - Give it a label (e.g., "Onboarding Agent")
   - Copy the token

3. **Get Your Email:**
   - Use the email associated with your Jira account

**Format:**
```
JIRA_SERVER=https://yourcompany.atlassian.net
JIRA_EMAIL=your.email@example.com
JIRA_API_TOKEN=your_jira_api_token_here
```

**What You Get:**
- Monitor tickets and assignments
- Track task patterns and durations
- Identify skill gaps from ticket history
- Learn from past incidents

---

## Complete .env File Example

Create a `.env` file in the project root:

```bash
# ============================================
# REQUIRED CREDENTIALS
# ============================================

# MongoDB Atlas (REQUIRED)
MONGODB_URI=mongodb+srv://username:password@cluster.mongodb.net/?retryWrites=true&w=majority
MONGODB_DATABASE=onboarding_agent

# Voyage AI (REQUIRED - 200M free tokens!)
VOYAGE_API_KEY=your_voyage_api_key_here

# Ollama (REQUIRED for LLM - local, free!)
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=mistral

# ============================================
# OPTIONAL INTEGRATIONS
# ============================================

# GitHub (Optional - for code monitoring)
GITHUB_TOKEN=ghp_your_github_token_here
GITHUB_ORG=your-organization-name

# Slack (Optional - for team communication)
SLACK_BOT_TOKEN=xoxb-your-slack-bot-token
SLACK_APP_TOKEN=xapp-your-slack-app-token

# Jira (Optional - for ticket tracking)
JIRA_SERVER=https://yourcompany.atlassian.net
JIRA_EMAIL=your.email@example.com
JIRA_API_TOKEN=your_jira_api_token_here

# ============================================
# CONFIGURATION (Optional)
# ============================================

# Agent timing (in seconds)
COORDINATOR_INTERVAL=300
INGESTION_INTERVAL=600
LEARNING_INTERVAL=3600
```

---

## Quick Setup Checklist

### Minimum Setup (Core Features)
- [ ] MongoDB Atlas connection string
- [ ] Voyage AI API key
- [ ] Ollama installed and model pulled

### Full Setup (All Features)
- [ ] All minimum credentials
- [ ] GitHub token (for code monitoring)
- [ ] Slack tokens (for team communication)
- [ ] Jira credentials (for ticket tracking)

---

## Security Best Practices

1. **Never commit `.env` file** - It's in `.gitignore`
2. **Use environment-specific tokens** - Different tokens for dev/prod
3. **Rotate tokens regularly** - Especially if exposed
4. **Use minimal scopes** - Only grant necessary permissions
5. **Store securely** - Use secret management tools in production

---

## Troubleshooting

### "MongoDB connection failed"
- Check connection string format
- Verify IP is whitelisted in Atlas
- Check username/password are correct

### "Voyage AI authentication failed"
- Verify API key is correct
- Check you've added payment method (for Tier 1, but free tokens still work)

### "Ollama connection error"
- Make sure Ollama is running: `ollama serve`
- Verify model is pulled: `ollama list`
- Check base_url is correct (default: http://localhost:11434)
- Try pulling model again: `ollama pull mistral`

### "GitHub/Slack/Jira not working"
- These are optional - system will work without them
- Check token format and scopes
- Verify tokens haven't expired

---

## Cost Estimates (Hackathon)

- **MongoDB Atlas**: Free tier (M0) - $0
- **Voyage AI**: 200M free tokens - $0
- **Ollama**: Free! (runs locally)
- **GitHub**: Free for public repos, free for private with token
- **Slack**: Free tier works
- **Jira**: Depends on your plan

**Total estimated cost for hackathon: $0** (completely free!)

---

## Need Help?

- Check the [QUICKSTART.md](QUICKSTART.md) for setup steps
- See [MCP_SETUP.md](MCP_SETUP.md) for MCP-specific setup
- Review integration-specific docs in `integrations/` folder

