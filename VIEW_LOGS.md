# How to View Logs

## 🎯 Quick Access

**Web UI (Easiest):**
- Go to: **http://localhost:8000/logs**
- Auto-refreshes every 2 seconds
- Adjustable number of lines (10-1000)
- Click "Auto-refresh" to watch in real-time

## 📺 Terminal Options

### Option 1: Real-time Logs (Recommended for Development)
```bash
tail -f /tmp/web_ui.log
```
This shows all logs as they happen in real-time.

### Option 2: Filtered Logs (See Only Important Stuff)
```bash
tail -f /tmp/web_ui.log | grep -E 'Status|Answer|Slack|Error|INFO|ERROR' --color=always
```
This shows only status updates, answers, Slack calls, and errors.

### Option 3: Last N Lines
```bash
tail -n 50 /tmp/web_ui.log
```
Shows the last 50 lines (change 50 to any number).

### Option 4: Search for Specific Terms
```bash
tail -f /tmp/web_ui.log | grep -i "slack\|error\|status" --color=always
```

## 🔌 API Endpoint

Get logs via API:
```bash
curl http://localhost:8000/api/logs?lines=100
```

## 📍 Log File Location

- **File:** `/tmp/web_ui.log`
- Contains: All server logs, status updates, errors, API calls

## 💡 Pro Tips

1. **Keep logs open in a separate terminal** while testing
2. **Use the web UI** (`/logs`) for a clean, scrollable view
3. **Filter with grep** to see only what you care about
4. **Watch for status updates** - they show what the agent is doing step-by-step

## 🎨 What You'll See

- `Status: Analyzing question...` - LLM analyzing your question
- `Status: Calling slack API...` - Making API calls
- `Status: Fetching Slack data...` - Getting data from Slack
- `Status: Generating answer...` - Creating the final answer
- `INFO:` - General server info
- `ERROR:` - Any errors that occur


