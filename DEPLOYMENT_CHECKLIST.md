# StockLogic AI - Deployment Checklist

## Pre-Deployment Verification

Use this checklist to ensure everything is ready for production deployment.

---

## ✅ Development Environment Check

### Dependencies
- [ ] Python 3.8+ installed
- [ ] Virtual environment created: `.venv/`
- [ ] Requirements installed: `pip install -r requirements.txt`
- [ ] Verify installations:
  ```bash
  pip show openai google-generativeai fastapi
  ```

### API Keys Configured
- [ ] `.env` file created in project root
- [ ] `OPENAI_API_KEY` set (or `GEMINI_API_KEY`)
- [ ] API keys verified (not test keys):
  ```bash
  # Check in Python
  from dotenv import load_dotenv; import os
  load_dotenv()
  print("OpenAI Key:", os.getenv("OPENAI_API_KEY")[:10] + "...")
  print("Gemini Key:", os.getenv("GEMINI_API_KEY")[:10] + "..." if os.getenv("GEMINI_API_KEY") else "Not set")
  ```
- [ ] `.env` added to `.gitignore`
- [ ] `.env.example` created with placeholder keys

### Local Testing
- [ ] Server starts without errors:
  ```bash
  python -m uvicorn main:app --reload
  ```
- [ ] All endpoints respond:
  ```bash
  curl http://localhost:8000/health
  curl http://localhost:8000/llm-status
  curl -X POST http://localhost:8000/ask -d '{"question":"test"}'
  ```
- [ ] Test suite passes:
  ```bash
  python test_llm_rag.py
  ```
- [ ] Response includes `llm_provider` field
- [ ] Confidence scores are reasonable (>0%)
- [ ] No errors in logs

---

## 🔧 Code Quality Check

### Static Analysis
- [ ] No syntax errors:
  ```bash
  python -m py_compile rag.py main.py
  ```
- [ ] Code follows PEP 8 (optional):
  ```bash
  pip install flake8
  flake8 rag.py main.py --max-line-length=120
  ```

### Error Handling
- [ ] All endpoints have try-catch blocks
- [ ] Error responses return proper HTTP status codes
- [ ] Logging captures errors appropriately

### Security
- [ ] No hardcoded secrets in code
- [ ] API keys only from environment variables
- [ ] CORS configured appropriately (consider restricting for production)
- [ ] Input validation in place (Pydantic models)

---

## 📊 Performance Baseline

Establish baseline metrics before production:

- [ ] Record average response time
  ```bash
  time curl -X POST http://localhost:8000/ask \
    -d '{"question":"test question"}'
  ```
- [ ] Record LLM provider latency
  - OpenAI: expect 1-3 seconds
  - Gemini: expect 2-4 seconds
- [ ] Test with multiple concurrent requests:
  ```bash
  ab -n 10 -c 5 http://localhost:8000/health
  ```
- [ ] Estimate monthly costs:
  - OpenAI: requests × $0.0003 (average)
  - Gemini: free with rate limits

---

## 🚀 Production Deployment

### Environment Setup

**Production `.env` file:**
```env
# API Keys (use production keys, never dev keys)
OPENAI_API_KEY=sk-prod-...
GEMINI_API_KEY=prod-gemini-key-...

# Optional: FastAPI settings
LOG_LEVEL=INFO
DEBUG=false
```

- [ ] Use production API keys (not test keys)
- [ ] API keys have appropriate rate limits
- [ ] Set `DEBUG=false` for production
- [ ] Set `LOG_LEVEL=INFO` (not DEBUG)

### Server Configuration

**Production startup:**
```bash
# Using Gunicorn (recommended)
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:8000 main:app

# Or with Uvicorn workers
pip install uvicorn-gunicorn
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```

- [ ] Use production ASGI server (Gunicorn/Uvicorn, not `--reload`)
- [ ] Configure appropriate number of workers (typically 2-4 × CPU cores)
- [ ] Bind to `0.0.0.0:8000` or specific IP
- [ ] Enable HTTPS/SSL in reverse proxy (not in FastAPI)

### Reverse Proxy (Nginx/Apache)

**Nginx example:**
```nginx
server {
    listen 443 ssl http2;
    server_name yourdomain.com;

    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;

    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # Timeouts for LLM calls
        proxy_connect_timeout 10s;
        proxy_send_timeout 30s;
        proxy_read_timeout 30s;
    }
}
```

- [ ] HTTPS/TLS configured
- [ ] Appropriate timeouts set (LLM calls need 10-30s)
- [ ] Headers configured correctly

### Monitoring & Logging

- [ ] Logging configured to file:
  ```python
  import logging
  logging.basicConfig(
      filename='stocklogic.log',
      level=logging.INFO,
      format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
  )
  ```

- [ ] Log rotation configured (e.g., using `logrotate`)
- [ ] Health endpoint monitored (e.g., Uptime Robot)
- [ ] Error alerts configured (e.g., if health check fails)
- [ ] API usage tracked:
  ```bash
  # In logs or monitoring dashboard
  - Response times
  - Error rates
  - LLM provider usage
  - Confidence score distribution
  ```

### Database/Storage

- [ ] ChromaDB vector database backed up:
  ```bash
  cp -r vector_db/ backup/vector_db_$(date +%Y%m%d)
  ```
- [ ] Regular backup schedule (daily/weekly)
- [ ] Backup verification process

---

## 🔐 Security Checklist

### API Key Security
- [ ] API keys in `.env` (not in code)
- [ ] `.env` file permissions: `600` (read/write owner only)
  ```bash
  chmod 600 .env
  ```
- [ ] `.env` added to `.gitignore`
- [ ] `.env` not checked into version control
- [ ] Keys rotated regularly (monthly recommended)
- [ ] Monitor key usage for anomalies

### Network Security
- [ ] HTTPS/TLS enabled (not HTTP in production)
- [ ] CORS configured appropriately:
  ```python
  # For production, restrict origins
  allow_origins=["https://yourdomain.com"]  # not "*"
  ```
- [ ] Rate limiting configured:
  ```python
  # Consider adding rate limiting middleware
  ```
- [ ] DDoS protection in place (e.g., Cloudflare)

### Application Security
- [ ] Input validation enforced (Pydantic models)
- [ ] No sensitive data in logs
- [ ] SQL injection not possible (using embeddings, not SQL)
- [ ] CSRF protection (if using sessions)

---

## 📈 Performance Optimization

### Caching
- [ ] Implement response caching for frequent queries
- [ ] Cache TTL configured (e.g., 1 hour)

### Database
- [ ] ChromaDB optimized for production:
  ```bash
  # Ensure vector_db exists and is indexed
  ```
- [ ] Regular defragmentation/maintenance

### API Rate Limiting
- [ ] Rate limits enforced:
  ```bash
  # Example: 100 requests per hour per IP
  ```

### Timeouts
- [ ] Connection timeout: 10s
- [ ] Read timeout: 30s (for LLM calls)
- [ ] Write timeout: 30s

---

## 🧪 Production Testing

### Smoke Tests (Run in production)
- [ ] `/health` endpoint responsive
- [ ] `/llm-status` shows correct provider
- [ ] `/ask` returns valid response within timeout
- [ ] Error handling works (e.g., timeout response)

### Load Testing
```bash
# Install Apache Bench
ab -n 100 -c 10 http://yourdomain.com/health

# Or use locust
pip install locust
# Create loadtest script and run
```

- [ ] System handles expected load
- [ ] Response times acceptable (<5s for LLM calls)
- [ ] No crashes under load

### Failover Testing
- [ ] Disable OpenAI key, verify Gemini fallback
- [ ] Disable both, verify template fallback
- [ ] Network error handling
- [ ] Rate limit handling

---

## 📊 Monitoring Dashboard Setup

### Metrics to Track

**Performance:**
- [ ] Response time (avg, p95, p99)
- [ ] Requests per minute
- [ ] Error rate
- [ ] LLM generation time

**Usage:**
- [ ] Question count by category/region
- [ ] LLM provider distribution (OpenAI vs Gemini)
- [ ] Average confidence scores
- [ ] Top questions asked

**Health:**
- [ ] API availability uptime
- [ ] Error logs
- [ ] API quota usage
- [ ] Database performance

### Tools
- [ ] Application Performance Monitoring (APM):
  - Prometheus + Grafana
  - DataDog
  - New Relic
- [ ] Error Tracking:
  - Sentry
  - Rollbar
- [ ] Log Aggregation:
  - ELK Stack
  - CloudWatch
  - Splunk

---

## 🔄 Maintenance Plan

### Daily
- [ ] Check health endpoint (`/health`)
- [ ] Monitor error logs
- [ ] Verify API quota not exceeded

### Weekly
- [ ] Review performance metrics
- [ ] Check confidence score distribution
- [ ] Review error patterns

### Monthly
- [ ] Rotate API keys
- [ ] Database optimization/maintenance
- [ ] Backup verification
- [ ] Security audit

### Quarterly
- [ ] Update dependencies (security patches)
- [ ] Capacity planning (growing needs?)
- [ ] Cost analysis (usage optimization?)

---

## 📋 Pre-Launch Checklist

Final checklist before going live:

### Code
- [ ] All changes committed and pushed
- [ ] README/documentation updated
- [ ] Version number bumped (2.0.0)
- [ ] Changelog updated

### Configuration
- [ ] Production `.env` configured
- [ ] API keys verified (production keys)
- [ ] CORS configured for production domain
- [ ] Database backups in place

### Infrastructure
- [ ] Server provisioned (CPU, RAM, disk)
- [ ] Reverse proxy configured
- [ ] SSL/TLS certificate installed
- [ ] Firewall rules configured

### Monitoring
- [ ] Logging configured
- [ ] Alerts configured
- [ ] Monitoring dashboard set up
- [ ] Backup verification automated

### Testing
- [ ] Smoke tests passed
- [ ] Load tests passed
- [ ] Security tests passed
- [ ] Failover tests passed

### Documentation
- [ ] API documentation updated
- [ ] Deployment guide documented
- [ ] Runbook created
- [ ] Team trained

### Compliance
- [ ] API terms of service reviewed
- [ ] Data privacy policies compliant
- [ ] Security audit completed
- [ ] Backup and recovery plan documented

---

## 🚀 Deployment Steps

### 1. Pre-Deployment (1 day before)
```bash
# Final testing
python test_llm_rag.py

# Backup current database
cp -r vector_db backup/vector_db_$(date +%Y%m%d_%H%M%S)

# Verify all dependencies
pip install -r requirements.txt --upgrade
```

### 2. Deployment
```bash
# Update code
git pull origin main

# Install/update dependencies
pip install -r requirements.txt

# Run migrations/setup if needed
# python setup.py

# Start production server
gunicorn -w 4 -b 0.0.0.0:8000 main:app --daemon

# Verify health
curl http://localhost:8000/health
```

### 3. Post-Deployment (1 hour)
- [ ] Monitor logs for errors
- [ ] Check response times
- [ ] Monitor API usage
- [ ] Run smoke tests
- [ ] Notify team of successful deployment

---

## 🚨 Rollback Plan

If issues occur:

### Quick Rollback
```bash
# Stop current server
pkill -f gunicorn

# Restore previous database (if needed)
cp -r backup/vector_db_PREVIOUS vector_db

# Checkout previous code
git checkout main~1

# Restart with previous version
gunicorn -w 4 -b 0.0.0.0:8000 main:app --daemon
```

### Document Rollback
- [ ] Note what failed
- [ ] Update deployment guide
- [ ] Add prevention measures

---

## 📞 Runbook

### Issue: High Response Time

1. Check LLM API status (OpenAI/Gemini dashboard)
2. Check network latency
3. Review active queries
4. Consider reducing `top_k`
5. Scale to additional workers if needed

### Issue: API Errors

1. Check `/health` endpoint
2. Review error logs
3. Verify API keys still valid
4. Check API quota
5. Restart service if needed

### Issue: High Confidence Scores Wrong

1. Review retrieved documents accuracy
2. Check if source data is correct
3. Adjust LLM temperature if hallucinating
4. Verify filters are working

### Issue: Service Unavailable

1. Check if server is running: `ps aux | grep gunicorn`
2. Check if port 8000 is listening: `netstat -tlnp | grep 8000`
3. Review recent logs: `tail -100 stocklogic.log`
4. Restart service: `pkill -f gunicorn && gunicorn ...`

---

## ✅ Go-Live Approval

- [ ] Project Lead: _______________  Date: _______
- [ ] DevOps: _______________  Date: _______
- [ ] Security: _______________  Date: _______
- [ ] QA: _______________  Date: _______

**Notes:**
_________________________________________________

---

**Deployment Date:** _______________
**Deployed By:** _______________
**Production URL:** _______________

---

**Version**: 2.0.0
**Last Updated**: 2024
