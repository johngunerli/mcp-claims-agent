"""
Main entry point for the Claims Analysis Agent.
"""

import asyncio
import json
import os
from pathlib import Path
from dotenv import load_dotenv

from agent import ClaimsAnalyzer, ClaimData


async def main():
    """Main function to run the claims analysis agent."""

    # Load environment variables
    load_dotenv()

    # Configuration from environment
    ollama_host = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    ollama_model = os.getenv("OLLAMA_MODEL", "llama3:latest")
    table_data_mcp_port = os.getenv("TABLE_DATA_MCP_PORT", "8001")
    vector_search_mcp_port = os.getenv("VECTOR_SEARCH_MCP_PORT", "8002")

    table_data_mcp_url = f"http://localhost:{table_data_mcp_port}"
    vector_search_mcp_url = f"http://localhost:{vector_search_mcp_port}"

    print("🚀 Starting Claims Analysis Agent...")
    print(f"📡 Ollama Host: {ollama_host}")
    print(f"🤖 Ollama Model: {ollama_model}")
    print(f"📊 Table Data MCP: {table_data_mcp_url}")
    print(f"🔍 Vector Search MCP: {vector_search_mcp_url}")

    # Initialize the claims analyzer
    async with ClaimsAnalyzer(
        ollama_host=ollama_host,
        ollama_model=ollama_model,
        table_data_mcp_url=table_data_mcp_url,
        vector_search_mcp_url=vector_search_mcp_url,
    ) as analyzer:

        # Example claim data for testing
        sample_claim = ClaimData(
            claim_id="CLM-2024-001",
            claimant_name="John Doe",
            policy_number="POL-12345",
            claim_amount=15000.0,
            incident_date="2024-08-20",
            claim_type="Auto Accident",
            description="Rear-end collision at intersection. Vehicle sustained damage to rear bumper, trunk, and tail lights. Claimed injuries include whiplash and back pain.",
            supporting_documents=[
                "police_report.pdf",
                "medical_records.pdf",
                "photos.zip",
            ],
            claimant_history=None,
        )

        print("\n📋 Analyzing sample claim...")
        print(f"Claim ID: {sample_claim.claim_id}")
        print(f"Amount: ${sample_claim.claim_amount:,.2f}")
        print(f"Type: {sample_claim.claim_type}")

        try:
            # Analyze the claim
            result = await analyzer.analyze_claim(sample_claim)

            print("\n✅ Analysis Complete!")
            print("=" * 50)
            print(f"🚨 Risk Level: {result.risk_level}")
            print(f"⚠️  Fraud Probability: {result.fraud_probability:.2%}")
            print(f"🎯 Confidence Score: {result.confidence_score:.2%}")

            print("\n🔍 Key Findings:")
            for finding in result.key_findings:
                print(f"  • {finding}")

            print("\n💡 Recommendations:")
            for recommendation in result.recommendations:
                print(f"  • {recommendation}")

            print("\n📊 Supporting Evidence:")
            for evidence in result.supporting_evidence:
                print(f"  • {evidence}")

            print(f"\n⏰ Analysis Time: {result.analysis_timestamp}")

            # Save result to file
            results_dir = Path("data/results")
            results_dir.mkdir(parents=True, exist_ok=True)

            result_file = results_dir / f"{sample_claim.claim_id}_analysis.json"
            with open(result_file, "w") as f:
                json.dump(result.model_dump(), f, indent=2)

            print(f"💾 Results saved to: {result_file}")

            # Show tool usage report
            analyzer.print_usage_report()

        except Exception as e:
            print(f"❌ Error during analysis: {e}")
            print("This might be because the MCP servers are not running.")
            print(
                "Please ensure Ollama and MCP servers are started before running the agent."
            )


if __name__ == "__main__":
    asyncio.run(main())
