# StockLogic AI – Inventory Rule Retrieval Assistant

A Retrieval-Augmented Generation (RAG) system that indexes inventory policy documents, uses semantic search, and generates grounded answers with explanations for inventory management decisions.

## 🎯 Features

- **Document Ingestion**: Load CSV and text files containing inventory policies
- **Semantic Search**: Vector-based search using ChromaDB and Sentence Transformers
- **RAG Answers**: Grounded responses with evidence and citations
- **Smart Filtering**: Filter by category, region, and policy type
- **Inventory Calculators**: ROP, EOQ, Safety Stock, and Turnover calculations
- **Web Interface**: Clean, responsive frontend for easy interaction

## 🏗️ Architecture

```
StockLogic AI/
├── main.py              # FastAPI application with all endpoints
├── ingest.py            # Document ingestion pipeline
├── rag.py              # RAG engine for search and answer generation
├── calculator.py       # Inventory calculation modules
├── requirements.txt    # Python dependencies
├── .env.example       # Environment configuration
├── data/
│   ├── inventory_policies.csv  # Sample inventory policies
│   └── docs/                  # Additional text documents
├── vector_db/          # ChromaDB storage
├── templates/
│   └── index.html      # Frontend template
└── static/
    └── app.js          # Frontend JavaScript
```

## 🚀 Quick Start

### 1. Setup Environment

```bash
# Create virtual environment
python -m venv .venv

# Activate (Windows)
.\.venv\Scripts\Activate.ps1

# Activate (Linux/Mac)
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
# Copy environment template
Copy-Item .env.example .env

# Edit .env and add your OpenAI API key (optional)
# OPENAI_API_KEY=your_key_here
```

### 3. Ingest Documents

```bash
# Run ingestion to load policies into vector database
python ingest.py
```

### 4. Start the Application

```bash
# Start FastAPI server
uvicorn main:app --reload

# Or run directly
python main.py
```

### 5. Access the Application

- **Web Interface**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

## 📊 API Endpoints

### Core Endpoints

- `GET /health` - Service health and vector index count
- `POST /ingest` - Ingest documents from CSV and text files
- `POST /search` - Semantic search for relevant policies
- `POST /ask` - RAG-based question answering

### Calculator Endpoints

- `POST /calculate/rop` - Calculate Reorder Point
- `POST /calculate/eoq` - Calculate Economic Order Quantity
- `POST /calculate/safety_stock` - Calculate Safety Stock
- `GET /calculate/turnover` - Calculate Inventory Turnover

### Utility Endpoints

- `GET /filters` - Get available filter options
- `GET /calculate/info/{type}` - Get calculation formula info
- `GET /example` - Get example usage and queries

## 🔍 Usage Examples

### 1. Ask a Question

```bash
curl -X POST "http://localhost:8000/ask" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "How should reorder point be adjusted for high demand variability in APAC?",
    "top_k": 5,
    "region": "APAC"
  }'
```

**Response Format:**
```json
{
  "question": "How should reorder point be adjusted for high demand variability in APAC?",
  "decision_summary": "Use enhanced ROP formula with 1.65 safety factor for APAC region",
  "explanation": "For high demand variability, apply the enhanced ROP formula that includes demand standard deviation...",
  "evidence": [
    {
      "rule": "ROP = (Daily Demand × Lead Time) + (1.65 × σ × √Lead Time)",
      "source": "APAC Supply Chain Guidelines",
      "category": "Reorder Point",
      "confidence": 0.92
    }
  ]
}
```

### 2. Calculate Reorder Point

```bash
curl -X POST "http://localhost:8000/calculate/rop" \
  -H "Content-Type: application/json" \
  -d '{
    "demand": 100,
    "lead_time": 7,
    "demand_std_dev": 20,
    "service_level": 0.95
  }'
```

### 3. Search with Filters

```bash
curl -X POST "http://localhost:8000/search" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "safety stock calculation",
    "category": "Safety Stock",
    "region": "North America",
    "top_k": 10
  }'
```

## 📈 Sample Queries

- "How should reorder point be adjusted for high demand variability in APAC?"
- "What is the safety stock formula for 95% service level?"
- "Calculate EOQ for annual demand of 10000 units, order cost $50, holding cost $2"
- "What are the inventory policies for seasonal demand in Europe?"
- "How to handle lead time variability in international shipping?"

## 🧮 Calculator Formulas

### Reorder Point (ROP)
- **Basic**: `ROP = (Daily Demand × Lead Time) + Safety Stock`
- **Enhanced**: `ROP = (Daily Demand × Lead Time) + (Z × σ × √Lead Time)`

### Economic Order Quantity (EOQ)
- **Formula**: `EOQ = √(2 × Annual Demand × Order Cost / Holding Cost)`

### Safety Stock
- **Basic**: `SS = Z × σ × √Lead Time`
- **Enhanced**: `SS = Z × √(σ² × LT + σ_LT² × D²)`

### Inventory Turnover
- **Formula**: `Inventory Turnover = COGS / Average Inventory`

## 🔧 Configuration

### Environment Variables

- `OPENAI_API_KEY`: OpenAI API key for enhanced LLM responses (optional)
- `VECTOR_DB_PATH`: Path to ChromaDB storage (default: vector_db)
- `API_HOST`: API server host (default: 0.0.0.0)
- `API_PORT`: API server port (default: 8000)
- `LOG_LEVEL`: Logging level (default: INFO)

### Data Format

The system expects CSV files with these columns:
- `id`: Unique identifier
- `category`: Policy category (e.g., "Reorder Point", "Safety Stock")
- `region`: Geographic region (e.g., "APAC", "North America")
- `policy_type`: Type of policy (e.g., "Basic Safety Stock", "High Variability")
- `condition`: When the policy applies
- `rule`: The actual rule or formula
- `action`: Recommended action
- `description`: Detailed explanation
- `formula`: Mathematical formula
- `parameters`: Formula parameters
- `source`: Source document

## 🛠️ Development

### Adding New Documents

1. Add CSV files to `data/` directory
2. Add text files to `data/docs/` directory
3. Run ingestion: `python ingest.py`

### Extending Calculators

1. Add new calculation methods to `calculator.py`
2. Update request/response models
3. Add new endpoints in `main.py`

### Customizing RAG

1. Modify prompts in `rag.py`
2. Adjust embedding model in `ingest.py`
3. Tune search parameters

## 📝 Notes

- **OpenAI API**: Optional but recommended for better responses
- **Local Mode**: Works without OpenAI using rule-based responses
- **Vector Database**: Uses ChromaDB for persistent storage
- **Embeddings**: Uses Sentence Transformers (all-MiniLM-L6-v2)
- **Privacy**: All processing done locally, no data sent to third parties

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License.

## 🆘 Troubleshooting

### Common Issues

1. **Vector database errors**: Ensure `vector_db/` directory exists and is writable
2. **Missing dependencies**: Run `pip install -r requirements.txt`
3. **OpenAI errors**: System works without OpenAI, but responses will be simpler
4. **Port conflicts**: Change port in `uvicorn` command or environment variables

### Performance Tips

- Use SSD storage for vector database
- Limit `top_k` parameter for faster searches
- Pre-process documents for better chunking
- Consider GPU for embedding generation if available

---

**StockLogic AI** - Intelligent inventory rule retrieval and decision support system.
