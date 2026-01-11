# Slack API Scope Fix

## Issue
The Slack API is returning: `missing_scope` error. It needs `channels:read` scope.

## Current Scopes
Your bot has:
- `channels:history` ✅
- `groups:history` ✅
- `users:read` ✅

## Missing Scopes
You need to add:
- `channels:read` ❌ (to list channels)
- `groups:read` ❌ (to list private channels)
- `mpim:read` ❌ (to list group DMs)
- `im:read` ❌ (to list DMs)

## How to Fix

1. Go to https://api.slack.com/apps
2. Select your app
3. Go to **"OAuth & Permissions"** in sidebar
4. Scroll to **"Bot Token Scopes"**
5. Click **"Add an OAuth Scope"**
6. Add these scopes:
   - `channels:read`
   - `groups:read`
   - `mpim:read`
   - `im:read`
7. Scroll up and click **"Reinstall to Workspace"**
8. Approve the new permissions

After reinstalling, the Slack integration will work!


