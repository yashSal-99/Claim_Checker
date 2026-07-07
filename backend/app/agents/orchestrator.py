import threading
import logging
from app.agents.state import VerificationState, Claim, EvidenceSource
from app.agents.transcriber import TranscriberAgent
from app.agents.extractor import ClaimExtractorAgent
from app.agents.retriever import EvidenceRetrieverAgent
from app.agents.verifier import FactVerifierAgent
from app.database import update_session, add_claim, get_session

logger = logging.getLogger(__name__)

class VerificationOrchestrator:
    def __init__(self):
        self.transcriber = TranscriberAgent()
        self.extractor = ClaimExtractorAgent()
        self.retriever = EvidenceRetrieverAgent()
        self.verifier = FactVerifierAgent()

    def run_pipeline(self, session_id: str, audio_path: str = None):
        """
        Loads session from DB, runs each agent, and saves state to DB.
        Designed to be run in a background thread.
        """
        logger.info(f"Starting pipeline execution for session {session_id}")
        
        # Load initial session details
        session_data = get_session(session_id)
        if not session_data:
            logger.error(f"Session {session_id} not found in database.")
            return
            
        # Create verification state
        state = VerificationState(
            session_id=session_id,
            input_url=session_data.get("input_url"),
            input_text=session_data.get("input_text"),
            audio_path=audio_path,
            language=session_data.get("language", "auto"),
            status="pending"
        )
        
        try:
            # 1. Transcribe
            logger.info("Step 1: Running Transcriber Agent...")
            update_session(session_id, status="transcribing")
            state = self.transcriber.run(state)
            update_session(session_id, transcription=state.transcription)
            
            if state.status == "failed":
                update_session(session_id, status="failed", error_message=state.error_message)
                logger.error(f"Transcriber agent failed: {state.error_message}")
                return
                
            # 2. Extract Claims
            logger.info("Step 2: Running Claim Extractor Agent...")
            update_session(session_id, status="extracting")
            state = self.extractor.run(state)
            
            if state.status == "failed":
                update_session(session_id, status="failed", error_message=state.error_message)
                logger.error(f"Extractor agent failed: {state.error_message}")
                return
                
            # 3. Retrieve Evidence
            logger.info("Step 3: Running Evidence Retriever Agent...")
            update_session(session_id, status="retrieving")
            state = self.retriever.run(state)
            
            if state.status == "failed":
                update_session(session_id, status="failed", error_message=state.error_message)
                logger.error(f"Retriever agent failed: {state.error_message}")
                return
                
            # 4. Verify Facts
            logger.info("Step 4: Running Fact Verifier Agent...")
            update_session(session_id, status="verifying")
            state = self.verifier.run(state)
            
            if state.status == "failed" or state.status == "error":
                update_session(session_id, status="failed", error_message=state.error_message)
                logger.error(f"Verifier agent failed: {state.error_message}")
                return
                
            # Save claims and completed status
            logger.info("Pipeline completed. Saving results to database...")
            for claim in state.claims:
                add_claim(
                    claim_id=claim.id,
                    session_id=session_id,
                    claim_text=claim.claim_text,
                    speaker=claim.speaker,
                    veracity=claim.veracity,
                    explanation=claim.explanation,
                    evidence_sources=[src.dict() for src in claim.evidence_sources],
                    confidence_score=claim.confidence_score
                )
                
            update_session(session_id, status="completed")
            logger.info(f"Pipeline successfully completed for session {session_id}")
            
        except Exception as e:
            logger.exception(f"Unhandled error in verification pipeline for session {session_id}")
            update_session(session_id, status="failed", error_message=str(e))

    def run_pipeline_async(self, session_id: str, audio_path: str = None):
        """
        Starts the pipeline in a background thread.
        """
        thread = threading.Thread(target=self.run_pipeline, args=(session_id, audio_path))
        thread.daemon = True
        thread.start()
        logger.info(f"Dispatched pipeline thread for session {session_id}")
