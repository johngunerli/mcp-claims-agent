#!/bin/bash

# Start MCP Claims Analysis Agent with FastMCP servers
# This script starts all required services for the claims analysis system

echo "🚀 Starting MCP Claims Analysis Agent with FastMCP..."

# Create logs directory
mkdir -p logs

# Check if Ollama is running
if ! pgrep -x "ollama" > /dev/null; then
    echo "📡 Starting Ollama server..."
    ollama serve > logs/ollama.log 2>&1 &
    sleep 5
    
    # Pull required model if not exists
    echo "🤖 Ensuring Ollama model is available..."
    ollama pull llama3.1:8b
else
    echo "✅ Ollama server is already running"
fi

# Start Table Data FastMCP Server
echo "📊 Starting Table Data FastMCP Server on port 8001..."
cd table-data-mcp
python server.py > ../logs/table-data-mcp.log 2>&1 &
TABLE_MCP_PID=$!
cd ..

# Start Vector Search FastMCP Server
echo "🔍 Starting Vector Search FastMCP Server on port 8002..."
cd vector-search-mcp
python server.py > ../logs/vector-search-mcp.log 2>&1 &
VECTOR_MCP_PID=$!
cd ..

# Wait a moment for servers to start
sleep 3

echo "✅ All FastMCP services started!"
echo "📊 Table Data MCP: http://localhost:8001"
echo "📊 Table Data MCP PID: $TABLE_MCP_PID"
echo "🔍 Vector Search MCP: http://localhost:8002"
echo "🔍 Vector Search MCP PID: $VECTOR_MCP_PID"
echo ""
echo "🎯 Ready to analyze claims!"
echo "Run: python main.py"
echo ""
echo "To stop services:"
echo "kill $TABLE_MCP_PID $VECTOR_MCP_PID"
echo ""
echo "📊 Test endpoints:"
echo "curl http://localhost:8001/tools"
echo "curl http://localhost:8002/tools"
