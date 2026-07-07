from mcp.server.fastmcp import FastMCP
import httpx
# Add backend directory to path if needed to read configs
import os
import sys
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "backend")))
from app.utils.search import search_duckduckgo_free
from urllib.parse import urlparse
try:
    from app.config import GOOGLE_FACT_CHECK_API_KEY
except ImportError:
    GOOGLE_FACT_CHECK_API_KEY = os.getenv("GOOGLE_FACT_CHECK_API_KEY", "")

mcp = FastMCP("FactCheck-Search-Server")

@mcp.tool()
def search_duckduckgo(query: str, max_results: int = 5, language: str = "English") -> list:
    """
    Search the live web using DuckDuckGo to find news articles, official government announcements, 
    statistics, and reports. Useful for finding context on claims.
    """
    try:
        return search_duckduckgo_free(query, max_results=max_results, language=language)
    except Exception as e:
        return [{"error": f"DuckDuckGo search failed: {str(e)}"}]

@mcp.tool()
def search_google_fact_check(query: str) -> list:
    """
    Search the Google Fact Check Tools database to see if a claim has already been checked
    and rated by professional fact-checking organizations (like BoomLive, AltNews, PIB Fact Check).
    """
    sources = []
    if not GOOGLE_FACT_CHECK_API_KEY:
        return [{"error": "Google Fact Check API Key is not configured."}]
        
    url = "https://factchecktools.googleapis.com/v1alpha1/claims:search"
    params = {
        "query": query,
        "key": GOOGLE_FACT_CHECK_API_KEY,
        "pageSize": 3
    }
    try:
        response = httpx.get(url, params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            claims_data = data.get("claims", [])
            for c in claims_data:
                claim_text = c.get("text", "")
                claimant = c.get("claimant", "")
                claim_reviews = c.get("claimReview", [])
                
                for review in claim_reviews:
                    publisher = review.get("publisher", {}).get("name", "Fact Checker")
                    review_url = review.get("url", "")
                    title = review.get("title", "")
                    rating = review.get("textualRating", "")
                    
                    snippet = f"Claim checked: '{claim_text}' by {claimant}. Fact-check result: '{rating}'. Review: '{title}'"
                    
                    sources.append({
                        "title": f"Google Fact Check: {publisher}",
                        "url": review_url,
                        "snippet": snippet,
                        "source_name": publisher
                    })
    except Exception as e:
        sources.append({"error": f"Google Fact Check API query failed: {str(e)}"})
    return sources

if __name__ == "__main__":
    mcp.run()
