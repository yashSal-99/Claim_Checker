import json
import logging
from app.agents.state import VerificationState, Claim
from app.agents.llm import query_llm

logger = logging.getLogger(__name__)

class FactVerifierAgent:
    def run(self, state: VerificationState) -> VerificationState:
        logger.info(f"Running FactVerifierAgent for session {state.session_id}")
        
        if not state.claims:
            logger.info("No claims found to verify.")
            state.status = "completed"
            return state
            
        state.status = "verifying"
        
        system_instruction = (
            "You are a professional fact-checker specializing in cross-referencing political statements "
            "with retrieved web evidence or general knowledge. Your goal is to assess the truthfulness of a claim and explain why "
            "it is True, False, Misleading, Partly True, or Inconclusive.\n\n"
            "Guidelines:\n"
            "1. Read the claim and all the provided evidence sources.\n"
            "2. Determine the veracity rating:\n"
            "   - 'True': The claim is fully supported by credible evidence.\n"
            "   - 'False': The claim is directly contradicted by credible evidence, or has been debunked.\n"
            "   - 'Partly True': The claim contains elements of truth but is missing important context or has minor inaccuracies.\n"
            "   - 'Misleading': The claim uses accurate statistics or facts in a deceptive, out-of-context way to paint a false picture.\n"
            "   - 'Inconclusive': There is not enough credible evidence or context to support or refute the claim.\n"
            "3. Determine the confidence_score:\n"
            "   - Provide an integer between 0 and 100 representing the certainty of your verdict. If the claim is highly verifiable, score 80-100. If no evidence is found and it is inconclusive, score under 40.\n"
            "4. Provide a detailed, analytical explanation explaining your reasoning. Cite specific facts or numbers from the evidence.\n"
            "5. IMPORTANT: Automatically detect the language of the claim and write the explanation in the same language as the claim (Marathi, Hindi, or English). For instance, if the claim is in Marathi, write the explanation in Marathi.\n"
            "6. Output must be structured strictly as a JSON object with three fields:\n"
            "   - 'veracity': one of ['True', 'False', 'Misleading', 'Partly True', 'Inconclusive']\n"
            "   - 'explanation': the written verification details in the same language as the claim.\n"
            "   - 'confidence_score': an integer between 0 and 100.\n\n"
            "Do not include any explanation or markdown formatting (like ```json ... ```) in your response, just return a raw JSON object."
        )
        
        for index, claim in enumerate(state.claims):
            logger.info(f"Verifying claim {index+1}/{len(state.claims)}: '{claim.claim_text}'")
            
            # Compile evidence context
            evidence_str = ""
            if claim.evidence_sources:
                for s_idx, source in enumerate(claim.evidence_sources):
                    evidence_str += f"Source [{s_idx+1}]: {source.title} ({source.url})\n"
                    evidence_str += f"Snippet: {source.snippet}\n\n"
            else:
                evidence_str = "No online search evidence sources found. Please verify using your own general knowledge or classify as Inconclusive.\n"
                
            prompt = (
                f"Verify this claim:\n"
                f"Claim: '{claim.claim_text}'\n"
                f"Speaker: {claim.speaker}\n\n"
                f"Retrieved Evidence:\n{evidence_str}"
            )
            
            try:
                llm_response = query_llm(prompt=prompt, system_instruction=system_instruction)
                logger.info(f"LLM verification response: {llm_response}")
                
                cleaned_response = llm_response.strip()
                if cleaned_response.startswith("```json"):
                    cleaned_response = cleaned_response.split("```json")[1].split("```")[0].strip()
                elif cleaned_response.startswith("```"):
                    cleaned_response = cleaned_response.split("```")[1].split("```")[0].strip()
                    
                result = json.loads(cleaned_response)
                claim.veracity = result.get("veracity", "Inconclusive")
                claim.explanation = result.get("explanation", "").strip()
                claim.confidence_score = int(result.get("confidence_score", 0))
            except Exception as e:
                logger.error(f"Failed to parse verification response for claim: {e}")
                claim.veracity = "Inconclusive"
                claim.explanation = f"Error during verification: {str(e)}"
                claim.confidence_score = 0
                
        state.status = "completed"
        return state
