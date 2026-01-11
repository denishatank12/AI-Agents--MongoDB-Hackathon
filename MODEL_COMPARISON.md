# Ollama Model Comparison (2026)

## Best Small High-Quality Models

### 🏆 Recommended: Phi-3 Mini (3.8B)

**Why it's the best:**
- ✅ **Strong reasoning capabilities** - Microsoft's latest small model
- ✅ **Efficient** - Runs well on laptops and mobile devices
- ✅ **3.8B parameters** - Sweet spot between size and quality
- ✅ **Excellent for agentic tasks** - Good at following instructions

**Pull command:**
```bash
ollama pull phi3:mini
```

**Use case:** Best overall choice for the onboarding agent - strong reasoning for tool selection and question answering.

---

### Other Good Options

#### Llama 3.2 (1B)
- **Size:** 1B parameters (~700MB)
- **Quality:** ⭐⭐⭐⭐
- **Best for:** Very resource-constrained systems
- **Pull:** `ollama pull llama3.2:1b`

#### Gemma 2 (2B)
- **Size:** 2B parameters (~1.4GB)
- **Quality:** ⭐⭐⭐⭐
- **Best for:** Good balance of size and quality
- **Pull:** `ollama pull gemma2:2b`

#### Mistral (7B)
- **Size:** 7B parameters (~4.1GB)
- **Quality:** ⭐⭐⭐⭐⭐
- **Best for:** When you have more RAM and want maximum quality
- **Pull:** `ollama pull mistral`

#### CodeLlama (7B)
- **Size:** 7B parameters (~4.1GB)
- **Quality:** ⭐⭐⭐⭐
- **Best for:** Code-related tasks and technical questions
- **Pull:** `ollama pull codellama`

---

## Performance Comparison

| Model | Size | RAM Needed | Speed | Reasoning | Code | Overall |
|-------|------|------------|-------|-----------|------|---------|
| **phi3:mini** | 3.8B | 6GB | Fast | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ |
| llama3.2:1b | 1B | 2GB | Very Fast | ⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐ |
| gemma2:2b | 2B | 4GB | Fast | ⭐⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐⭐ |
| mistral | 7B | 10GB | Medium | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ |
| codellama | 7B | 10GB | Medium | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ |

---

## System Requirements

- **Phi-3 Mini:** 6GB RAM recommended
- **Llama 3.2 1B:** 2GB RAM minimum
- **Gemma 2 2B:** 4GB RAM recommended
- **Mistral/CodeLlama:** 10GB RAM recommended

---

## Why Phi-3 Mini for This Project?

1. **Strong reasoning** - Perfect for MCP tool selection and routing
2. **Efficient** - Runs fast on most systems
3. **Good instruction following** - Important for agentic workflows
4. **Balanced** - Not too small (like 1B) but not too large (like 7B)

---

## Quick Start

```bash
# Install Ollama
brew install ollama  # or download from ollama.ai

# Pull Phi-3 Mini (recommended)
ollama pull phi3:mini

# Test it
ollama run phi3:mini "What is the best way to onboard new team members?"

# Update .env
OLLAMA_MODEL=phi3:mini
```


