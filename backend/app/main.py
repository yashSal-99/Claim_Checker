from fastapi import FastAPI, BackgroundTasks, HTTPException, File, UploadFile, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
import uuid
import logging
import os
import tempfile
import shutil
from app.database import init_db, create_session, get_session, get_all_sessions
from app.agents.orchestrator import VerificationOrchestrator

# Setup Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger(__name__)

app = FastAPI(title="Political Claim Verification Platform API")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request Models
class VerifyRequest(BaseModel):
    input_url: Optional[str] = None
    input_text: Optional[str] = None
    language: str = "auto"

# Initialize Orchestrator
orchestrator = VerificationOrchestrator()

@app.on_event("startup")
def startup_event():
    logger.info("Initializing database...")
    init_db()
    logger.info("Database initialized successfully.")

@app.post("/api/verify")
def verify_claim(request: VerifyRequest, background_tasks: BackgroundTasks):
    if not request.input_url and not request.input_text:
        raise HTTPException(status_code=400, detail="Either 'input_url' or 'input_text' must be provided.")
        
    session_id = str(uuid.uuid4())
    logger.info(f"Creating verify session {session_id} for lang {request.language}")
    
    # Store initial state in DB
    create_session(
        session_id=session_id,
        input_url=request.input_url or "",
        input_text=request.input_text or "",
        language=request.language
    )
    
    # Dispatch pipeline execution in background thread
    orchestrator.run_pipeline_async(session_id)
    
    return {"session_id": session_id, "status": "pending"}

@app.post("/api/verify-audio")
async def verify_audio(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    language: str = Form("auto")
):
    temp_dir = tempfile.mkdtemp()
    file_extension = os.path.splitext(file.filename)[1] or ".wav"
    session_id = str(uuid.uuid4())
    temp_file_path = os.path.join(temp_dir, f"upload_{session_id}{file_extension}")
    
    logger.info(f"Receiving audio upload: {file.filename} -> saving to {temp_file_path}")
    
    try:
        with open(temp_file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        logger.error(f"Failed to write uploaded file to disk: {e}")
        try:
            os.rmdir(temp_dir)
        except:
            pass
        raise HTTPException(status_code=500, detail="Failed to save uploaded audio file.")
        
    logger.info(f"Creating verify session {session_id} for uploaded audio in lang {language}")
    
    create_session(
        session_id=session_id,
        input_url="",
        input_text="[Audio Microphone Recording]",
        language=language
    )
    
    orchestrator.run_pipeline_async(session_id, audio_path=temp_file_path)
    
    return {"session_id": session_id, "status": "pending"}

@app.get("/api/status/{session_id}")
def get_status(session_id: str):
    session = get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    return session

@app.get("/api/history")
def get_history():
    return get_all_sessions()

@app.get("/")
def health_check():
    return {"status": "ok", "service": "claim-checker-backend"}
