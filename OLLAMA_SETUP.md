# Ollama Setup Guide

Ollama is a local LLM runner that's completely free and runs on your machine.

## Quick Setup

1. **Install Ollama:**
   ```bash
   # macOS
   brew install ollama
   
   # Or download from https://ollama.ai
   ```

2. **Pull a Model:**
   ```bash
   # Recommended: Phi-3 Mini (3.8B, best small model - strong reasoning)
   ollama pull phi3:mini
   
   # Or try other models:
   ollama pull llama3.2:1b    # 1B, very small
   ollama pull gemma2:2b      # 2B, good balance
   ollama pull mistral        # 7B, larger but high quality
   ollama pull codellama      # 7B, good for code
   ```

3. **Verify Installation:**
   ```bash
   ollama list  # Should show your pulled models
   ```

4. **Test:**
   ```bash
   ollama run mistral "Hello, how are you?"
   ```

## Model Recommendations

| Model | Size | Quality | Best For |
|-------|------|---------|----------|
| **phi3:mini** | 3.8B | ⭐⭐⭐⭐⭐ | Best small model - strong reasoning (recommended) |
| llama3.2:1b | 1B | ⭐⭐⭐⭐ | Very small systems |
| gemma2:2b | 2B | ⭐⭐⭐⭐ | Good balance of size/quality |
| mistral | 7B | ⭐⭐⭐⭐⭐ | Larger but high quality |
| codellama | 7B | ⭐⭐⭐⭐ | Code-related tasks |

## Configuration

In your `.env` file:
```bash
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=phi3:mini
```

## Troubleshooting

**"Connection refused" error:**
- Make sure Ollama is running: `ollama serve`
- Check if port 11434 is available

**"Model not found" error:**
- Pull the model: `ollama pull mistral`
- Verify: `ollama list`

**Slow responses:**
- Use a smaller model: `phi-2` (2.7B)
- Or use GPU if available (Ollama auto-detects)

## Benefits

✅ **Free** - No API costs
✅ **Private** - Runs locally, no data sent to cloud
✅ **Fast** - No network latency
✅ **Offline** - Works without internet
✅ **Small** - 7B models run on most machines

## System Requirements

- **RAM**: 8GB+ recommended (16GB for best performance)
- **Storage**: ~4GB per 7B model
- **CPU**: Any modern CPU works (GPU optional but faster)

