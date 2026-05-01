"""
Integration Examples for StockLogic AI LLM-Enhanced RAG System
Shows how to integrate the /ask endpoint into your applications
"""

import requests
import json
from typing import Dict, Any, Optional

# ============================================================================
# EXAMPLE 1: Simple Python Integration
# ============================================================================

class StockLogicAIClient:
    """Simple client for StockLogic AI RAG system"""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
    
    def ask(self, 
            question: str,
            category: Optional[str] = None,
            region: Optional[str] = None,
            top_k: int = 5) -> Dict[str, Any]:
        """Ask a question and get LLM-generated answer"""
        
        payload = {
            "question": question,
            "top_k": top_k,
            "category": category,
            "region": region
        }
        
        response = requests.post(
            f"{self.base_url}/ask",
            json=payload,
            timeout=15
        )
        response.raise_for_status()
        return response.json()
    
    def search(self, query: str, top_k: int = 5) -> Dict[str, Any]:
        """Search for relevant documents"""
        
        payload = {
            "query": query,
            "top_k": top_k
        }
        
        response = requests.post(
            f"{self.base_url}/search",
            json=payload,
            timeout=10
        )
        response.raise_for_status()
        return response.json()
    
    def health(self) -> Dict[str, Any]:
        """Check service health"""
        response = requests.get(f"{self.base_url}/health", timeout=5)
        response.raise_for_status()
        return response.json()
    
    def llm_status(self) -> Dict[str, Any]:
        """Check LLM provider status"""
        response = requests.get(f"{self.base_url}/llm-status", timeout=5)
        response.raise_for_status()
        return response.json()


# ============================================================================
# EXAMPLE 2: Flask Web Application Integration
# ============================================================================

def get_flask_example():
    """Example Flask routes for integrating StockLogic AI"""
    
    flask_code = '''
from flask import Flask, render_template, request, jsonify
import requests

app = Flask(__name__)
AI_API = "http://localhost:8000"

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/api/ask", methods=["POST"])
def ask_question():
    """Endpoint that calls StockLogic AI"""
    data = request.json
    
    try:
        response = requests.post(
            f"{AI_API}/ask",
            json={
                "question": data.get("question"),
                "top_k": data.get("top_k", 5),
                "category": data.get("category"),
                "region": data.get("region")
            },
            timeout=15
        )
        response.raise_for_status()
        
        ai_response = response.json()
        
        # Format for frontend
        return jsonify({
            "success": True,
            "decision": ai_response["decision_summary"],
            "explanation": ai_response["explanation"],
            "evidence": ai_response["evidence"],
            "confidence": ai_response["confidence"],
            "llm_provider": ai_response.get("llm_provider", "unknown")
        })
    
    except requests.exceptions.Timeout:
        return jsonify({
            "success": False,
            "error": "Request timeout - please try again"
        }), 504
    
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@app.route("/api/health", methods=["GET"])
def health():
    """Check both Flask and StockLogic AI health"""
    try:
        ai_health = requests.get(f"{AI_API}/health", timeout=5).json()
        return jsonify({
            "flask": "healthy",
            "ai_service": ai_health
        })
    except:
        return jsonify({
            "flask": "healthy",
            "ai_service": "unavailable"
        }), 503

if __name__ == "__main__":
    app.run(debug=True, port=5000)
'''
    return flask_code


# ============================================================================
# EXAMPLE 3: JavaScript/Frontend Integration
# ============================================================================

def get_javascript_example():
    """Example JavaScript code for frontend"""
    
    js_code = '''
// StockLogic AI JavaScript Client

class StockLogicAI {
  constructor(apiUrl = "http://localhost:8000") {
    this.apiUrl = apiUrl;
  }

  async ask(question, filters = {}) {
    try {
      const response = await fetch(`${this.apiUrl}/ask`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          question: question,
          top_k: filters.top_k || 5,
          category: filters.category || null,
          region: filters.region || null
        })
      });

      if (!response.ok) {
        throw new Error(`API error: ${response.status}`);
      }

      return await response.json();
    } catch (error) {
      console.error("Error calling StockLogic AI:", error);
      throw error;
    }
  }

  async search(query, top_k = 5) {
    const response = await fetch(`${this.apiUrl}/search`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        query: query,
        top_k: top_k
      })
    });

    return await response.json();
  }

  async getStatus() {
    const response = await fetch(`${this.apiUrl}/llm-status`);
    return await response.json();
  }
}

// Usage Example
const ai = new StockLogicAI();

async function handleQuestion() {
  const question = document.getElementById("question").value;
  const category = document.getElementById("category").value;
  const region = document.getElementById("region").value;

  try {
    // Show loading state
    showLoading();

    // Call AI
    const result = await ai.ask(question, { category, region });

    // Display results
    displayResult(result);

  } catch (error) {
    showError("Failed to get answer: " + error.message);
  }
}

function displayResult(data) {
  const html = `
    <div class="result">
      <h3>Decision</h3>
      <p class="decision">${data.decision_summary}</p>
      
      <h3>Explanation</h3>
      <p class="explanation">${data.explanation}</p>
      
      <h3>Confidence</h3>
      <div class="confidence">
        <span>${data.confidence.toFixed(1)}%</span>
        <div class="bar" style="width: ${data.confidence}%"></div>
      </div>
      
      <h3>Evidence</h3>
      <ul class="evidence">
        ${data.evidence.map(e => `
          <li>
            <strong>${e.category}</strong>: ${e.rule}
            <br/>
            <small>${e.source} - ${e.confidence.toFixed(1)}%</small>
          </li>
        `).join('')}
      </ul>
      
      <p class="llm-provider">
        Response generated by: ${data.llm_provider}
      </p>
    </div>
  `;

  document.getElementById("result").innerHTML = html;
}

function showLoading() {
  document.getElementById("result").innerHTML = 
    '<p class="loading">⏳ Loading answer...</p>';
}

function showError(message) {
  document.getElementById("result").innerHTML = 
    `<p class="error">❌ ${message}</p>`;
}
'''
    return js_code


# ============================================================================
# EXAMPLE 4: Async Processing (for production)
# ============================================================================

import asyncio
from concurrent.futures import ThreadPoolExecutor

async def process_questions_async(questions: list) -> list:
    """Process multiple questions asynchronously"""
    
    client = StockLogicAIClient()
    
    async def ask_async(question):
        loop = asyncio.get_event_loop()
        with ThreadPoolExecutor() as executor:
            return await loop.run_in_executor(
                executor,
                client.ask,
                question
            )
    
    # Process all questions in parallel
    results = await asyncio.gather(*[
        ask_async(q) for q in questions
    ])
    
    return results


# ============================================================================
# EXAMPLE 5: Batch Processing with Caching
# ============================================================================

from functools import lru_cache
import hashlib
import json

class CachedStockLogicAIClient(StockLogicAIClient):
    """Client with response caching"""
    
    def __init__(self, base_url: str = "http://localhost:8000", cache_size: int = 128):
        super().__init__(base_url)
        self.cache_size = cache_size
    
    def _cache_key(self, question: str, category: str, region: str) -> str:
        """Generate cache key"""
        key = f"{question}|{category}|{region}"
        return hashlib.md5(key.encode()).hexdigest()
    
    def ask_cached(self, question: str, category: str = None, 
                   region: str = None, top_k: int = 5) -> Dict[str, Any]:
        """Ask with caching"""
        
        # Check cache
        cache_key = self._cache_key(question, category or "", region or "")
        
        if hasattr(self, '_cache') and cache_key in self._cache:
            print(f"Cache hit for: {question[:50]}...")
            return self._cache[cache_key]
        
        # Make request
        result = self.ask(question, category, region, top_k)
        
        # Store in cache
        if not hasattr(self, '_cache'):
            self._cache = {}
        
        if len(self._cache) >= self.cache_size:
            # Remove oldest entry
            self._cache.pop(next(iter(self._cache)))
        
        self._cache[cache_key] = result
        return result


# ============================================================================
# EXAMPLE 6: Error Handling and Retry Logic
# ============================================================================

import time
from typing import Callable

def with_retry(func: Callable, max_retries: int = 3, backoff: float = 1.0):
    """Retry decorator with exponential backoff"""
    
    def wrapper(*args, **kwargs):
        last_error = None
        
        for attempt in range(max_retries):
            try:
                return func(*args, **kwargs)
            
            except requests.exceptions.Timeout:
                last_error = "Request timeout"
                print(f"Attempt {attempt + 1}/{max_retries} failed: {last_error}")
            
            except requests.exceptions.ConnectionError:
                last_error = "Connection error"
                print(f"Attempt {attempt + 1}/{max_retries} failed: {last_error}")
            
            except Exception as e:
                print(f"Attempt {attempt + 1}/{max_retries} failed: {str(e)}")
                raise  # Don't retry other errors
            
            # Exponential backoff
            if attempt < max_retries - 1:
                wait_time = backoff * (2 ** attempt)
                print(f"Retrying in {wait_time}s...")
                time.sleep(wait_time)
        
        raise Exception(f"Failed after {max_retries} attempts: {last_error}")
    
    return wrapper


# Usage:
# ask_with_retry = with_retry(client.ask, max_retries=3)
# result = ask_with_retry("question", category="Test")


# ============================================================================
# EXAMPLE 7: Streaming/Real-time Display
# ============================================================================

def stream_answer(question: str):
    """Stream answer as it's generated (pseudo-streaming)"""
    
    client = StockLogicAIClient()
    
    print("🤔 Thinking...")
    result = client.ask(question)
    
    print("\n📋 Decision:")
    for char in result["decision_summary"]:
        print(char, end="", flush=True)
        time.sleep(0.02)  # Slow print for effect
    
    print("\n\n📝 Explanation:")
    for char in result["explanation"]:
        print(char, end="", flush=True)
        time.sleep(0.01)
    
    print(f"\n\n✅ Confidence: {result['confidence']:.1f}%")
    print(f"🤖 Provider: {result['llm_provider']}")


# ============================================================================
# EXAMPLE USAGE
# ============================================================================

if __name__ == "__main__":
    print("StockLogic AI Integration Examples\n")
    
    # Example 1: Simple usage
    print("="*70)
    print("Example 1: Simple Python Client")
    print("="*70)
    
    client = StockLogicAIClient()
    
    try:
        result = client.ask(
            "How should reorder point be adjusted for high demand variability?",
            category="Reorder Point",
            region="APAC"
        )
        
        print(f"Decision: {result['decision_summary']}")
        print(f"Explanation: {result['explanation']}")
        print(f"Confidence: {result['confidence']:.1f}%")
        print(f"LLM Provider: {result['llm_provider']}")
    
    except Exception as e:
        print(f"Error: {e}")
        print("Make sure StockLogic AI server is running on port 8000")
    
    # Example 2: Check LLM status
    print("\n" + "="*70)
    print("Example 2: LLM Status")
    print("="*70)
    
    try:
        status = client.llm_status()
        print(f"Active Provider: {status['active_provider']}")
        print(f"OpenAI Status: {status['openai']['status']}")
        print(f"Gemini Status: {status['gemini']['status']}")
    except Exception as e:
        print(f"Error: {e}")
    
    print("\n✅ Examples completed!")
    print("\nFor more information:")
    print("- See QUICK_REFERENCE.md for API endpoints")
    print("- See LLM_SETUP_GUIDE.md for setup details")
    print("- See UPGRADE_SUMMARY.md for architecture overview")
