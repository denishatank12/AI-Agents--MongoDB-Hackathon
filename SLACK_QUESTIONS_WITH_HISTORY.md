# Questions You Can Ask With `channels:history` Permission

With `channels:history`, you can read messages from channels **if you know the channel name or ID**.

## ✅ Questions That Work:

1. **"Show me recent messages from #general channel"**
   - Works if you specify the channel name

2. **"What was discussed in the engineering channel recently?"**
   - Works if channel name is provided

3. **"Get messages from channel C1234567890"**
   - Works with channel ID

4. **"Show me what happened in #announcements in the last 24 hours"**
   - Works with time-based queries

5. **"What are the recent messages in the #random channel?"**
   - Works for specific channel queries

## ❌ Questions That DON'T Work (need `channels:read`):

- "Show me all channels in Slack" ❌
- "List all available channels" ❌
- "What channels are there?" ❌

**Note:** You need to know the channel name (like `#general`) or channel ID to read its history. Without `channels:read`, you can't list channels first.


