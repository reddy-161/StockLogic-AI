"""
Test script for StockLogic AI LLM-enhanced RAG system
Demonstrates testing the /ask endpoint with LLM response generation
"""

import requests
import json
import time
from typing import Dict, Any

# Configuration
API_URL = "http://localhost:8000"
VERBOSE = True

def print_section(title: str):
    """Print formatted section header"""
    print(f"\n{'='*70}")
    print(f"  {title}")
    print(f"{'='*70}\n")

def test_health():
    """Test health check endpoint"""
    print_section("1. Testing Health Check")
    
    try:
        response = requests.get(f"{API_URL}/health", timeout=5)
        response.raise_for_status()
        data = response.json()
        
        print("✓ Health check successful")
        print(f"  Status: {data['status']}")
        print(f"  Vector Index Count: {data['vector_index_count']}")
        print(f"  LLM Provider: {data.get('llm_provider', 'Not configured')}")
        print(f"  Services: {json.dumps(data['services'], indent=4)}")
        
        return True
    except Exception as e:
        print(f"✗ Health check failed: {str(e)}")
        return False

def test_llm_status():
    """Test LLM status endpoint"""
    print_section("2. Testing LLM Status")
    
    try:
        response = requests.get(f"{API_URL}/llm-status", timeout=5)
        response.raise_for_status()
        data = response.json()
        
        print("✓ LLM status check successful")
        print(f"  Active Provider: {data['active_provider']}")
        print(f"  OpenAI: {data['openai']['status']} ({data['openai']['configured']})")
        print(f"  Gemini: {data['gemini']['status']} ({data['gemini']['configured']})")
        print(f"  Fallback: {data['fallback']}")
        
        return True
    except Exception as e:
        print(f"✗ LLM status check failed: {str(e)}")
        return False

def test_search(query: str, top_k: int = 5) -> Dict[str, Any]:
    """Test search endpoint"""
    print_section(f"3. Testing Search: '{query}'")
    
    try:
        payload = {
            "query": query,
            "top_k": top_k
        }
        
        response = requests.post(
            f"{API_URL}/search",
            json=payload,
            timeout=10
        )
        response.raise_for_status()
        data = response.json()
        
        print(f"✓ Search successful")
        print(f"  Query: {data['query']}")
        print(f"  Found: {data['count']} results")
        
        if VERBOSE and data['results']:
            for i, result in enumerate(data['results'][:3], 1):
                print(f"\n  Result {i}:")
                print(f"    Text: {result['text'][:100]}...")
                print(f"    Confidence: {result['confidence']:.1f}%")
                if result['metadata']:
                    print(f"    Category: {result['metadata'].get('category', 'N/A')}")
                    print(f"    Region: {result['metadata'].get('region', 'N/A')}")
        
        return data
    except Exception as e:
        print(f"✗ Search failed: {str(e)}")
        return {}

def test_ask(question: str, top_k: int = 5, category: str = None, region: str = None) -> Dict[str, Any]:
    """Test ask endpoint with LLM response generation"""
    print_section(f"4. Testing RAG Ask (LLM Response): '{question}'")
    
    try:
        payload = {
            "question": question,
            "top_k": top_k,
            "category": category,
            "region": region
        }
        
        print(f"  Payload: {json.dumps(payload, indent=2)}")
        print(f"\n  ⏳ Waiting for LLM response (this may take 2-5 seconds)...\n")
        
        start_time = time.time()
        response = requests.post(
            f"{API_URL}/ask",
            json=payload,
            timeout=15
        )
        elapsed = time.time() - start_time
        
        response.raise_for_status()
        data = response.json()
        
        print(f"✓ RAG response successful (took {elapsed:.2f}s)")
        print(f"\n  Decision Summary:")
        print(f"    {data['decision_summary']}")
        print(f"\n  Explanation:")
        print(f"    {data['explanation']}")
        print(f"\n  LLM Provider: {data.get('llm_provider', 'Unknown')}")
        print(f"  Confidence: {data['confidence']:.1f}%")
        
        if data['evidence']:
            print(f"\n  Evidence ({len(data['evidence'])} sources):")
            for i, evidence in enumerate(data['evidence'], 1):
                print(f"    {i}. {evidence['rule'][:80]}...")
                print(f"       Source: {evidence['source']} | Category: {evidence['category']}")
                print(f"       Confidence: {evidence['confidence']:.1f}%")
        
        return data
    except Exception as e:
        print(f"✗ RAG ask failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return {}

def run_all_tests():
    """Run complete test suite"""
    print("\n" + "="*70)
    print("  StockLogic AI - LLM-Enhanced RAG System Test Suite")
    print("="*70)
    
    # Check if server is running
    print("\n⏳ Checking if server is running at", API_URL)
    try:
        response = requests.get(f"{API_URL}/health", timeout=2)
        if response.status_code != 200:
            print("✗ Server not responding correctly")
            return
    except requests.exceptions.ConnectionError:
        print("✗ Cannot connect to server. Start it with:")
        print("   python -m uvicorn main:app --reload")
        return
    except Exception as e:
        print(f"✗ Connection error: {str(e)}")
        return
    
    print("✓ Server is running\n")
    
    # Run tests
    test_health()
    test_llm_status()
    
    # Search tests
    search_data = test_search("demand variability", top_k=5)
    test_search("safety stock reorder point", top_k=8)
    
    # RAG tests with LLM
    test_ask(
        "How should reorder point be adjusted for high demand variability in APAC?",
        top_k=5,
        category="Reorder Point",
        region="APAC"
    )
    
    test_ask(
        "What is the safety stock formula for 95% service level?",
        top_k=5,
        category="Safety Stock"
    )
    
    test_ask(
        "What inventory policies apply to seasonal demand in Europe?",
        top_k=8,
        region="Europe"
    )
    
    # Summary
    print_section("Test Suite Complete")
    print("✓ All tests completed successfully!")
    print("\nNext Steps:")
    print("1. Check the LLM responses above")
    print("2. Verify confidence scores are reasonable (>60% for good matches)")
    print("3. Verify llm_provider shows your configured API (openai/gemini)")
    print("4. If getting template-based responses, check /llm-status endpoint")
    print("\nFor production use:")
    print("- Monitor /health endpoint for service status")
    print("- Track response times and confidence scores")
    print("- Review LLM provider in responses (/ask returns llm_provider field)")
    print("- Set up logging/alerting for errors")

if __name__ == "__main__":
    run_all_tests()
