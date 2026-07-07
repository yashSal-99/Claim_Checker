import re
import httpx
import logging
from urllib.parse import unquote
import html

logger = logging.getLogger(__name__)

def search_wikipedia(query: str, language: str = "English") -> list:
    """
    Search Wikipedia using their official keyless API.
    Handles Marathi, Hindi, and English subdomains.
    """
    lang_subdomain = "mr" if language.lower() == "marathi" else ("hi" if language.lower() == "hindi" else "en")
    url = f"https://{lang_subdomain}.wikipedia.org/w/api.php"
    params = {
        "action": "query",
        "list": "search",
        "srsearch": query,
        "utf8": "",
        "format": "json",
        "srlimit": 5
    }
    try:
        logger.info(f"Searching Wikipedia ({lang_subdomain}) for '{query}'...")
        headers = {
            "User-Agent": "ClaimCheckerBot/1.0 (contact@claimchecker.org; factchecker-app)"
        }
        response = httpx.get(url, params=params, headers=headers, timeout=10)
        if response.status_code == 200:
            data = response.json()
            search_results = data.get("query", {}).get("search", [])
            results = []
            for r in search_results:
                title = r.get("title", "")
                page_id = r.get("pageid", "")
                snippet = r.get("snippet", "")
                
                # Remove HTML bold tags (e.g. <span class="searchmatch">...</span>)
                snippet = re.sub(r'<[^>]*>', '', snippet).strip()
                snippet = html.unescape(snippet)
                
                page_url = f"https://{lang_subdomain}.wikipedia.org/?curid={page_id}"
                results.append({
                    "title": f"Wikipedia: {title}",
                    "url": page_url,
                    "snippet": snippet,
                    "source_name": f"{lang_subdomain}.wikipedia.org"
                })
            return results
    except Exception as e:
        logger.warning(f"Wikipedia search failed: {e}")
    return []

def search_duckduckgo_free(query: str, max_results: int = 5, language: str = "English") -> list:
    """
    Scrapes html.duckduckgo.com for search results using pure Python.
    Falls back to Wikipedia search if blocked by DDG captcha/bot challenges.
    """
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    url = f"https://html.duckduckgo.com/html/?q={query}"
    
    try:
        logger.info(f"Scraping DDG HTML for '{query}'...")
        response = httpx.get(url, headers=headers, timeout=10)
        
        # If blocked or returns 202 Accepted (which usually means captcha anomaly modal in DDG), fallback to Wikipedia
        if response.status_code != 200 or "anomaly-modal" in response.text:
            logger.warning(f"DDG search blocked (Status: {response.status_code}). Falling back to Wikipedia...")
            return search_wikipedia(query, language)[:max_results]
            
        html_content = response.text
        blocks = html_content.split('<div class="result results_links results_links_deep web-result')
        
        results = []
        for block in blocks[1:max_results+1]:
            # Extract title and redirect URL
            title_link_match = re.search(r'<a rel="nofollow" class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', block, re.DOTALL)
            
            # Extract snippet
            snippet_match = re.search(r'<a class="result__snippet"[^>]*>(.*?)</a>', block, re.DOTALL)
            
            if title_link_match:
                raw_url = title_link_match.group(1)
                title = title_link_match.group(2)
                
                # Clean HTML tags and entities
                title = re.sub(r'<[^>]*>', '', title).strip()
                title = html.unescape(title)
                
                # Decode redirect URL
                real_url = raw_url
                if "uddg=" in raw_url:
                    real_url = raw_url.split("uddg=")[1].split("&")[0]
                    real_url = unquote(real_url)
                elif raw_url.startswith("//"):
                    real_url = "https:" + raw_url
                    
                snippet = ""
                if snippet_match:
                    snippet = snippet_match.group(1)
                    snippet = re.sub(r'<[^>]*>', '', snippet).strip()
                    snippet = html.unescape(snippet)
                    
                results.append({
                    "title": title,
                    "url": real_url,
                    "snippet": snippet,
                    "source_name": _get_domain(real_url)
                })
                
        if not results:
            logger.warning("DDG returned 0 results. Falling back to Wikipedia...")
            return search_wikipedia(query, language)[:max_results]
            
        return results
    except Exception as e:
        logger.error(f"Custom DDG search failed: {e}. Falling back to Wikipedia...")
        return search_wikipedia(query, language)[:max_results]

def _get_domain(url: str) -> str:
    try:
        from urllib.parse import urlparse
        domain = urlparse(url).netloc
        return domain.replace("www.", "")
    except:
        return "web-article"

