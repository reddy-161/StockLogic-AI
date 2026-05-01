"""
Test script for StockLogic AI system
Tests the core functionality without requiring web server access
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from rag import RAGEngine
from calculator import InventoryCalculator

def test_rag_engine():
    """Test RAG search and answer generation"""
    print("🔍 Testing RAG Engine...")
    
    try:
        rag = RAGEngine()
        
        # Test search
        query = "How should reorder point be adjusted for high demand variability in APAC?"
        results = rag.search(query, top_k=3, region="APAC")
        
        print(f"✅ Search found {len(results)} results")
        for i, result in enumerate(results[:2]):
            print(f"   Result {i+1}: {result['metadata'].get('category', 'Unknown')} - {result['metadata'].get('region', 'Unknown')}")
        
        # Test ask
        response = rag.ask(query, top_k=3, region="APAC")
        print(f"✅ Ask generated response:")
        print(f"   Decision: {response.decision_summary[:100]}...")
        print(f"   Evidence: {len(response.evidence)} items")
        
        return True
        
    except Exception as e:
        print(f"❌ RAG test failed: {str(e)}")
        return False

def test_calculator():
    """Test inventory calculators"""
    print("\n🧮 Testing Inventory Calculator...")
    
    try:
        calc = InventoryCalculator()
        
        # Test ROP calculation
        from calculator import ROPRequest
        rop_request = ROPRequest(
            demand=100,
            lead_time=7,
            demand_std_dev=20,
            service_level=0.95
        )
        rop_result = calc.calculate_rop(rop_request)
        print(f"✅ ROP calculated: {rop_result.result}")
        
        # Test EOQ calculation
        from calculator import EOQRequest
        eoq_request = EOQRequest(
            annual_demand=12000,
            order_cost=50,
            holding_cost=2.5
        )
        eoq_result = calc.calculate_eoq(eoq_request)
        print(f"✅ EOQ calculated: {eoq_result.result}")
        
        # Test Safety Stock
        from calculator import SafetyStockRequest
        safety_request = SafetyStockRequest(
            demand_std_dev=15,
            lead_time=5,
            service_level=0.95
        )
        safety_result = calc.calculate_safety_stock(safety_request)
        print(f"✅ Safety Stock calculated: {safety_result.result}")
        
        return True
        
    except Exception as e:
        print(f"❌ Calculator test failed: {str(e)}")
        return False

def test_vector_database():
    """Test vector database connectivity"""
    print("\n📊 Testing Vector Database...")
    
    try:
        rag = RAGEngine()
        count = rag.collection.count()
        print(f"✅ Vector database contains {count} documents")
        
        if count > 0:
            # Test a simple query
            results = rag.collection.query(
                query_texts=["reorder point"],
                n_results=2
            )
            print(f"✅ Query returned {len(results['ids'][0])} results")
        
        return True
        
    except Exception as e:
        print(f"❌ Vector database test failed: {str(e)}")
        return False

def main():
    """Run all tests"""
    print("🚀 Testing StockLogic AI System\n")
    
    tests = [
        ("Vector Database", test_vector_database),
        ("RAG Engine", test_rag_engine),
        ("Calculator", test_calculator)
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name} test crashed: {str(e)}")
            results.append((test_name, False))
    
    # Summary
    print("\n📋 Test Results Summary:")
    print("=" * 40)
    
    passed = 0
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{test_name:<20} {status}")
        if result:
            passed += 1
    
    print("=" * 40)
    print(f"Overall: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! System is ready to use.")
        print("\n📖 Next Steps:")
        print("1. Start the web server: python main.py")
        print("2. Open browser: http://localhost:8000")
        print("3. Try asking inventory questions")
    else:
        print("⚠️  Some tests failed. Check the errors above.")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
