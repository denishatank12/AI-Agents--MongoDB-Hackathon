# Credentials Quick Reference

## 🎯 Core System (Required for Basic Functionality)

### MongoDB Atlas
- **What:** Database for storing data, knowledge graph, agent states
- **Credential:** `MONGODB_URI` (connection string)
- **Get from:** https://cloud.mongodb.com
- **Free tier:** Yes (M0 cluster)
- **Needed for:** Everything - system won't work without it

### Voyage AI
- **What:** Embeddings for semantic search
- **Credential:** `VOYAGE_API_KEY`
- **Get from:** https://dashboard.voyageai.com
- **Free tier:** Yes (200M free tokens)
- **Needed for:** Vector search, finding relevant information

### Ollama
- **What:** Local LLM for question answering
- **Credential:** None (runs locally)
- **Setup:** Install from https://ollama.ai, then `ollama pull phi3:mini`
- **Needed for:** Answering questions, tool selection, reasoning

---

## 🔌 Optional Integrations (Add Features)

### GitHub Integration
- **What:** Monitor commits, PRs, code patterns
- **Credentials:** 
  - `GITHUB_TOKEN` (Personal Access Token)
  - `GITHUB_ORG` (optional - organization name)
- **Get from:** https://github.com/settings/tokens
- **Needed for:** 
  - Code monitoring
  - PR analysis
  - Developer activity tracking
  - Knowledge graph from code

**Without it:** System works, but won't learn from GitHub

---

### Slack Integration
- **What:** Monitor discussions, answer questions, proactive help
- **Credentials:**
  - `SLACK_BOT_TOKEN` (starts with `xoxb-`)
  - `SLACK_APP_TOKEN` (starts with `xapp-`)
- **Get from:** https://api.slack.com/apps
- **Needed for:**
  - Real-time team communication monitoring
  - Answering questions in Slack
  - Proactive help via DMs
  - Learning from team discussions

**Without it:** System works, but won't monitor Slack or provide Slack-based help

---

### Jira Integration
- **What:** Monitor tickets, track patterns, identify skill gaps
- **Credentials:**
  - `JIRA_SERVER` (your Jira URL, e.g., `https://company.atlassian.net`)
  - `JIRA_EMAIL` (your Jira account email)
  - `JIRA_API_TOKEN` (API token)
- **Get from:** https://id.atlassian.com/manage-profile/security/api-tokens
- **Needed for:**
  - Ticket monitoring
  - Task duration patterns
  - Skill gap identification
  - Blocker detection

**Without it:** System works, but won't learn from Jira tickets

---

## 📊 Feature Matrix

| Feature | MongoDB | Voyage AI | Ollama | GitHub | Slack | Jira |
|---------|---------|-----------|--------|--------|-------|------|
| **Basic Q&A** | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ |
| **Vector Search** | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| **Code Monitoring** | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ |
| **Slack Help** | ✅ | ✅ | ✅ | ❌ | ✅ | ❌ |
| **Ticket Analysis** | ✅ | ✅ | ✅ | ❌ | ❌ | ✅ |
| **Knowledge Graph** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Pattern Learning** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Proactive Help** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |

---

## 🚀 Minimum Setup (Core Features Only)

**Just need 3 things:**
1. ✅ MongoDB Atlas connection string
2. ✅ Voyage AI API key
3. ✅ Ollama installed with phi3:mini model

**You get:**
- Question answering
- Vector search
- Knowledge graph (from ingested data)
- Pattern learning (from ingested data)

---

## 🎯 Full Setup (All Features)

**Need everything:**
1. ✅ MongoDB Atlas
2. ✅ Voyage AI
3. ✅ Ollama
4. ✅ GitHub token
5. ✅ Slack tokens
6. ✅ Jira credentials

**You get:**
- Everything from minimum setup
- Real-time code monitoring
- Slack integration
- Ticket tracking
- Complete knowledge graph
- Full pattern learning

---

## 💰 Cost Breakdown

| Service | Cost | Notes |
|---------|------|-------|
| MongoDB Atlas | **FREE** | M0 free tier |
| Voyage AI | **FREE** | 200M free tokens |
| Ollama | **FREE** | Runs locally |
| GitHub | **FREE** | Public repos free |
| Slack | **FREE** | Free tier works |
| Jira | **Varies** | Depends on your plan |

**Total for hackathon: $0** (if using free tiers)

---

## ⚡ Quick Setup Priority

1. **Must have (system won't work):**
   - MongoDB Atlas
   - Voyage AI
   - Ollama

2. **Nice to have (adds features):**
   - GitHub (for code monitoring)
   - Slack (for team communication)
   - Jira (for ticket tracking)

3. **Can add later:**
   - Start with minimum, add integrations as needed

---

## 📝 .env File Structure

```bash
# REQUIRED (system won't work without these)
MONGODB_URI=...              # Required
VOYAGE_API_KEY=...           # Required
OLLAMA_MODEL=phi3:mini      # Required (just install Ollama)

# OPTIONAL (leave empty if not using)
GITHUB_TOKEN=...             # Optional
SLACK_BOT_TOKEN=...          # Optional
SLACK_APP_TOKEN=...          # Optional
JIRA_SERVER=...              # Optional
JIRA_EMAIL=...                # Optional
JIRA_API_TOKEN=...            # Optional
```

---

## 🔗 Where to Get Each Credential

1. **MongoDB Atlas:** https://cloud.mongodb.com
2. **Voyage AI:** https://dashboard.voyageai.com
3. **Ollama:** https://ollama.ai (install, no key needed)
4. **GitHub:** https://github.com/settings/tokens
5. **Slack:** https://api.slack.com/apps
6. **Jira:** https://id.atlassian.com/manage-profile/security/api-tokens

See [CREDENTIALS.md](CREDENTIALS.md) for detailed step-by-step instructions for each.


