# Quick .env Setup Guide

## Step 1: MongoDB Atlas (Required)

1. Go to https://cloud.mongodb.com
2. Sign up for free account
3. Create a free cluster (M0 - Shared)
4. **Database Access:**
   - Click "Database Access"
   - Click "Add New Database User"
   - Choose "Password" authentication
   - Create username/password (save these!)
   - Click "Add User"
5. **Network Access:**
   - Click "Network Access"
   - Click "Add IP Address"
   - Click "Allow Access from Anywhere" (or add your IP)
6. **Get Connection String:**
   - Click "Connect" on your cluster
   - Choose "Connect your application"
   - Copy the connection string
   - Replace `<password>` with your database user password
   - Replace `<username>` with your database username

**Example:**
```
MONGODB_URI=mongodb+srv://myuser:mypassword@cluster0.abc123.mongodb.net/?retryWrites=true&w=majority
```

---

## Step 2: Voyage AI (Required)

1. Go to https://dashboard.voyageai.com
2. Sign up with email (free)
3. Go to **Organization > API Keys**
4. Click **"Create new secret key"**
5. Name it (e.g., "Onboarding Agent")
6. **Copy the key immediately** (you won't see it again!)

**Example:**
```
VOYAGE_API_KEY=pa-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

**Note:** You get 200 million free tokens - more than enough!

---

## Step 3: Ollama (Required - Local)

1. Install Ollama: https://ollama.ai
   ```bash
   # macOS
   brew install ollama
   ```
2. Start Ollama server:
   ```bash
   ollama serve
   ```
3. Pull the model (in another terminal):
   ```bash
   ollama pull phi3:mini
   ```

**No API key needed!** Just make sure Ollama is running.

**Example:**
```
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=phi3:mini
```

---

## Step 4: Optional Integrations

### GitHub (Optional)
- Go to https://github.com/settings/tokens
- Generate new token (classic)
- Select `repo` scope
- Copy token

### Slack (Optional)
- Go to https://api.slack.com/apps
- Create new app
- Get Bot Token and App Token
- See CREDENTIALS.md for detailed steps

### Jira (Optional)
- Go to https://id.atlassian.com/manage-profile/security/api-tokens
- Create API token
- Use your Jira email

---

## Quick Copy-Paste Template

After getting your credentials, edit `.env`:

```bash
# Required
MONGODB_URI=mongodb+srv://YOUR_USER:YOUR_PASSWORD@YOUR_CLUSTER.mongodb.net/?retryWrites=true&w=majority
VOYAGE_API_KEY=pa-YOUR_KEY_HERE

# Ollama (already set, just make sure Ollama is running)
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=phi3:mini

# Optional (leave empty if not using)
GITHUB_TOKEN=
SLACK_BOT_TOKEN=
SLACK_APP_TOKEN=
JIRA_SERVER=
JIRA_EMAIL=
JIRA_API_TOKEN=
```

---

## Verify Setup

```bash
# Activate virtual environment
source venv/bin/activate

# Test MongoDB connection (will fail if wrong, but shows it's trying)
python -c "from config.settings import settings; print('✅ Settings loaded')"

# Test Ollama
ollama list  # Should show phi3:mini
```

---

## Need Help?

- See [CREDENTIALS.md](CREDENTIALS.md) for detailed credential setup
- See [QUICKSTART.md](QUICKSTART.md) for full setup guide
- See [OLLAMA_SETUP.md](OLLAMA_SETUP.md) for Ollama-specific help


