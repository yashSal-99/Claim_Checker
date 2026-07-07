from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional

class EvidenceSource(BaseModel):
    title: str
    url: str
    snippet: str
    source_name: str
    publish_date: Optional[str] = None

class Claim(BaseModel):
    id: str
    claim_text: str
    speaker: str
    veracity: str = "Inconclusive"  # True, False, Misleading, Partly True, Inconclusive
    explanation: str = ""
    confidence_score: int = 0
    evidence_sources: List[EvidenceSource] = Field(default_factory=list)

class VerificationState(BaseModel):
    session_id: str
    input_url: Optional[str] = None
    input_text: Optional[str] = None
    audio_path: Optional[str] = None
    language: str = "Marathi"  # Marathi, Hindi, English
    status: str = "pending"  # pending, transcribing, extracting, retrieving, verifying, completed, failed
    transcription: str = ""
    claims: List[Claim] = Field(default_factory=list)
    error_message: Optional[str] = None
