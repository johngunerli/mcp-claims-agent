# MCP Claims Analysis Agent

A sophisticated insurance claims analysis system built with **Model Context Protocol (MCP)** servers and **Ollama** for AI-powered fraud detection and risk assessment.

## 🎯 Overview

This project demonstrates a modern, distributed approach to insurance claims processing using:

- **FastMCP servers** for data operations and vector search
- **Ollama** for local LLM analysis  
- **SQLite** for structured claims data
- **Vector embeddings** for similarity-based fraud detection
- **Structured analysis** with risk scoring and recommendations

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Claims Analysis Agent                   │
│                  (Orchestrator + Ollama)                   │
└─────────────────┬─────────────────┬─────────────────────────┘
                  │                 │
          ┌───────▼──────┐   ┌──────▼────────┐
          │ Table Data   │   │ Vector Search │
          │ MCP Server   │   │  MCP Server   │
          │ (Port 8001)  │   │ (Port 8002)   │
          └──────────────┘   └───────────────┘
                  │                 │
          ┌───────▼──────┐   ┌──────▼────────┐
          │   SQLite     │   │ Vector Store  │
          │  Database    │   │  (Embeddings) │
          └──────────────┘   └───────────────┘
```

## 🚀 Quick Start

### Prerequisites

- Python 3.9+
- [Ollama](https://ollama.ai/) installed and running
- Required Python packages (see `requirements.txt`)

### Installation

1. **Clone and setup**:

```bash
git clone <your-repo>
cd mcp-claims-agent
pip install -r requirements.txt
```

2. **Install and start Ollama**:

```bash
# Install Ollama (see https://ollama.ai/download)
ollama serve
ollama pull llama3:latest
```

3. **Start the MCP servers**:

```bash
chmod +x start_services.sh
./start_services.sh
```

4. **Run analysis**:

```bash
python main.py
```

## 📊 Features

### 🔍 Fraud Detection

- **Risk Assessment**: Automated scoring (Low/Medium/High/Critical)
- **Probability Analysis**: ML-powered fraud probability (0.0-1.0)
- **Pattern Recognition**: Vector similarity matching for known fraud patterns
- **Historical Analysis**: Claimant history and claims statistics

### 📈 Data Operations

- **Claims Statistics**: Historical data analysis by type and timeframe
- **Claimant History**: Multi-claim pattern detection
- **Similar Claims**: Vector-based similarity search
- **Result Storage**: Persistent analysis results

### 🤖 AI Analysis

- **Local LLM**: Ollama integration for privacy-preserving analysis
- **Structured Output**: Consistent findings, recommendations, and evidence
- **Context-Aware**: Historical data and patterns inform analysis
- **Confidence Scoring**: Data quality-based confidence metrics

## 🛠️ Components

### MCP Servers

#### Table Data MCP Server (`localhost:8001`)

Handles structured database operations:

- `query_claims_statistics` - Historical claims data analysis
- `get_claimant_history` - Individual claimant claim patterns  
- `store_analysis_result` - Persist analysis outcomes
- `get_analysis_summary` - Multi-claim analysis summaries

#### Vector Search MCP Server (`localhost:8002`)

Manages semantic similarity operations:

- `similarity_search` - Find similar claims by description
- `add_claim_to_index` - Index new claims for future searches
- `get_fraud_patterns` - Retrieve known fraud pattern vectors
- `get_vector_stats` - Vector store statistics

### Claims Analyzer

Main orchestrator that coordinates:

1. **Data Gathering** - Historical context and claimant history
2. **Pattern Matching** - Similar claims via vector search
3. **LLM Analysis** - Comprehensive risk assessment
4. **Result Parsing** - Structured output extraction
5. **Storage** - Persistent result storage

## 📝 Usage Examples

### Basic Claim Analysis

```python
from agent import ClaimsAnalyzer, ClaimData

# Initialize analyzer
async with ClaimsAnalyzer() as analyzer:
    # Create claim data
    claim = ClaimData(
        claim_id="CLM-2024-001",
        claimant_name="John Doe",
        policy_number="POL-12345",
        claim_amount=15000.0,
        incident_date="2024-08-20",
        claim_type="Auto Accident",
        description="Rear-end collision with claimed injuries",
        supporting_documents=["police_report.pdf", "medical_records.pdf"]
    )
    
    # Analyze claim
    result = await analyzer.analyze_claim(claim)
    
    print(f"Risk Level: {result.risk_level}")
    print(f"Fraud Probability: {result.fraud_probability:.1%}")
    print(f"Key Findings: {len(result.key_findings)} items")
```

### Batch Analysis

```python
# Analyze multiple claims
claims = [claim1, claim2, claim3]
results = await analyzer.batch_analyze_claims(claims)

# Get summary
claim_ids = [r.claim_id for r in results]
summary = await analyzer.get_analysis_summary(claim_ids)
```

### Custom Configuration

```python
analyzer = ClaimsAnalyzer(
    ollama_host="http://localhost:11434",
    ollama_model="llama3:latest",
    table_data_mcp_url="http://localhost:8001",
    vector_search_mcp_url="http://localhost:8002"
)
```

## 🔧 Configuration

### Environment Variables

```bash
# Ollama settings
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODEL=llama3:latest

# MCP server ports
TABLE_DATA_MCP_PORT=8001
VECTOR_SEARCH_MCP_PORT=8002
```

### Database Schema

The system automatically creates SQLite tables:

- `claims` - Current claims data
- `claimant_history` - Historical claim records  
- `analysis_results` - Stored analysis outcomes

## 📊 Sample Output

```
🚀 Starting Claims Analysis Agent...
📋 Analyzing sample claim...
Claim ID: CLM-2024-001
Amount: $15,000.00
Type: Auto Accident

✅ Analysis Complete!
🚨 Risk Level: Medium
⚠️  Fraud Probability: 70.0%
🎯 Confidence Score: 85.0%

🔍 Key Findings:
  • Claim amount significantly higher than average for this type
  • Claimant has 2 previous claims in past 3 years
  • Limited supporting documentation provided
  • Incident timing suspicious (day after policy renewal)

💡 Recommendations:
  • Request additional medical documentation
  • Verify incident details with police report
  • Conduct background check on claimant history

📊 Supporting Evidence:
  • Historical average for auto accidents: $8,500
  • Claimant previous claims total: $7,500
  • Missing: photos, witness statements
```

## 🧪 Testing

### Run Comprehensive Tests

```bash
python final_test.py
```

### Test Individual Components

```bash
# Test single analysis
python main.py

# Run comprehensive test suite (includes server connectivity tests)
python final_test.py
```

### Server Health Check

```bash
# Check if servers are responding
curl http://localhost:8001/mcp
curl http://localhost:8002/mcp
```

## 📁 Project Structure

```
mcp-claims-agent/
├── agent/                     # Main analysis components
│   ├── __init__.py
│   ├── claims_analyzer.py     # Main orchestrator
│   ├── mcp_client.py         # MCP protocol client
│   └── ollama_client.py      # Ollama LLM client
├── table-data-mcp/           # Database MCP server
│   └── server.py
├── vector-search-mcp/        # Vector search MCP server
│   └── server.py
├── data/                     # Data storage
│   ├── claims.db            # SQLite database
│   ├── vector_store.pkl     # Vector embeddings
│   └── results/             # Analysis results
├── logs/                     # Server logs
├── main.py                   # Example usage
├── final_test.py            # Comprehensive test suite
├── start_services.sh        # Server startup script
├── requirements.txt         # Python dependencies
└── README.md               # This file
```

## 🔧 Troubleshooting

### Common Issues

**Servers not starting:**

```bash
# Check if ports are available
netstat -tulpn | grep -E ":(8001|8002)"

# Restart services
./start_services.sh
```

**Ollama connection errors:**

```bash
# Verify Ollama is running
ollama list
curl http://localhost:11434/api/tags

# Pull required model
ollama pull llama3:latest
```

**MCP communication errors:**

- Ensure servers are running on correct ports
- Check server logs in `logs/` directory
- Verify JSON-RPC 2.0 format in requests

### Debug Mode

Add debug output to see LLM responses:

```python
# In claims_analyzer.py, add after LLM call:
print("🤖 LLM Response:", llm_analysis)
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Ensure all tests pass
5. Submit a pull request

## 📄 License

MIT License - see LICENSE file for details.

## 🔗 Related Projects

- [FastMCP](https://gofastmcp.com/) - High-performance MCP server framework
- [Ollama](https://ollama.ai/) - Local LLM inference
- [Model Context Protocol](https://modelcontextprotocol.io/) - AI agent communication standard

## 📧 Support

For questions or issues:

- Check the troubleshooting section above
- Review server logs in `logs/` directory  
- Open an issue with detailed error information

---

**Built with ❤️ using MCP, FastMCP, and Ollama**
         │                       ├── Table Data MCP (HTTP:8001)
         │                       └── Vector Search MCP (HTTP:8002)
         │
         └── Analysis Results & Reports

```

## Components

- `agent/`: Main claims analysis agent
- `table-data-mcp/`: FastMCP server for structured data access
- `vector-search-mcp/`: FastMCP server for semantic search
- `data/`: Sample claims data and schemas
- `driver/`: Integration drivers and utilities

## Getting Started

### Quick Setup

```bash
# 1. Run setup script (uses your current conda environment)
python setup.py

# 2. Start all services
./start_services.sh

# 3. Test the servers
python test_servers.py

# 4. Run claims analysis
python main.py
```

### Manual Setup

```bash
# 1. Install dependencies (in your conda environment)
pip install -r requirements.txt

# 2. Start Ollama server
ollama serve

# 3. Pull required model
ollama pull llama3.1:8b

# 4. Start FastMCP servers
cd table-data-mcp && uvicorn server:mcp.app --port 8001 &
cd vector-search-mcp && uvicorn server:mcp.app --port 8002 &

# 5. Run the claims agent
python main.py
```

## Usage

### Python API

```python
from agent.claims_analyzer import ClaimsAnalyzer, ClaimData

# Create a claim
claim = ClaimData(
    claim_id="CLM-2024-001",
    claimant_name="John Doe",
    claim_amount=15000.0,
    claim_type="Auto Accident",
    description="Rear-end collision with injuries"
)

# Analyze the claim
async with ClaimsAnalyzer() as analyzer:
    result = await analyzer.analyze_claim(claim)
    print(f"Risk Level: {result.risk_level}")
    print(f"Fraud Probability: {result.fraud_probability}")
```

### FastMCP API Testing

```bash
# Test table data tools
curl -X POST http://localhost:8001/tools/query_claims_statistics \
  -H "Content-Type: application/json" \
  -d '{"claim_type": "Auto Accident"}'

# Test vector search tools
curl -X POST http://localhost:8002/tools/similarity_search \
  -H "Content-Type: application/json" \
  -d '{"query": "auto accident collision", "limit": 3}'
```

## Environment Configuration

Copy `.env.example` to `.env` and adjust settings:

```bash
# Ollama Configuration
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODEL=llama3.1:8b

# FastMCP Server Ports
TABLE_DATA_MCP_PORT=8001
VECTOR_SEARCH_MCP_PORT=8002
```

## Development

### FastMCP Server Development

The servers use FastMCP for easy tool definition:

```python
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("my-server")

@mcp.tool()
def my_tool(param: str) -> dict:
    """Tool description"""
    return {"result": param}

# Run with: uvicorn server:mcp.app
```

### Testing

```bash
# Test individual servers
python test_servers.py

# Check server logs
tail -f logs/table-data-mcp.log
tail -f logs/vector-search-mcp.log
```
