#!/usr/bin/env python3
"""
Comprehensive test suite for the Claims Analysis Agent.
"""

import asyncio
from agent import ClaimsAnalyzer, ClaimData


async def test_mcp_servers():
    """Test MCP server connectivity and basic functionality."""
    print("🔍 Testing MCP Server Connectivity")
    print("-" * 40)

    # Test with proper MCP client (same as used in the main system)
    async with ClaimsAnalyzer() as analyzer:
        try:
            # Test table data server
            print("📊 Testing Table Data MCP...")
            tools = await analyzer.table_data_mcp.list_tools()
            if tools:
                print(f"   ✅ Connected - {len(tools)} tools available")
                tool_names = [tool.get("name", "Unknown") for tool in tools]
                print(f"   📋 Tools: {', '.join(tool_names)}")
            else:
                print("   ❌ No tools found")

            # Test vector search server
            print("🔍 Testing Vector Search MCP...")
            tools = await analyzer.vector_search_mcp.list_tools()
            if tools:
                print(f"   ✅ Connected - {len(tools)} tools available")
                tool_names = [tool.get("name", "Unknown") for tool in tools]
                print(f"   📋 Tools: {', '.join(tool_names)}")
            else:
                print("   ❌ No tools found")

        except Exception as e:
            print(f"   ❌ Server connectivity error: {e}")


async def test_claims_analysis():
    """Test the complete claims analysis pipeline."""
    print("\n🧪 Running Claims Analysis Tests")
    print("-" * 40)

    # Test with multiple claim scenarios
    test_claims = [
        ClaimData(
            claim_id="CLM-TEST-001",
            claimant_name="Alice Smith",
            policy_number="POL-TEST-001",
            claim_amount=5000.0,
            incident_date="2024-08-24",
            claim_type="Property Damage",
            description="Minor storm damage to roof shingles. Requesting repair estimate.",
            supporting_documents=["photos.jpg", "repair_estimate.pdf"],
            claimant_history=None,
        ),
        ClaimData(
            claim_id="CLM-TEST-002",
            claimant_name="Bob Johnson",
            policy_number="POL-TEST-002",
            claim_amount=25000.0,
            incident_date="2024-08-23",
            claim_type="Auto Accident",
            description="High-speed collision with multiple vehicle damage and claimed severe injuries.",
            supporting_documents=["police_report.pdf"],
            claimant_history=None,
        ),
    ]

    async with ClaimsAnalyzer(
        ollama_host="http://localhost:11434",
        ollama_model="llama3:latest",
        table_data_mcp_url="http://localhost:8001",
        vector_search_mcp_url="http://localhost:8002",
    ) as analyzer:

        for i, claim in enumerate(test_claims, 1):
            print(f"\n🔍 Test {i}: Analyzing {claim.claim_id}")
            print(f"   Type: {claim.claim_type}")
            print(f"   Amount: ${claim.claim_amount:,.2f}")
            print(f"   Claimant: {claim.claimant_name}")

            try:
                result = await analyzer.analyze_claim(claim)

                print(f"   ✅ Risk Level: {result.risk_level}")
                print(f"   ⚠️  Fraud Probability: {result.fraud_probability:.1%}")
                print(f"   🎯 Confidence: {result.confidence_score:.1%}")
                print(f"   📊 Findings: {len(result.key_findings)} items")
                print(f"   💡 Recommendations: {len(result.recommendations)} items")

            except Exception as e:
                print(f"   ❌ Error: {e}")

        # Show tool usage report after tests
        analyzer.print_usage_report()

        return analyzer


async def main():
    """Run all tests."""
    print("🚀 MCP Claims Analysis Agent - Test Suite")
    print("=" * 50)

    # Test server connectivity first
    await test_mcp_servers()

    # Then test the analysis pipeline
    await test_claims_analysis()

    print("\n✅ All tests complete!")


if __name__ == "__main__":
    asyncio.run(main())
