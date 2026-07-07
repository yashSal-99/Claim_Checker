import json
import uuid
import logging
from app.agents.state import VerificationState, Claim
from app.agents.llm import query_llm

logger = logging.getLogger(__name__)

class ClaimExtractorAgent:
    def run(self, state: VerificationState) -> VerificationState:
        logger.info(f"Running ClaimExtractorAgent for session {state.session_id}")
        
        if not state.transcription:
            state.error_message = "No transcription content available to extract claims from."
            state.status = "failed"
            return state
            
        state.status = "extracting"
        
        system_instruction = (
            "You are an expert fact-checking claim extractor. Your task is to analyze transcriptions of news reports, "
            "broadcasts, articles, political statements, or general media content, and extract all discrete, verifiable, factual claims.\n\n"
            "Guidelines:\n"
            "1. Extract ONLY factual assertions that can be checked against data (e.g., statistics, news events, budget details, legislative actions, "
            "policy approvals, project completions, historical events, economic metrics).\n"
            "2. IGNORE purely subjective opinions, political rhetoric, wishes, predictions, or greetings.\n"
            "3. Automatically detect the language of the transcription (Marathi, Hindi, or English).\n"
            "4. Keep the extracted claim text in the same language as the transcription (Devanagari for Marathi/Hindi, Latin for English).\n"
            "5. Format the output strictly as a JSON array of objects, where each object has fields:\n"
            "   - 'claim_text': the exact or summarized factual statement made.\n"
            "   - 'speaker': the person or news outlet who made the claim, or 'Reporter/Speaker' if not explicitly named.\n\n"
            "Few-Shot Examples:\n"
            "Input: \"इंडिया वुमन्स फिफा 2026\"\n"
            "Output: [{\"claim_text\": \"इंडिया वुमन्स फिफा 2026 मध्ये भाग घेणार आहे\", \"speaker\": \"Reporter/Speaker\"}]\n\n"
            "Input: \"इंडिया पार्टिसिपेट इन फिफा अँड फोन\"\n"
            "Output: [{\"claim_text\": \"इंडिया फिफा मध्ये पार्टिसिपेट करणार आहे\", \"speaker\": \"Reporter/Speaker\"}]\n\n"
            "Input: \"Sachin scored 100 centuries in cricket.\"\n"
            "Output: [{\"claim_text\": \"Sachin Tendulkar scored 100 centuries in cricket.\", \"speaker\": \"Reporter/Speaker\"}]\n\n"
            "Do not include any explanation or markdown formatting (like ```json ... ```) in your response, just return a raw JSON list."
        )
        
        prompt = (
            f"Analyze the following transcription and extract all verifiable claims:\n\n"
            f"Transcription:\n\"\"\"\n{state.transcription}\n\"\"\""
        )
        
        try:
            llm_response = query_llm(prompt=prompt, system_instruction=system_instruction)
            logger.info(f"LLM extraction response: {llm_response}")
            
            # Clean response if markdown blocks were returned despite instructions
            cleaned_response = llm_response.strip()
            if cleaned_response.startswith("```json"):
                cleaned_response = cleaned_response.split("```json")[1].split("```")[0].strip()
            elif cleaned_response.startswith("```"):
                cleaned_response = cleaned_response.split("```")[1].split("```")[0].strip()
                
            raw_claims = json.loads(cleaned_response)
            
            extracted_claims = []
            for item in raw_claims:
                claim_text = item.get("claim_text", "").strip()
                speaker = item.get("speaker", "Speaker").strip()
                
                if claim_text:
                    claim_id = str(uuid.uuid4())[:8]
                    extracted_claims.append(Claim(
                        id=claim_id,
                        claim_text=claim_text,
                        speaker=speaker
                    ))
            
            state.claims = extracted_claims
            state.status = "retrieving"
            logger.info(f"Extracted {len(extracted_claims)} claims.")
            
        except Exception as e:
            logger.exception("Error extracting claims")
            state.error_message = f"Claim extraction failed: {str(e)}"
            state.status = "failed"
            
        return state
