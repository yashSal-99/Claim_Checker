import logging
import httpx
from typing import List
from app.utils.search import search_duckduckgo_free
from app.agents.state import VerificationState, Claim, EvidenceSource
from app.config import GOOGLE_FACT_CHECK_API_KEY
from app.agents.llm import query_llm

logger = logging.getLogger(__name__)

class EvidenceRetrieverAgent:
    def run(self, state: VerificationState) -> VerificationState:
        logger.info(f"Running EvidenceRetrieverAgent for session {state.session_id}")
        
        if not state.claims:
            logger.info("No claims found to retrieve evidence for.")
            state.status = "verifying"
            return state
            
        state.status = "retrieving"
        
        for index, claim in enumerate(state.claims):
            logger.info(f"Retrieving evidence for claim {index+1}/{len(state.claims)}: '{claim.claim_text}'")
            
            # Step 1: Generate English translation of query if not English
            search_queries = [claim.claim_text]
            if state.language.lower() in ["marathi", "hindi"]:
                en_query = self._translate_claim_to_english(claim.claim_text, state.language)
                if en_query and en_query != claim.claim_text:
                    search_queries.append(en_query)
                    logger.info(f"Translated query to English: '{en_query}'")
            
            evidence_sources = []
            
            # Step 2: Query Google Fact Check Tools API if key available
            if GOOGLE_FACT_CHECK_API_KEY:
                for q in search_queries:
                    fact_checks = self._search_google_fact_check(q)
                    evidence_sources.extend(fact_checks)
            
            # Step 3: Query DuckDuckGo Search (always run to get general articles)
            for q in search_queries:
                web_results = self._search_duckduckgo(q, state.language)
                evidence_sources.extend(web_results)
                
            # Deduplicate by URL
            unique_sources = {}
            for source in evidence_sources:
                if source.url not in unique_sources:
                    unique_sources[source.url] = source
                    
            claim.evidence_sources = list(unique_sources.values())[:6] # Limit to top 6 best evidence sources
            logger.info(f"Retrieved {len(claim.evidence_sources)} evidence sources for claim '{claim.claim_text}'")
            
        state.status = "verifying"
        return state

    def _translate_claim_to_english(self, text: str, source_lang: str) -> str:
        prompt = (
            f"You are a translator. Translate this {source_lang} factual claim into a concise English search query "
            f"that can be used on Google/DuckDuckGo to check its validity. Keep names and numbers exact. "
            f"Only return the translated search query, nothing else.\n\n"
            f"Claim: {text}"
        )
        try:
            translation = query_llm(prompt=prompt)
            return translation.strip().replace('"', '')
        except Exception as e:
            logger.warning(f"Translation failed: {e}")
            return text

    def _search_google_fact_check(self, query: str) -> List[EvidenceSource]:
        sources = []
        url = "https://factchecktools.googleapis.com/v1alpha1/claims:search"
        params = {
            "query": query,
            "key": GOOGLE_FACT_CHECK_API_KEY,
            "pageSize": 3
        }
        try:
            logger.info(f"Searching Google Fact Check API for '{query}'...")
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
                        
                        sources.append(EvidenceSource(
                            title=f"Google Fact Check: {publisher}",
                            url=review_url,
                            snippet=snippet,
                            source_name=publisher
                        ))
        except Exception as e:
            logger.warning(f"Google Fact Check API query failed: {e}")
        return sources

    def _search_duckduckgo(self, query: str, language: str) -> List[EvidenceSource]:
        sources = []
        try:
            logger.info(f"Searching DuckDuckGo for '{query}'...")
            results = search_duckduckgo_free(query, max_results=5, language=language)
            for r in results:
                sources.append(EvidenceSource(
                    title=r.get("title", "Web Article"),
                    url=r.get("url", ""),
                    snippet=r.get("snippet", ""),
                    source_name=r.get("source_name", "web-source")
                ))
        except Exception as e:
            logger.warning(f"DuckDuckGo search failed: {e}")
        return sources
