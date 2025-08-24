"""
Main Claims Analyzer that orchestrates MCP servers and Ollama for claims analysis.
"""

import asyncio
import json
import os
from typing import Dict, List, Any, Optional
from datetime import datetime
from pydantic import BaseModel

from .mcp_client import MCPClient
from .ollama_client import OllamaClient


class ClaimData(BaseModel):
    """Claim data model."""

    claim_id: str
    claimant_name: str
    policy_number: str
    claim_amount: float
    incident_date: str
    claim_type: str
    description: str
    supporting_documents: List[str] = []
    claimant_history: Optional[Dict[str, Any]] = None


class AnalysisResult(BaseModel):
    """Analysis result model."""

    claim_id: str
    risk_level: str
    fraud_probability: float
    key_findings: List[str]
    recommendations: List[str]
    supporting_evidence: List[str]
    analysis_timestamp: str
    confidence_score: float


class ClaimsAnalyzer:
    """Main claims analysis orchestrator."""

    def __init__(
        self,
        ollama_host: str = "http://localhost:11434",
        ollama_model: str = "llama3.1:8b",
        table_data_mcp_url: str = "http://localhost:8001",
        vector_search_mcp_url: str = "http://localhost:8002",
    ):

        self.ollama_client = OllamaClient(ollama_host, ollama_model)
        self.table_data_mcp = MCPClient(table_data_mcp_url, "Table Data MCP")
        self.vector_search_mcp = MCPClient(vector_search_mcp_url, "Vector Search MCP")

    async def __aenter__(self):
        await self.ollama_client.__aenter__()
        await self.table_data_mcp.__aenter__()
        await self.vector_search_mcp.__aenter__()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.ollama_client.__aexit__(exc_type, exc_val, exc_tb)
        await self.table_data_mcp.__aexit__(exc_type, exc_val, exc_tb)
        await self.vector_search_mcp.__aexit__(exc_type, exc_val, exc_tb)

    async def analyze_claim(self, claim_data: ClaimData) -> AnalysisResult:
        """Perform comprehensive claim analysis."""

        # Step 1: Gather historical data
        historical_context = await self._get_historical_context(claim_data)

        # Step 2: Find similar claims
        similar_claims = await self._find_similar_claims(claim_data)

        # Step 3: Get claimant history
        claimant_history = await self._get_claimant_history(claim_data.claimant_name)

        # Step 4: Perform LLM analysis
        context = self._build_analysis_context(
            historical_context, similar_claims, claimant_history
        )
        llm_analysis = await self.ollama_client.analyze_claim(
            claim_data.model_dump(), context
        )

        # Step 5: Parse and structure the analysis
        result = await self._parse_analysis_result(claim_data.claim_id, llm_analysis)

        # Step 6: Store analysis for future reference
        await self._store_analysis_result(result)

        return result

    async def _get_historical_context(self, claim_data: ClaimData) -> Dict[str, Any]:
        """Get historical context for the claim type."""
        try:
            result = await self.table_data_mcp.call_tool(
                "query_claims_statistics",
                {"claim_type": claim_data.claim_type, "date_range": "1_year"},
            )
            return result
        except Exception as e:
            print(f"Warning: Could not fetch historical context: {e}")
            return {}

    async def _find_similar_claims(self, claim_data: ClaimData) -> List[Dict[str, Any]]:
        """Find similar claims using vector search."""
        try:
            # Create search query from claim description and type
            search_query = f"{claim_data.claim_type}: {claim_data.description}"

            result = await self.vector_search_mcp.call_tool(
                "similarity_search",
                {"query": search_query, "limit": 5, "threshold": 0.7},
            )
            return result.get("similar_claims", [])
        except Exception as e:
            print(f"Warning: Could not find similar claims: {e}")
            return []

    async def _get_claimant_history(self, claimant_name: str) -> Dict[str, Any]:
        """Get claimant's claim history."""
        try:
            result = await self.table_data_mcp.call_tool(
                "get_claimant_history",
                {"claimant_name": claimant_name, "include_closed": True},
            )
            return result
        except Exception as e:
            print(f"Warning: Could not fetch claimant history: {e}")
            return {}

    def _build_analysis_context(
        self,
        historical_context: Dict[str, Any],
        similar_claims: List[Dict[str, Any]],
        claimant_history: Dict[str, Any],
    ) -> str:
        """Build context string for LLM analysis."""
        context_parts = []

        if historical_context:
            context_parts.append(
                f"Historical Claims Data:\n{json.dumps(historical_context, indent=2)}"
            )

        if similar_claims:
            context_parts.append(
                f"Similar Claims Found:\n{json.dumps(similar_claims, indent=2)}"
            )

        if claimant_history:
            context_parts.append(
                f"Claimant History:\n{json.dumps(claimant_history, indent=2)}"
            )

        return "\n\n".join(context_parts)

    async def _parse_analysis_result(
        self, claim_id: str, llm_analysis: str
    ) -> AnalysisResult:
        """Parse LLM analysis into structured result."""
        # This is a simplified parser - in production, you'd want more robust parsing
        lines = llm_analysis.split("\n")

        risk_level = "Medium"
        fraud_probability = 0.5
        key_findings = []
        recommendations = []
        supporting_evidence = []

        current_section = None

        for line in lines:
            line = line.strip()
            if not line:
                continue

            if "Risk Level:" in line or "**Risk Level:**" in line:
                if "**Risk Level:**" in line:
                    risk_level = line.split("**Risk Level:**")[-1].strip()
                else:
                    risk_level = line.split("Risk Level:")[-1].strip()
            elif "Fraud Probability:" in line or "**Fraud Probability:**" in line:
                try:
                    if "**Fraud Probability:**" in line:
                        prob_text = line.split("**Fraud Probability:**")[-1].strip()
                    else:
                        prob_text = line.split("Fraud Probability:")[-1].strip()
                    # Handle percentage or decimal format
                    if "%" in prob_text:
                        fraud_probability = float(prob_text.replace("%", "")) / 100
                    else:
                        # Extract just the number part (e.g., "0.7 (Highly likely)" -> "0.7")
                        prob_text = (
                            prob_text.split()[0] if " " in prob_text else prob_text
                        )
                        fraud_probability = float(prob_text)
                except Exception:
                    fraud_probability = 0.5
            elif "Key Findings:" in line or "**Key Findings:**" in line:
                current_section = "findings"
            elif "Recommendations:" in line or "**Recommendations:**" in line:
                current_section = "recommendations"
            elif "Supporting Evidence:" in line or "**Supporting Evidence:**" in line:
                current_section = "evidence"
            elif (
                line.startswith("*") or line.startswith("-") or line.startswith("•")
            ) and current_section:
                item = line[1:].strip()
                if current_section == "findings":
                    key_findings.append(item)
                elif current_section == "recommendations":
                    recommendations.append(item)
                elif current_section == "evidence":
                    supporting_evidence.append(item)
            elif line[0:1].isdigit() and "." in line and current_section:
                item = line.split(".", 1)[1].strip() if "." in line else line
                if current_section == "findings":
                    key_findings.append(item)
                elif current_section == "recommendations":
                    recommendations.append(item)
                elif current_section == "evidence":
                    supporting_evidence.append(item)

        # Calculate confidence score based on available data
        confidence_score = self._calculate_confidence_score(
            key_findings, supporting_evidence, fraud_probability
        )

        return AnalysisResult(
            claim_id=claim_id,
            risk_level=risk_level,
            fraud_probability=fraud_probability,
            key_findings=key_findings,
            recommendations=recommendations,
            supporting_evidence=supporting_evidence,
            analysis_timestamp=datetime.now().isoformat(),
            confidence_score=confidence_score,
        )

    def _calculate_confidence_score(
        self,
        key_findings: List[str],
        supporting_evidence: List[str],
        fraud_probability: float,
    ) -> float:
        """Calculate confidence score for the analysis."""
        base_score = 0.5

        # More findings increase confidence
        findings_score = min(len(key_findings) * 0.1, 0.3)

        # More evidence increases confidence
        evidence_score = min(len(supporting_evidence) * 0.05, 0.2)

        # Extreme fraud probabilities (very high or very low) suggest higher confidence
        probability_score = abs(fraud_probability - 0.5) * 0.2

        return min(
            base_score + findings_score + evidence_score + probability_score, 1.0
        )

    async def _store_analysis_result(self, result: AnalysisResult):
        """Store analysis result for future reference."""
        try:
            await self.table_data_mcp.call_tool(
                "store_analysis_result", result.model_dump()
            )
        except Exception as e:
            print(f"Warning: Could not store analysis result: {e}")

    async def batch_analyze_claims(
        self, claims: List[ClaimData]
    ) -> List[AnalysisResult]:
        """Analyze multiple claims in batch."""
        results = []

        for claim in claims:
            try:
                result = await self.analyze_claim(claim)
                results.append(result)
            except Exception as e:
                print(f"Error analyzing claim {claim.claim_id}: {e}")

        return results

    async def get_analysis_summary(self, claim_ids: List[str]) -> Dict[str, Any]:
        """Get summary of multiple claim analyses."""
        try:
            result = await self.table_data_mcp.call_tool(
                "get_analysis_summary", {"claim_ids": claim_ids}
            )
            return result
        except Exception as e:
            print(f"Error getting analysis summary: {e}")
            return {}

    def get_tool_usage_report(self) -> Dict[str, Any]:
        """Get comprehensive tool usage report for all MCP servers."""
        table_stats = self.table_data_mcp.get_tool_usage_stats()
        vector_stats = self.vector_search_mcp.get_tool_usage_stats()

        # Combine statistics
        total_calls = table_stats["total_calls"] + vector_stats["total_calls"]
        total_successful = (
            table_stats["successful_calls"] + vector_stats["successful_calls"]
        )
        total_failed = table_stats["failed_calls"] + vector_stats["failed_calls"]

        all_tools_used = list(
            set(table_stats["tools_used"] + vector_stats["tools_used"])
        )

        return {
            "summary": {
                "total_tool_calls": total_calls,
                "successful_calls": total_successful,
                "failed_calls": total_failed,
                "overall_success_rate": (
                    (total_successful / total_calls * 100) if total_calls > 0 else 0
                ),
                "unique_tools_used": len(all_tools_used),
                "tools_used": all_tools_used,
            },
            "servers": {
                "table_data_mcp": table_stats,
                "vector_search_mcp": vector_stats,
            },
        }

    def print_usage_report(self):
        """Print a formatted tool usage report."""
        report = self.get_tool_usage_report()

        print("\n🔧 MCP Tool Usage Report")
        print("=" * 50)

        summary = report["summary"]
        print(f"📊 Total Tool Calls: {summary['total_tool_calls']}")
        print(f"✅ Successful: {summary['successful_calls']}")
        print(f"❌ Failed: {summary['failed_calls']}")
        print(f"📈 Success Rate: {summary['overall_success_rate']:.1f}%")
        print(f"🛠️  Unique Tools Used: {summary['unique_tools_used']}")

        if summary["tools_used"]:
            print(f"📋 Tools: {', '.join(summary['tools_used'])}")

        # Server-specific details
        for server_name, stats in report["servers"].items():
            if stats["total_calls"] > 0:
                print(f"\n📡 {stats['server_name']}:")
                print(
                    f"   Calls: {stats['total_calls']} (Success: {stats['success_rate']:.1f}%)"
                )
                if stats["usage_summary"]:
                    for tool, count in stats["usage_summary"].items():
                        print(f"   • {tool}: {count} calls")
                if stats.get("errors"):
                    print(
                        f"   ⚠️  Errors detected in: {', '.join(stats['errors'].keys())}"
                    )

    def clear_usage_logs(self):
        """Clear tool usage logs for all MCP clients."""
        self.table_data_mcp.clear_usage_log()
        self.vector_search_mcp.clear_usage_log()

    def get_detailed_usage_log(self) -> Dict[str, List[Dict[str, Any]]]:
        """Get detailed usage logs from all MCP servers."""
        return {
            "table_data_mcp": self.table_data_mcp.get_detailed_usage_log(),
            "vector_search_mcp": self.vector_search_mcp.get_detailed_usage_log(),
        }
