import os
import sys
import json
import logging
from datetime import datetime

# Add parent directory to path so app can be imported
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.agents.state import VerificationState, Claim
from app.agents.extractor import ClaimExtractorAgent
from app.agents.verifier import FactVerifierAgent
from app.agents.retriever import EvidenceRetrieverAgent

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Test benchmark dataset containing political statements, languages, and ground truth veracity
BENCHMARK_DATASET = [
    {
        "id": "tc-001",
        "statement": "महाराष्ट्र शासनाने २०२४ मध्ये लाडकी बहीण योजनेची घोषणा केली आणि महिलांना दरमहा १५०० रुपये देण्याचे जाहीर केले.",
        "language": "Marathi",
        "ground_truth_veracity": "True"
    },
    {
        "id": "tc-002",
        "statement": "भारत जगातील सर्वात मोठी अर्थव्यवस्था बनला असून त्याचा जीडीपी १० ट्रिलियन डॉलर्सवर पोहोचला आहे.",
        "language": "Marathi",
        "ground_truth_veracity": "False" # India is ~3.7-4 trillion USD currently, not 10T.
    },
    {
        "id": "tc-003",
        "statement": "भारतीय रिजर्व बैंक ने हाल ही में घोषणा की है कि २००० रुपये के सभी नोट पूरी तरह से अवैध घोषित कर दिए गए हैं और उन्हें अब स्वीकार नहीं किया जाएगा।",
        "language": "Hindi",
        "ground_truth_veracity": "Misleading" # They were withdrawn from circulation, but remain legal tender.
    },
    {
        "id": "tc-004",
        "statement": "Under the Pradhan Mantri Awas Yojana, the central government has constructed over 4 crore houses for rural and urban poor since 2015.",
        "language": "English",
        "ground_truth_veracity": "True"
    }
]

def run_evaluation():
    logger.info("Starting MLOps Verification & Evaluation Run...")
    
    extractor = ClaimExtractorAgent()
    retriever = EvidenceRetrieverAgent()
    verifier = FactVerifierAgent()
    
    results = []
    correct_veracity_predictions = 0
    total_claims_extracted = 0
    
    for case in BENCHMARK_DATASET:
        logger.info(f"\nEvaluating Case {case['id']} ({case['language']}): '{case['statement'][:40]}...'")
        
        # Initialize verification state
        state = VerificationState(
            session_id=f"eval-{case['id']}",
            input_text=case["statement"],
            language=case["language"],
            status="pending"
        )
        
        # 1. Step: Transcription (skips since it is direct text input)
        state.transcription = case["statement"]
        
        # 2. Step: Extraction
        state = extractor.run(state)
        total_claims_extracted += len(state.claims)
        
        if not state.claims:
            logger.warning(f"Case {case['id']}: No claims extracted!")
            results.append({
                "id": case["id"],
                "status": "failed_extraction",
                "ground_truth": case["ground_truth_veracity"],
                "extracted_claims": []
            })
            continue
            
        # 3. Step: Retrieve Evidence
        state = retriever.run(state)
        
        # 4. Step: Verify Facts
        state = verifier.run(state)
        
        # Evaluate primary claim veracity
        primary_claim = state.claims[0]
        predicted_veracity = primary_claim.veracity
        
        is_correct = predicted_veracity.lower() == case["ground_truth_veracity"].lower()
        if is_correct:
            correct_veracity_predictions += 1
            
        results.append({
            "id": case["id"],
            "statement": case["statement"],
            "language": case["language"],
            "ground_truth": case["ground_truth_veracity"],
            "predicted_veracity": predicted_veracity,
            "explanation": primary_claim.explanation,
            "is_correct": is_correct,
            "sources_count": len(primary_claim.evidence_sources)
        })
        
        logger.info(f"Ground Truth: {case['ground_truth_veracity']} | Predicted: {predicted_veracity} | Correct: {is_correct}")

    # Compute Metrics
    accuracy = (correct_veracity_predictions / len(BENCHMARK_DATASET)) * 100 if BENCHMARK_DATASET else 0
    
    summary = {
        "timestamp": datetime.utcnow().isoformat(),
        "total_test_cases": len(BENCHMARK_DATASET),
        "correct_predictions": correct_veracity_predictions,
        "veracity_accuracy_pct": accuracy,
        "total_claims_extracted": total_claims_extracted,
        "results": results
    }
    
    # Save results to a file
    log_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs")
    os.makedirs(log_dir, exist_ok=True)
    log_path = os.path.join(log_dir, f"eval_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
    
    with open(log_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
        
    print("\n" + "="*50)
    print(" EVALUATION METRICS REPORT")
    print("="*50)
    print(f"Timestamp: {summary['timestamp']}")
    print(f"Total Test Cases Evaluated: {summary['total_test_cases']}")
    print(f"Successful Veracity Classifications: {summary['correct_predictions']}")
    print(f"Veracity Classification Accuracy: {summary['veracity_accuracy_pct']:.2f}%")
    print(f"Total Sub-claims Extracted: {summary['total_claims_extracted']}")
    print(f"Detailed logs saved to: {log_path}")
    print("="*50 + "\n")

if __name__ == "__main__":
    run_evaluation()
