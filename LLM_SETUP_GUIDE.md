# StockLogic AI - LLM Integration Setup Guide

## Overview

Your StockLogic AI system has been upgraded to use LLM APIs (OpenAI or Google Gemini) for generating intelligent, natural language responses. The system maintains a robust fallback to template-based responses if no LLM API is available.

---

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

This installs:
- `openai>=1.3.0` - OpenAI GPT integration
- `google-generativeai>=0.3.0` - Google Gemini integration
- Other existing dependencies (FastAPI, ChromaDB, sentence-transformers, etc.)

### 2. Configure API Keys

Create a `.env` file in your project root with API credentials:

```env
# OpenAI (Recommended for production)
OPENAI_API_KEY=sk-your-openai-api-key

# Google Gemini (Alternative)
GEMINI_API_KEY=your-gemini-api-key
```

**Get API Keys:**
- **OpenAI**: https://platform.openai.com/api-keys
- **Google Gemini**: https://ai.google.dev/tutorials/setup

### 3. Run the System

```bash
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Visit: `http://localhost:8000`

---

## Architecture

### How It Works

```
User Question
     ↓
Semantic Search (retrieve top-k relevant documents)
     ↓
LLM Generation with Retrieved Context
     ├─ Try OpenAI (GPT-4o-mini)
     ├─ Fallback: Try Google Gemini (Pro)
     └─ Fallback: Template-based response
     ↓
Structured Response (Decision + Explanation + Evidence + Confidence)
```

### Response Flow

1. **Retrieval Phase**: Semantic search finds top-k relevant inventory rules using embeddings
2. **LLM Generation Phase**: 
   - Formats retrieved rules as context
   - Sends to LLM with structured prompt
   - LLM generates natural language response
3. **Fallback Phase**: If LLM unavailable, uses template-based logic
4. **Output**: Structured JSON with decision, explanation, evidence, and confidence

---

## API Endpoints

### 1. **POST /ask** - Ask Questions with LLM Response

Request:
```json
{
  "question": "How should reorder point be adjusted for high demand variability in APAC?",
  "top_k": 5,
  "category": "Reorder Point",
  "region": "APAC",
  "policy_type": null
}
```

Response:
```json
{
  "decision_summary": "Increase reorder point by 20-30% to account for demand volatility",
  "explanation": "For APAC regions with high demand variability, the policy recommends...",
  "evidence": [
    {
      "rule": "High demand variability in APAC requires buffer stock...",
      "source": "inventory_policies.csv",
      "category": "Reorder Point",
      "confidence": 87.5
    }
  ],
  "confidence": 87.5,
  "question": "How should reorder point be adjusted...",
  "llm_provider": "openai",
  "filters": {"category": "Reorder Point", "region": "APAC"}
}
```

### 2. **POST /search** - Retrieve Relevant Documents

```json
{
  "query": "demand variability",
  "top_k": 8,
  "category": null,
  "region": "APAC"
}
```

### 3. **GET /health** - Check Service Health

```json
{
  "status": "healthy",
  "vector_index_count": 450,
  "llm_provider": "openai",
  "services": {
    "rag_engine": "active",
    "calculator": "active",
    "ingester": "active"
  }
}
```

### 4. **GET /llm-status** - Check LLM Configuration

```json
{
  "active_provider": "openai",
  "openai": {
    "configured": "configured",
    "status": "active"
  },
  "gemini": {
    "configured": "not_configured",
    "status": "inactive"
  },
  "fallback": "template-based (always available)"
}
```

---

## Response Format

### RAG Response Structure

```python
{
  "decision_summary": str,      # One-sentence actionable decision
  "explanation": str,            # 2-3 sentence detailed explanation
  "evidence": [                  # List of retrieved rules
    {
      "rule": str,               # The actual policy rule
      "source": str,             # Where rule came from
      "category": str,           # Policy category
      "confidence": float        # Confidence percentage (0-100)
    }
  ],
  "confidence": float,           # Overall confidence (0-100)
  "llm_provider": str,          # Which LLM was used
  "question": str               # Original question
}
```

---

## Prompt Engineering Details

### System Prompt (What the LLM Knows)

```
You are an inventory management expert. Use the provided context to answer the question accurately.
Do not make up information. Keep responses concise and business-friendly.
Do not hallucinate or use information outside the provided context.
```

### User Prompt (What We Ask)

```
Question: {user_query}

Context from inventory rules:
[Document 1]
Rule/Policy: ...
Category: ...
Region: ...
Condition: ...
Recommended Action: ...
Source: ...
Confidence: ...%

Please provide your response in the following EXACT format:

DECISION: [One-sentence actionable decision or recommendation]
EXPLANATION: [2-3 sentence detailed explanation based ONLY on the retrieved rules]
CONFIDENCE: [Percentage 0-100 based on how well the rules match the question]
```

### Response Format (What LLM Returns)

```
DECISION: Increase reorder point by 20-30% to account for volatile demand
EXPLANATION: Based on the retrieved policies for APAC region with high demand variability, 
the standard practice is to increase safety margins. The matched rule indicates a 20-30% 
increase is recommended when demand fluctuation exceeds 25%.
CONFIDENCE: 87
```

---

## Confidence Scoring

**How it's calculated:**
1. **Retrieval Confidence** (70%): Based on semantic similarity between question and retrieved documents
2. **Lexical Overlap** (15%): How well query terms match the policy text
3. **Metadata Alignment** (15%): How well filters (category, region) match

**LLM Confidence** (parsed from CONFIDENCE field in LLM response):
- Represents how well the retrieved context answers the specific question
- Range: 0-100%

**Final Confidence:**
- Uses LLM confidence if available
- Falls back to retrieval confidence
- Template-based uses average of top-3 document confidences

---

## Error Handling & Fallback

### Fallback Hierarchy

```
1. LLM Attempt (OpenAI or Gemini)
   ↓ (if fails)
2. Template-Based Response (always available)
```

### Common Scenarios

| Scenario | Handler | Response |
|----------|---------|----------|
| LLM API available & working | OpenAI/Gemini | Full LLM response with high quality |
| LLM API fails | Template fallback | Structured response from document metadata |
| No context docs found | Empty response | confidence=0%, explanation="No matching rules" |
| Malformed LLM response | Fallback parser | Best-effort extraction + fallback |

### Error Response Example

```json
{
  "decision_summary": "No specific policy found",
  "explanation": "Error during response generation: Connection timeout",
  "evidence": [],
  "confidence": 0.0,
  "llm_provider": "unavailable",
  "error": "Connection timeout"
}
```

---

## Configuration Options

### Environment Variables

```bash
# LLM Providers
OPENAI_API_KEY=sk-...           # Enable OpenAI
GEMINI_API_KEY=...              # Enable Google Gemini

# Optional: Override defaults
# OPENAI_MODEL=gpt-4o-mini      # Default model
# GEMINI_MODEL=gemini-pro       # Default model
```

### Code-Level Configuration

Edit `rag.py` to customize:

```python
# Temperature (creativity)
temperature=0.2  # Low for consistent, factual responses

# Max tokens
max_tokens=700   # Response length limit

# Similarity threshold
similarity_threshold=0.25  # Minimum relevance for retrieval
```

---

## Testing & Validation

### Test LLM Setup

```bash
# Check health and LLM status
curl http://localhost:8000/health
curl http://localhost:8000/llm-status

# Test retrieval
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{"query": "demand variability", "top_k": 5}'

# Test full RAG with LLM
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "What is the reorder point policy for APAC?", "top_k": 5}'
```

### Verify API Key Configuration

```python
# In Python
import os
from dotenv import load_dotenv

load_dotenv()
print("OpenAI:", "✓" if os.getenv("OPENAI_API_KEY") else "✗")
print("Gemini:", "✓" if os.getenv("GEMINI_API_KEY") else "✗")
```

---

## Performance Considerations

### Latency

- **Retrieval**: ~50-200ms (semantic search)
- **LLM Generation**: ~1-3 seconds (OpenAI) / ~2-4 seconds (Gemini)
- **Total**: ~2-5 seconds per request

### Cost

- **OpenAI GPT-4o-mini**: ~$0.0001-0.0005 per request
- **Google Gemini**: Free tier available (generous limits)

### Rate Limits

- **OpenAI**: 3,500 RPM (free tier), higher with paid plan
- **Google Gemini**: 60 requests/minute (free tier)

---

## Security Best Practices

1. **Never commit API keys** to version control
   ```bash
   # Add to .gitignore
   .env
   *.key
   *.secret
   ```

2. **Use environment variables** for API keys
   ```bash
   export OPENAI_API_KEY="sk-..."
   ```

3. **Rotate keys periodically** in production

4. **Monitor API usage** for unusual activity

5. **Validate user input** (already done in FastAPI/Pydantic)

---

## Troubleshooting

### Problem: "No LLM API available; using local retrieval only"

**Solution**: Check `.env` file for correct API keys
```bash
echo $OPENAI_API_KEY  # Should show your key
```

### Problem: "OpenAI generation failed"

**Solution**: 
- Check API key validity: https://platform.openai.com/api-keys
- Check account balance
- Check network connectivity
- Review logs for specific error

### Problem: "Gemini response parsing failed"

**Solution**:
- Verify Gemini API key is correct
- Check if API key has required scopes
- Ensure gemini-pro model is available in your region

### Problem: LLM responses are hallucinating

**Solution**:
- Lower temperature from 0.2 to 0.1
- Ensure relevant documents are being retrieved
- Add more specific filters (category, region)
- Check that source data is accurate

---

## Next Steps

1. ✅ Install dependencies: `pip install -r requirements.txt`
2. ✅ Configure `.env` with API keys
3. ✅ Start server: `python -m uvicorn main:app --reload`
4. ✅ Test endpoints: `curl http://localhost:8000/health`
5. ✅ Monitor logs for any issues
6. ✅ Use `/llm-status` to verify configuration

---

## Example Queries

```python
# Example 1: Policy question
{
  "question": "How should reorder point be adjusted for high demand variability in APAC?",
  "top_k": 5,
  "category": "Reorder Point",
  "region": "APAC"
}

# Example 2: Regional question
{
  "question": "What are the inventory policies for seasonal demand in Europe?",
  "top_k": 8,
  "category": "Seasonal Demand",
  "region": "Europe"
}

# Example 3: General question (no filters)
{
  "question": "What is the formula for safety stock at 95% service level?",
  "top_k": 5
}
```

---

## Support & Resources

- **OpenAI Docs**: https://platform.openai.com/docs
- **Google Gemini Docs**: https://ai.google.dev/tutorials/python_quickstart
- **FastAPI Docs**: https://fastapi.tiangolo.com
- **ChromaDB Docs**: https://docs.trychroma.com

---

**Version**: 2.0.0 (LLM-Enhanced)  
**Last Updated**: 2024
