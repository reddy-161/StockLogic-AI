"""
StockLogic AI Example Usage
Demonstrates how to use the system with various inventory scenarios
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from rag import RAGEngine
from calculator import InventoryCalculator, ROPRequest, EOQRequest, SafetyStockRequest

def example_rag_queries():
    """Example RAG queries with different scenarios"""
    print("🔍 Example RAG Queries")
    print("=" * 50)
    
    rag = RAGEngine()
    
    examples = [
        {
            "question": "How should reorder point be adjusted for high demand variability in APAC?",
            "filters": {"region": "APAC", "top_k": 3}
        },
        {
            "question": "What is the safety stock formula for 95% service level?",
            "filters": {"category": "Safety Stock", "top_k": 3}
        },
        {
            "question": "What are the inventory policies for seasonal demand in Europe?",
            "filters": {"region": "Europe", "category": "Reorder Point", "top_k": 3}
        },
        {
            "question": "How to handle lead time variability in international shipping?",
            "filters": {"region": "APAC", "top_k": 3}
        }
    ]
    
    for i, example in enumerate(examples, 1):
        print(f"\n📝 Example {i}: {example['question']}")
        
        try:
            response = rag.ask(
                query=example['question'],
                **example['filters']
            )
            
            print(f"🎯 Decision: {response.decision_summary}")
            print(f"📈 Confidence: {response.confidence:.2f}%")
            print(f"💡 Explanation: {response.explanation[:200]}...")
            
            if response.evidence:
                print(f"📚 Evidence ({len(response.evidence)} items):")
                for j, evidence in enumerate(response.evidence[:2], 1):
                    print(f"   {j}. {evidence.category} - {evidence.source} (Confidence: {evidence.confidence:.2f}%)")
            
        except Exception as e:
            print(f"❌ Error: {str(e)}")
        
        print("-" * 50)

def example_calculations():
    """Example inventory calculations"""
    print("\n🧮 Example Inventory Calculations")
    print("=" * 50)
    
    calc = InventoryCalculator()
    
    # Example 1: Reorder Point for High Variability
    print("\n📦 Example 1: ROP for High Demand Variability")
    rop_request = ROPRequest(
        demand=100,  # 100 units per day
        lead_time=7,  # 7 days lead time
        demand_std_dev=20,  # High demand variability
        service_level=0.95  # 95% service level
    )
    
    result = calc.calculate_rop(rop_request)
    print(f"🎯 ROP Result: {result.result} units")
    print(f"📝 Formula: {result.formula}")
    print(f"💡 Explanation: {result.explanation}")
    
    # Example 2: EOQ for Bulk Ordering
    print("\n📦 Example 2: EOQ for Bulk Ordering")
    eoq_request = EOQRequest(
        annual_demand=12000,  # 12,000 units per year
        order_cost=50,  # $50 per order
        holding_cost=2.5  # $2.5 per unit per year
    )
    
    result = calc.calculate_eoq(eoq_request)
    print(f"🎯 EOQ Result: {result.result} units per order")
    print(f"📝 Formula: {result.formula}")
    print(f"💡 Explanation: {result.explanation}")
    
    # Example 3: Safety Stock with Lead Time Variability
    print("\n📦 Example 3: Safety Stock with Lead Time Variability")
    safety_request = SafetyStockRequest(
        demand_std_dev=15,  # Demand standard deviation
        lead_time=5,  # 5 days lead time
        service_level=0.99,  # 99% service level
        lead_time_std_dev=1.5  # Lead time variability
    )
    
    result = calc.calculate_safety_stock(safety_request)
    print(f"🎯 Safety Stock Result: {result.result} units")
    print(f"📝 Formula: {result.formula}")
    print(f"💡 Explanation: {result.explanation}")

def example_business_scenarios():
    """Example business scenarios and solutions"""
    print("\n🏢 Example Business Scenarios")
    print("=" * 50)
    
    scenarios = [
        {
            "title": "APAC Electronics Retailer",
            "description": "High demand variability, 7-day lead time, 95% service level required",
            "question": "What reorder point strategy should we use for our APAC electronics products?",
            "calculation": {
                "demand": 150,
                "lead_time": 7,
                "demand_std_dev": 25,
                "service_level": 0.95
            }
        },
        {
            "title": "European Fashion Seasonal Items",
            "description": "Seasonal demand patterns, need to adjust for peak seasons",
            "question": "How should we adjust reorder points for seasonal fashion items in Europe?",
            "calculation": None
        },
        {
            "title": "North America Industrial Parts",
            "description": "Stable demand, bulk ordering opportunities",
            "question": "What's the optimal order quantity for industrial parts with bulk discounts?",
            "calculation": {
                "annual_demand": 24000,
                "order_cost": 75,
                "holding_cost": 4.0
            }
        }
    ]
    
    rag = RAGEngine()
    calc = InventoryCalculator()
    
    for i, scenario in enumerate(scenarios, 1):
        print(f"\n🏭 Scenario {i}: {scenario['title']}")
        print(f"📋 Description: {scenario['description']}")
        print(f"❓ Question: {scenario['question']}")
        
        # Get RAG response
        try:
            response = rag.ask(scenario['question'], top_k=3)
            print(f"🎯 Recommendation: {response.decision_summary}")
            print(f"💡 Rationale: {response.explanation[:200]}...")
        except Exception as e:
            print(f"❌ RAG Error: {str(e)}")
        
        # Perform calculation if provided
        if scenario['calculation']:
            try:
                if 'annual_demand' in scenario['calculation']:
                    # EOQ calculation
                    calc_request = EOQRequest(**scenario['calculation'])
                    result = calc.calculate_eoq(calc_request)
                    print(f"📊 EOQ Result: {result.result} units")
                else:
                    # ROP calculation
                    calc_request = ROPRequest(**scenario['calculation'])
                    result = calc.calculate_rop(calc_request)
                    print(f"📊 ROP Result: {result.result} units")
                
                print(f"📝 Formula: {result.formula}")
            except Exception as e:
                print(f"❌ Calculation Error: {str(e)}")
        
        print("-" * 50)

def main():
    """Run all examples"""
    print("🚀 StockLogic AI - Example Usage Demonstrations")
    print("=" * 60)
    
    try:
        example_rag_queries()
        example_calculations()
        example_business_scenarios()
        
        print("\n🎉 Examples completed successfully!")
        print("\n💡 Try these scenarios in the web interface:")
        print("1. Start server: python main.py")
        print("2. Open browser: http://localhost:8000")
        print("3. Ask the same questions to see formatted responses")
        
    except Exception as e:
        print(f"❌ Examples failed: {str(e)}")
        return False
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
