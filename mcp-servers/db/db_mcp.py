from mcp.server.fastmcp import FastMCP
import sqlite3
import json
import os
import sys

# Add backend directory to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "backend")))
try:
    from app.database import DB_PATH
except ImportError:
    DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "backend", "claim_checker.db"))

mcp = FastMCP("FactCheck-DB-Server")

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

@mcp.tool()
def check_past_verifications(query: str) -> list:
    """
    Search the local database of previously verified political claims to see if a similar claim
    has already been fact-checked. Returns matching claims, their veracity, and explanations.
    """
    if not os.path.exists(DB_PATH):
        return []
        
    results = []
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        # Simple SQL LIKE search (can be enhanced to vector embeddings later if needed)
        # Search for claims matching the query keywords
        keywords = [k for k in query.split() if len(k) > 2]
        if not keywords:
            return []
            
        sql_query = "SELECT * FROM claims WHERE " + " OR ".join(["claim_text LIKE ?" for _ in keywords])
        params = [f"%{k}%" for k in keywords]
        
        rows = cursor.execute(sql_query, params).fetchall()
        for row in rows[:5]:
            r_dict = dict(row)
            r_dict["evidence_sources"] = json.loads(r_dict["evidence_sources"])
            results.append(r_dict)
            
        conn.close()
    except Exception as e:
        results.append({"error": f"Failed to search database: {str(e)}"})
    return results

@mcp.tool()
def get_verification_history() -> list:
    """
    Fetch a list of all political claim verification sessions that have been run in this workspace.
    """
    if not os.path.exists(DB_PATH):
        return []
        
    results = []
    try:
        conn = get_connection()
        cursor = conn.cursor()
        rows = cursor.execute("SELECT * FROM sessions ORDER BY created_at DESC LIMIT 20").fetchall()
        results = [dict(r) for r in rows]
        conn.close()
    except Exception as e:
        results.append({"error": f"Failed to fetch history: {str(e)}"})
    return results

if __name__ == "__main__":
    mcp.run()
