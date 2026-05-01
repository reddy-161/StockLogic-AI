# StockLogic AI - Quick Reference Card

## 🚀 Quick Setup (Copy-Paste Ready)

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Set API Keys
```bash
# Create .env file
cat > .env << EOF
OPENAI_API_KEY=sk-your-key-here
GEMINI_API_KEY=your-gemini-key-here
EOF
```

### 3. Start Server
```bash
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 4. Test It Works
```bash
curl http://localhost:8000/health
curl http://localhost:8000/llm-status
```

---

## 📡 API Endpoints Quick Reference

### Health Check
```bash
GET /health
```
Returns: Service status, LLM provider, vector count

### LLM Configuration Status
```bash
GET /llm-status
```
Returns: Which LLM is active, what's configured

### Ask Question (LLM Response)
```bash
POST /ask
```
Request:
```json
{
  "question": "Your question here?",
  "top_k": 5,
  "category": "Optional category",
  "region": "Optional region"
}
```

Response:
```json
{
  "decision_summary": "Actionable decision",
  "explanation": "Detailed explanation",
  "evidence": [{
    "rule": "Policy rule",
    "source": "Source",
    "category": "Category",
    "confidence": 87.5
  }],
  "confidence": 87.5,
  "llm_provider": "openai",
  "question": "Your question",
  "filters": {...}
}
```

### Search Documents
```bash
POST /search
```
Request:
```json
{
  "query": "search term",
  "top_k": 5,
  "category": "Optional",
  "region": "Optional"
}
```

### Calculator Endpoints
```bash
POST /calculate/rop     # Reorder Point
POST /calculate/eoq     # Economic Order Quantity
POST /calculate/safety_stock  # Safety Stock
GET /calculate/turnover  # Inventory Turnover
GET /filters            # Available filter options
```

---

## 🧪 Test Commands (Copy-Paste)

### Test Health
```bash
curl http://localhost:8000/health | jq
```

### Test LLM Status
```bash
curl http://localhost:8000/llm-status | jq
```

### Test Search
```bash
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{"query": "demand variability", "top_k": 5}' | jq
```

### Test RAG with LLM (APAC Region)
```bash
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{
    "question": "How should reorder point be adjusted for high demand variability in APAC?",
    "top_k": 5,
    "category": "Reorder Point",
    "region": "APAC"
  }' | jq
```

### Test RAG with LLM (No Filters)
```bash
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What is the safety stock formula for 95% service level?",
    "top_k": 5
  }' | jq
```

### Run Full Test Suite
```bash
python test_llm_rag.py
```

---

## 🔑 API Key Setup

### OpenAI
1. Go to: https://platform.openai.com/api-keys
2. Create new key
3. Add to `.env`: `OPENAI_API_KEY=sk-...`

### Google Gemini
1. Go to: https://ai.google.dev/
2. Create API key
3. Add to `.env`: `GEMINI_API_KEY=...`

---

## 📊 Response Fields Explained

| Field | Meaning | Example |
|-------|---------|---------|
| `decision_summary` | One-sentence action | "Increase ROP by 20-30%" |
| `explanation` | 2-3 sentence details | "For APAC..." |
| `evidence` | Supporting rules (top 3) | Array of policy rules |
| `confidence` | Trust score (0-100%) | 87.5 |
| `llm_provider` | Which LLM used | "openai" or "gemini" |
| `question` | Your original question | "How should..." |
| `filters` | Applied filters | {"region": "APAC"} |

---

## 🐛 Troubleshooting Checklist

- [ ] Server running? `curl http://localhost:8000/health`
- [ ] API keys configured? `curl http://localhost:8000/llm-status`
- [ ] Dependencies installed? `pip list | grep openai`
- [ ] .env file exists? `ls -la .env`
- [ ] Can search? `curl -X POST http://localhost:8000/search -d '...'`
- [ ] Can ask? `curl -X POST http://localhost:8000/ask -d '...'`
- [ ] Response has llm_provider? Check the `llm_provider` field

---

## 💡 Example Workflows

### Workflow 1: General Question
```bash
# Just ask a question, no filters
curl -X POST http://localhost:8000/ask \
  -d '{"question": "Tell me about safety stock"}'
```

### Workflow 2: Regional Policy
```bash
# Ask about specific region
curl -X POST http://localhost:8000/ask \
  -d '{"question": "Inventory policies for Europe", "region": "Europe"}'
```

### Workflow 3: Category-Specific
```bash
# Ask about specific category
curl -X POST http://localhost:8000/ask \
  -d '{"question": "ROP calculation", "category": "Reorder Point"}'
```

### Workflow 4: Combined Filters
```bash
# Specific region + category
curl -X POST http://localhost:8000/ask \
  -d '{
    "question": "How to handle ROP in APAC with high volatility?",
    "category": "Reorder Point",
    "region": "APAC",
    "top_k": 8
  }'
```

---

## ⚡ Performance Tips

| Want | Do |
|------|----|-|
| Faster responses | Lower `top_k` (e.g., 3 instead of 8) |
| Better quality | Increase `top_k` (e.g., 10 instead of 5) |
| Reduce hallucination | Lower `temperature` in rag.py (0.1 instead of 0.2) |
| Cheaper | Use Gemini (free tier) instead of OpenAI |
| Consistent | Use template-based fallback (no LLM cost) |

---

## 🎯 Common Questions

**Q: How long does a request take?**  
A: 2-5 seconds (search + LLM generation)

**Q: How much does it cost?**  
A: ~$0.0001-0.0005 per request with OpenAI, or free with Gemini

**Q: What if LLM API fails?**  
A: Falls back to template-based response automatically

**Q: Can I use both OpenAI and Gemini?**  
A: Yes! Set both keys. System uses OpenAI first, then Gemini

**Q: How to ensure no hallucination?**  
A: Lower temperature, add filters, verify source data

**Q: Can I deploy this?**  
A: Yes! It's production-ready. Just set env vars and run

---

## 📝 Response Examples

### Example 1: High Confidence Response (LLM)
```json
{
  "decision_summary": "Increase reorder point by 20-30%",
  "explanation": "For APAC with demand variability >25%, policy recommends safety multiplier of 1.3",
  "confidence": 92.3,
  "llm_provider": "openai",
  "evidence": [{
    "rule": "High variability in APAC: ROP × 1.3",
    "source": "inventory_policies.csv",
    "confidence": 95.0
  }]
}
```

### Example 2: Template Fallback Response
```json
{
  "decision_summary": "Apply policy from matched rules",
  "explanation": "Based on retrieved policies matching: your question",
  "confidence": 78.5,
  "llm_provider": "template-based fallback"
}
```

### Example 3: Error Response
```json
{
  "decision_summary": "No specific policy found",
  "explanation": "Error during response generation",
  "confidence": 0.0,
  "llm_provider": "unavailable",
  "error": "Connection timeout"
}
```

---

## 🔗 Useful Links

- 📖 [Full Setup Guide](./LLM_SETUP_GUIDE.md)
- 📊 [Upgrade Summary](./UPGRADE_SUMMARY.md)
- 🧪 [Test Script](./test_llm_rag.py)
- 🎯 [OpenAI API Docs](https://platform.openai.com/docs)
- 🎯 [Gemini API Docs](https://ai.google.dev/)
- 📡 [FastAPI Docs](https://fastapi.tiangolo.com)

---

## ✅ Next Steps

1. **Setup**
   - [ ] Install requirements
   - [ ] Create .env file
   - [ ] Start server

2. **Test**
   - [ ] Run health check
   - [ ] Run test suite
   - [ ] Verify LLM provider

3. **Integrate**
   - [ ] Call /ask endpoint
   - [ ] Display responses
   - [ ] Monitor confidence

4. **Deploy**
   - [ ] Set env vars
   - [ ] Run in production
   - [ ] Monitor errors

---

**Made with ❤️ for StockLogic AI**  
Version 2.0.0 - LLM Enhanced
