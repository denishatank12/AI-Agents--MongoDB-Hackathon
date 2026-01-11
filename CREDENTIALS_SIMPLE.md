# Credentials - One Line Each

## Required

- **MONGODB_URI** → Put in `.env` → Get from: https://cloud.mongodb.com (create cluster, get connection string)
- **VOYAGE_API_KEY** → Put in `.env` → Get from: https://dashboard.voyageai.com (Organization > API Keys)
- **OLLAMA_MODEL** → Put in `.env` (default: `phi3:mini`) → Get from: Install https://ollama.ai, then `ollama pull phi3:mini`

## Optional

- **GITHUB_TOKEN** → Put in `.env` → Get from: https://github.com/settings/tokens (create Personal Access Token)
- **GITHUB_ORG** → Put in `.env` → Your GitHub organization name (optional)
- **SLACK_BOT_TOKEN** → Put in `.env` → Get from: https://api.slack.com/apps (create app, get Bot Token `xoxb-...`)
- **SLACK_APP_TOKEN** → Put in `.env` → Get from: https://api.slack.com/apps (create app, get App Token `xapp-...`)
- **JIRA_SERVER** → Put in `.env` → Your Jira URL (e.g., `https://company.atlassian.net`)
- **JIRA_EMAIL** → Put in `.env` → Your Jira account email
- **JIRA_API_TOKEN** → Put in `.env` → Get from: https://id.atlassian.com/manage-profile/security/api-tokens


