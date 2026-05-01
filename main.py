"""
StockLogic AI - Inventory Rule Retrieval Assistant
FastAPI main application with LLM-powered response generation
"""

from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import os
import logging
from datetime import datetime

# Import custom modules
from rag import RAGEngine, SearchRequest, RAGResponse, Evidence
from calculator import (
    InventoryCalculator, ROPRequest, EOQRequest, 
    SafetyStockRequest, CalculatorResponse
)
from ingest import DocumentIngester

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="StockLogic AI",
    description="Inventory Rule Retrieval Assistant with LLM-powered Response Generation",
    version="2.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files and templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Initialize services
rag_engine = RAGEngine()
calculator = InventoryCalculator()
ingester = DocumentIngester()

# Request/Response Models
class AskRequest(BaseModel):
    question: str
    top_k: int = 5
    category: Optional[str] = None
    region: Optional[str] = None
    policy_type: Optional[str] = None

class SearchRequest(BaseModel):
    query: str
    top_k: int = 5
    category: Optional[str] = None
    region: Optional[str] = None
    policy_type: Optional[str] = None

class IngestRequest(BaseModel):
    csv_path: str = "data/inventory_rules_500.csv"
    docs_dir: str = "data/docs"

# Health check endpoint
@app.get("/health")
async def health_check():
    """Check service health and vector index count"""
    try:
        # Get collection info
        collection_info = rag_engine.collection.count()
        
        # Check LLM provider status
        llm_status = "active"
        llm_provider = rag_engine.llm_provider or "none"
        
        return {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "vector_index_count": collection_info,
            "llm_provider": llm_provider,
            "services": {
                "rag_engine": "active",
                "calculator": "active",
                "ingester": "active",
                "llm": llm_status
            }
        }
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        raise HTTPException(status_code=503, detail=f"Service unhealthy: {str(e)}")

# LLM Status endpoint
@app.get("/llm-status")
async def llm_status():
    """Get status of LLM provider and configuration"""
    openai_key = "configured" if os.getenv("OPENAI_API_KEY") else "not_configured"
    gemini_key = "configured" if os.getenv("GEMINI_API_KEY") else "not_configured"
    
    return {
        "active_provider": rag_engine.llm_provider or "none (using template-based)",
        "openai": {
            "configured": openai_key,
            "status": "active" if rag_engine.llm_provider == "openai" else "inactive"
        },
        "gemini": {
            "configured": gemini_key,
            "status": "active" if rag_engine.llm_provider == "gemini" else "inactive"
        },
        "fallback": "template-based (always available)"
    }

# Ingest documents endpoint
@app.post("/ingest")
async def ingest_documents(request: IngestRequest = None):
    """Ingest documents from CSV and text files"""
    try:
        if request is None:
            request = IngestRequest()
        
        count = ingester.ingest_all(request.csv_path, request.docs_dir)
        
        return {
            "status": "success",
            "message": f"Successfully ingested {count} documents",
            "csv_path": request.csv_path,
            "docs_dir": request.docs_dir,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Ingestion failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {str(e)}")

# Search endpoint
@app.post("/search")
async def search_policies(request: SearchRequest):
    """Search for relevant policy chunks"""
    try:
        results = rag_engine.search(
            query=request.query,
            top_k=request.top_k,
            category=request.category,
            region=request.region,
            policy_type=request.policy_type
        )
        
        # Format results
        formatted_results = []
        for doc in results:
            similarity = doc.get('similarity_score')
            if similarity is None:
                similarity = rag_engine._similarity_from_distance(doc.get('distance', 1.0))

            similarity = max(0.0, min(1.0, float(similarity)))
            confidence = round(similarity * 100, 2)
            confidence = max(0.0, min(100.0, confidence))

            formatted_results.append({
                "id": doc['id'],
                "text": doc['text'],
                "metadata": doc['metadata'],
                "relevance_score": round(similarity, 4),
                "confidence": confidence
            })
        
        return {
            "query": request.query,
            "results": formatted_results,
            "count": len(formatted_results),
            "filters": {
                "category": request.category,
                "region": request.region,
                "policy_type": request.policy_type
            }
        }
    except Exception as e:
        logger.error(f"Search failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")

# Ask endpoint (RAG with LLM)
@app.post("/ask")
async def ask_question(request: AskRequest):
    """Ask inventory rule questions and receive LLM-generated intelligent answers"""
    try:
        response = rag_engine.ask(
            query=request.question,
            top_k=request.top_k,
            category=request.category,
            region=request.region,
            policy_type=request.policy_type
        )
        
        return {
            "decision_summary": response.decision_summary,
            "explanation": response.explanation,
            "evidence": [
                {
                    "rule": evidence.rule,
                    "source": evidence.source,
                    "category": evidence.category,
                    "confidence": evidence.confidence
                }
                for evidence in response.evidence
            ],
            "confidence": response.confidence,
            "question": request.question,
            "llm_provider": rag_engine.llm_provider or "template-based fallback",
            "filters": {
                "category": request.category,
                "region": request.region,
                "policy_type": request.policy_type
            }
        }
    except Exception as e:
        logger.exception(f"Ask failed: {str(e)}")
        return {
            "decision_summary": "No specific policy found",
            "explanation": f"Error during response generation: {str(e)}",
            "evidence": [],
            "confidence": 0.0,
            "question": request.question,
            "llm_provider": rag_engine.llm_provider or "unavailable",
            "filters": {
                "category": request.category,
                "region": request.region,
                "policy_type": request.policy_type
            },
            "error": str(e)
        }

# Calculator endpoints
@app.post("/calculate/rop")
async def calculate_rop(request: ROPRequest):
    """Calculate Reorder Point"""
    try:
        result = calculator.calculate_rop(request)
        return result.dict()
    except Exception as e:
        logger.error(f"ROP calculation failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"ROP calculation failed: {str(e)}")

@app.post("/calculate/eoq")
async def calculate_eoq(request: EOQRequest):
    """Calculate Economic Order Quantity"""
    try:
        result = calculator.calculate_eoq(request)
        return result.dict()
    except Exception as e:
        logger.error(f"EOQ calculation failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"EOQ calculation failed: {str(e)}")

@app.post("/calculate/safety_stock")
async def calculate_safety_stock(request: SafetyStockRequest):
    """Calculate Safety Stock"""
    try:
        result = calculator.calculate_safety_stock(request)
        return result.dict()
    except Exception as e:
        logger.error(f"Safety stock calculation failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Safety stock calculation failed: {str(e)}")

@app.get("/calculate/turnover")
async def calculate_inventory_turnover(cogs: float, average_inventory: float):
    """Calculate Inventory Turnover"""
    try:
        result = calculator.calculate_inventory_turnover(cogs, average_inventory)
        return result.dict()
    except Exception as e:
        logger.error(f"Inventory turnover calculation failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Inventory turnover calculation failed: {str(e)}")

# Get calculation info
@app.get("/calculate/info/{calculation_type}")
async def get_calculation_info(calculation_type: str):
    """Get information about calculation types"""
    try:
        info = calculator.get_calculation_summary(calculation_type)
        if not info:
            raise HTTPException(status_code=404, detail="Calculation type not found")
        return info
    except Exception as e:
        logger.error(f"Get calculation info failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Get calculation info failed: {str(e)}")

# Get available filters
@app.get("/filters")
async def get_available_filters():
    """Get available filter options from the database"""
    try:
        # Get all documents to extract unique filter values
        all_docs = rag_engine.collection.get()
        
        categories = set()
        regions = set()
        policy_types = set()
        
        for metadata in all_docs.get('metadatas', []):
            if 'category' in metadata:
                categories.add(metadata['category'])
            if 'region' in metadata:
                regions.add(metadata['region'])
            if 'policy_type' in metadata:
                policy_types.add(metadata['policy_type'])
        
        return {
            "categories": sorted(list(categories)),
            "regions": sorted(list(regions)),
            "policy_types": sorted(list(policy_types))
        }
    except Exception as e:
        logger.error(f"Get filters failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Get filters failed: {str(e)}")

# Frontend endpoints
@app.get("/")
async def home(request: Request):
    """Render home page"""
    return templates.TemplateResponse(request=request, name="index.html", context={})

# Example usage endpoint
@app.get("/example")
async def get_example_usage():
    """Get example usage and sample queries"""
    return {
        "example_queries": [
            "How should reorder point be adjusted for high demand variability in APAC?",
            "What is the safety stock formula for 95% service level?",
            "Calculate EOQ for annual demand of 10000 units, order cost $50, holding cost $2",
            "What are the inventory policies for seasonal demand in Europe?",
            "How to handle lead time variability in international shipping?"
        ],
        "example_calculations": {
            "rop": {
                "description": "Calculate reorder point with demand variability",
                "parameters": {
                    "demand": 100,
                    "lead_time": 7,
                    "demand_std_dev": 20,
                    "service_level": 0.95
                }
            },
            "eoq": {
                "description": "Calculate economic order quantity",
                "parameters": {
                    "annual_demand": 12000,
                    "order_cost": 45,
                    "holding_cost": 3.5
                }
            }
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
