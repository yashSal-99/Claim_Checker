import os
from openai import OpenAI
import google.generativeai as genai
import logging
from app.config import OPENROUTER_API_KEY, GEMINI_API_KEY

logger = logging.getLogger(__name__)

# Initialize clients
openrouter_client = None
if OPENROUTER_API_KEY:
    openrouter_client = OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=OPENROUTER_API_KEY
    )

if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)

def query_llm(prompt: str, system_instruction: str = "") -> str:
    """
    Unified function to query LLM using OpenRouter (Free models) or Google Gemini API directly.
    """
    if not OPENROUTER_API_KEY and not GEMINI_API_KEY:
        # Mock data fallback for development if no keys are configured at all
        logger.warning("No LLM keys configured! Returning mock response.")
        return _get_mock_response(prompt)

    # Try OpenRouter if configured
    if openrouter_client:
        models_to_try = [
            "meta-llama/llama-3.1-8b-instruct:free",
            "google/gemma-2-9b-it:free",
            "qwen/qwen-2.5-7b-instruct:free",
            "microsoft/phi-3-medium-128k-instruct:free",
            "microsoft/phi-3-mini-128k-instruct:free",
            "meta-llama/llama-3-8b-instruct:free",
            "openrouter/free"
        ]
        
        last_error = None
        for model in models_to_try:
            try:
                logger.info(f"Querying OpenRouter with model '{model}'...")
                messages = []
                if system_instruction:
                    messages.append({"role": "system", "content": system_instruction})
                messages.append({"role": "user", "content": prompt})
                
                response = openrouter_client.chat.completions.create(
                    model=model,
                    messages=messages,
                    extra_headers={
                        "HTTP-Referer": "https://github.com/claim-checker",
                        "X-Title": "Claim Checker Agent"
                    }
                )
                return response.choices[0].message.content.strip()
            except Exception as e:
                logger.warning(f"OpenRouter query failed for model '{model}': {e}. Trying next model...")
                last_error = e
                # Check for rate limit or credit issues and fail immediately if no Gemini fallback is configured
                err_str = str(e).lower()
                if ("rate limit" in err_str or "429" in err_str or "credit" in err_str) and not GEMINI_API_KEY:
                    raise RuntimeError(f"OpenRouter API limit exceeded: {e}")
                continue
                
        # If OpenRouter failed but we have Gemini API Key, try Gemini as a fallback
        if GEMINI_API_KEY:
            logger.info("All OpenRouter attempts failed/rate-limited. Falling back to Gemini API...")
        else:
            raise RuntimeError(f"OpenRouter API limit exceeded: {last_error}")
            
    if GEMINI_API_KEY:
        try:
            logger.info("Querying LLM via direct Gemini API...")
            model = genai.GenerativeModel(
                model_name="gemini-1.5-flash",
                system_instruction=system_instruction if system_instruction else None
            )
            response = model.generate_content(prompt)
            return response.text.strip()
        except Exception as e:
            logger.error(f"Gemini API query failed: {e}")
            raise e

def _get_mock_response(prompt: str) -> str:
    """
    Provides mock JSON strings based on prompts if no keys are configured.
    """
    # Simple check for claim extraction vs verification
    if "extract" in prompt.lower() or "claims" in prompt.lower():
        return """
        [
          {
            "claim_text": "महाराष्ट्रात दरडोई उत्पन्न चालू वर्षात १० टक्क्यांनी वाढले आहे.",
            "speaker": "politician"
          },
          {
            "claim_text": "आमच्या सरकारने राज्यात १५ नवीन शासकीय वैद्यकीय महाविद्यालये सुरू केली आहेत.",
            "speaker": "politician"
          }
        ]
        """
    else:
        return """
        {
          "veracity": "Partly True",
          "explanation": "शासकीय आकडेवारीनुसार महाराष्ट्रात दरडोई उत्पन्न वाढले आहे, परंतु ती वाढ ८.५% आहे, १०% नाही. तसेच वैद्यकीय महाविद्यालयांचे बांधकाम अजून सुरू आहे."
        }
        """
