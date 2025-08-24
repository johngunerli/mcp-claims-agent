"""
Table Data MCP Server

FastMCP server for handling structured data queries and claims database operations.
"""

import json
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any

from fastmcp import FastMCP


# Initialize the database
def init_database():
    """Initialize the claims database with sample data."""
    db_path = Path("../data/claims.db")
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Create tables
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS claims (
            id TEXT PRIMARY KEY,
            claimant_name TEXT,
            policy_number TEXT,
            claim_amount REAL,
            incident_date TEXT,
            claim_type TEXT,
            description TEXT,
            status TEXT,
            created_at TEXT
        )
    """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS claimant_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            claimant_name TEXT,
            claim_id TEXT,
            claim_date TEXT,
            claim_amount REAL,
            claim_type TEXT,
            outcome TEXT
        )
    """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS analysis_results (
            claim_id TEXT PRIMARY KEY,
            risk_level TEXT,
            fraud_probability REAL,
            key_findings TEXT,
            recommendations TEXT,
            supporting_evidence TEXT,
            analysis_timestamp TEXT,
            confidence_score REAL
        )
    """
    )

    # Insert sample data if tables are empty
    cursor.execute("SELECT COUNT(*) FROM claims")
    if cursor.fetchone()[0] == 0:
        sample_claims = [
            (
                "CLM-2024-001",
                "John Doe",
                "POL-12345",
                15000.0,
                "2024-08-20",
                "Auto Accident",
                "Rear-end collision",
                "Open",
                datetime.now().isoformat(),
            ),
            (
                "CLM-2024-002",
                "Jane Smith",
                "POL-67890",
                8500.0,
                "2024-08-18",
                "Property Damage",
                "Storm damage to roof",
                "Under Review",
                datetime.now().isoformat(),
            ),
            (
                "CLM-2024-003",
                "Bob Johnson",
                "POL-11111",
                25000.0,
                "2024-08-15",
                "Auto Accident",
                "Multi-vehicle collision",
                "Closed",
                datetime.now().isoformat(),
            ),
            (
                "CLM-2024-004",
                "Alice Brown",
                "POL-22222",
                3200.0,
                "2024-08-22",
                "Theft",
                "Stolen laptop from vehicle",
                "Open",
                datetime.now().isoformat(),
            ),
        ]

        cursor.executemany(
            "INSERT INTO claims VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", sample_claims
        )

        # Sample claimant history
        sample_history = [
            ("John Doe", "CLM-2023-001", "2023-05-15", 5000.0, "Auto Accident", "Paid"),
            ("John Doe", "CLM-2022-001", "2022-03-10", 2500.0, "Vandalism", "Paid"),
            (
                "Jane Smith",
                "CLM-2023-005",
                "2023-07-20",
                12000.0,
                "Property Damage",
                "Paid",
            ),
            (
                "Bob Johnson",
                "CLM-2023-010",
                "2023-09-05",
                18000.0,
                "Auto Accident",
                "Denied",
            ),
        ]

        cursor.executemany(
            "INSERT INTO claimant_history (claimant_name, claim_id, claim_date, claim_amount, claim_type, outcome) VALUES (?, ?, ?, ?, ?, ?)",
            sample_history,
        )

    conn.commit()
    conn.close()


# Initialize server
mcp = FastMCP("table-data-mcp")


@mcp.tool
def query_claims_statistics(
    claim_type: str, date_range: str = "1_year"
) -> Dict[str, Any]:
    """Query claims statistics by type and date range."""
    # Calculate date range
    days_map = {"1_year": 365, "6_months": 180, "3_months": 90}
    days = days_map.get(date_range, 365)
    cutoff_date = (datetime.now() - timedelta(days=days)).isoformat()

    db_path = Path("../data/claims.db")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT 
            COUNT(*) as total_claims,
            AVG(claim_amount) as avg_amount,
            MIN(claim_amount) as min_amount,
            MAX(claim_amount) as max_amount,
            COUNT(CASE WHEN status = 'Closed' THEN 1 END) as closed_claims
        FROM claims 
        WHERE claim_type = ? AND incident_date >= ?
    """,
        (claim_type, cutoff_date),
    )

    result = cursor.fetchone()
    conn.close()

    return {
        "claim_type": claim_type,
        "date_range": date_range,
        "total_claims": result[0],
        "average_amount": result[1] or 0,
        "min_amount": result[2] or 0,
        "max_amount": result[3] or 0,
        "closed_claims": result[4],
        "closure_rate": (result[4] / result[0]) if result[0] > 0 else 0,
    }


@mcp.tool
def get_claimant_history(
    claimant_name: str, include_closed: bool = True
) -> Dict[str, Any]:
    """Get claim history for a specific claimant."""
    db_path = Path("../data/claims.db")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    query = """
        SELECT claim_id, claim_date, claim_amount, claim_type, outcome
        FROM claimant_history 
        WHERE claimant_name = ?
    """

    if not include_closed:
        query += " AND outcome != 'Paid' AND outcome != 'Denied'"

    cursor.execute(query, (claimant_name,))
    rows = cursor.fetchall()

    # Also get current claims
    cursor.execute(
        """
        SELECT id, incident_date, claim_amount, claim_type, status
        FROM claims 
        WHERE claimant_name = ?
    """,
        (claimant_name,),
    )
    current_claims = cursor.fetchall()

    conn.close()

    return {
        "claimant_name": claimant_name,
        "historical_claims": [
            {
                "claim_id": row[0],
                "claim_date": row[1],
                "claim_amount": row[2],
                "claim_type": row[3],
                "outcome": row[4],
            }
            for row in rows
        ],
        "current_claims": [
            {
                "claim_id": row[0],
                "incident_date": row[1],
                "claim_amount": row[2],
                "claim_type": row[3],
                "status": row[4],
            }
            for row in current_claims
        ],
        "total_historical_claims": len(rows),
        "total_current_claims": len(current_claims),
        "total_historical_amount": sum(row[2] for row in rows),
    }


@mcp.tool
def store_analysis_result(
    claim_id: str,
    risk_level: str,
    fraud_probability: float,
    key_findings: List[str] = None,
    recommendations: List[str] = None,
    supporting_evidence: List[str] = None,
    analysis_timestamp: str = None,
    confidence_score: float = 0.5,
) -> Dict[str, str]:
    """Store claim analysis result."""
    db_path = Path("../data/claims.db")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute(
        """
        INSERT OR REPLACE INTO analysis_results 
        (claim_id, risk_level, fraud_probability, key_findings, recommendations, 
         supporting_evidence, analysis_timestamp, confidence_score)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """,
        (
            claim_id,
            risk_level,
            fraud_probability,
            json.dumps(key_findings or []),
            json.dumps(recommendations or []),
            json.dumps(supporting_evidence or []),
            analysis_timestamp or datetime.now().isoformat(),
            confidence_score,
        ),
    )

    conn.commit()
    conn.close()

    return {"status": "success", "message": "Analysis result stored"}


@mcp.tool
def get_analysis_summary(claim_ids: List[str]) -> Dict[str, Any]:
    """Get summary of claim analyses."""
    db_path = Path("../data/claims.db")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    placeholders = ",".join("?" * len(claim_ids))
    cursor.execute(
        f"""
        SELECT claim_id, risk_level, fraud_probability, confidence_score
        FROM analysis_results 
        WHERE claim_id IN ({placeholders})
    """,
        claim_ids,
    )

    rows = cursor.fetchall()
    conn.close()

    if not rows:
        return {"error": "No analysis results found"}

    summary = {
        "total_claims": len(rows),
        "risk_distribution": {},
        "average_fraud_probability": sum(row[2] for row in rows) / len(rows),
        "average_confidence": sum(row[3] for row in rows) / len(rows),
        "claims": [
            {
                "claim_id": row[0],
                "risk_level": row[1],
                "fraud_probability": row[2],
                "confidence_score": row[3],
            }
            for row in rows
        ],
    }

    # Calculate risk distribution
    for row in rows:
        risk_level = row[1]
        summary["risk_distribution"][risk_level] = (
            summary["risk_distribution"].get(risk_level, 0) + 1
        )

    return summary


if __name__ == "__main__":
    # Initialize database
    init_database()

    # Run the server using FastMCP
    mcp.run(
        transport="http", port=8001, host="127.0.0.1", path="/mcp", stateless_http=True
    )
