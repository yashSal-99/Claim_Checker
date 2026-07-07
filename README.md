# Claim Checker 🎯

Claim Checker is an **Agentic AI-Powered Fact-Checking & Verification Platform**. It transcribes multilingual audio speech, extracts discrete factual assertions, queries live search engines and fact databases, and computes an objective veracity rating supported by source evidence and structured reasoning.

---

## 🌟 Key Features

* **🎙️ Multilingual Speech Transcription**: Record audio speech directly from the browser. Supports hybrid speech transcriptions (Marathi, Hindi, English, and Hinglish/Marathish).
* **🔍 Agentic Claim Extraction**: Automatically identifies and isolates discrete, verifiable assertions from speech transcripts using advanced few-shot prompting techniques.
* **🌐 Automated Evidence Retrieval**: Searches fact-checking databases and live web results to gather corroborating or contradictory sources.
* **⚖️ Veracity Grading System**: Computes an objective veracity rating (True, False, Misleading, Partly True, or Inconclusive) alongside confidence scores.
* **🎨 Premium Glassmorphic UI**: Sleek, responsive, and minimalist design featuring a live timeline tracking the verification pipeline's agent actions.

---

## 🏗️ Architecture & Workflow

The platform operates on a sequential agentic workflow:

```mermaid
graph TD
    A[User Audio/Text Input] --> B[Transcriber Agent]
    B --> C[Claim Extractor Agent]
    C --> D[Evidence Retriever Agent]
    D --> E[Fact Verifier Agent]
    E --> F[Dashboard Output]
```

1. **Transcriber Agent**: Dynamically checks audio files, auto-resolving local `ffmpeg` (prepending to system PATH via WinGet directories) to convert browser WebM recordings to WAV. Transcribes using Gemini File API (preferred) or Google Web Speech fallback.
2. **Claim Extractor Agent**: Utilizes few-shot templates to extract factual claims from transcribed inputs.
3. **Evidence Retriever Agent**: Queries web sources and database tools for evidence.
4. **Fact Verifier Agent**: Cross-references the claims with gathered evidence and compiles references.

---

## 🚀 Getting Started

### Prerequisites
* Python 3.10+
* Node.js v18+
* FFmpeg (Auto-resolved if installed via WinGet, or manually added to PATH)

---

### 1. Backend Setup (FastAPI)
1. Navigate to the backend directory:
   ```bash
   cd backend
   ```
2. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   # On Windows:
   .\venv\Scripts\activate
   # On macOS/Linux:
   source venv/bin/activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Configure your `.env` file (copied from `.env.example`):
   ```env
   OPENROUTER_API_KEY=your_openrouter_key
   GEMINI_API_KEY=your_gemini_key
   ```
5. Run the server:
   ```bash
   python -m uvicorn app.main:app --reload
   ```
   * *Backend API runs at: `http://localhost:8000`*

---

### 2. Frontend Setup (React + Vite)
1. Navigate to the frontend directory:
   ```bash
   cd ../frontend
   ```
2. Install npm dependencies:
   ```bash
   npm install
   ```
3. Start the Vite development server:
   ```bash
   npm run dev
   ```
   * *Frontend runs at: `http://localhost:5173`*

---

## 📂 Project Structure

```text
├── backend/
│   ├── app/
│   │   ├── agents/          # Transcriber, Extractor, Retriever, Verifier agents
│   │   ├── utils/           # Search and scraping tools
│   │   ├── database.py      # SQLite session database
│   │   └── main.py          # FastAPI application routes
│   └── requirements.txt     # Python dependencies
├── frontend/
│   ├── src/                 # React UI components and custom styling
│   ├── index.html           # Document root
│   └── package.json         # Node dependencies
└── mcp-servers/             # Model Context Protocol servers
```
