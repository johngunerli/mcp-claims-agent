"""
Claims Analysis Agent

Main module for the MCP-based claims analysis system.
"""

from .claims_analyzer import ClaimsAnalyzer, ClaimData, AnalysisResult
from .mcp_client import MCPClient
from .ollama_client import OllamaClient

__version__ = "1.0.0"
__all__ = ["ClaimsAnalyzer", "ClaimData", "AnalysisResult", "MCPClient", "OllamaClient"]
