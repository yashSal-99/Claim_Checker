import httpx
import time
import sys
import io

# Force console to output UTF-8 for Devanagari script (Marathi/Hindi) on Windows
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

def test_api():
    print("Starting API Integration Test...")
    url = "http://localhost:8000/api/verify"
    payload = {
        "input_text": "महाराष्ट्रात दरडोई उत्पन्न १० टक्क्यांनी वाढले आहे.",
        "language": "Marathi"
    }
    
    # 1. Post verify request
    try:
        response = httpx.post(url, json=payload, timeout=10)
    except Exception as e:
        print(f"Failed to connect to FastAPI server at {url}. Make sure uvicorn is running! Error: {e}")
        sys.exit(1)
        
    if response.status_code != 200:
        print(f"POST request failed with status: {response.status_code}")
        print(response.text)
        sys.exit(1)
        
    data = response.json()
    session_id = data.get("session_id")
    print(f"Started verification session: {session_id}")
    
    # 2. Poll status
    status_url = f"http://localhost:8000/api/status/{session_id}"
    while True:
        status_resp = httpx.get(status_url, timeout=10)
        if status_resp.status_code != 200:
            print(f"Failed to fetch status: {status_resp.status_code}")
            sys.exit(1)
            
        status_data = status_resp.json()
        status = status_data.get("status")
        print(f"Current Status: {status}")
        
        if status == "completed":
            print("\nVerification Session Completed Successfully!")
            print(f"Transcription: {status_data.get('transcription')}")
            claims = status_data.get("claims", [])
            print(f"Found {len(claims)} claims:")
            for idx, claim in enumerate(claims):
                print(f"\n[{idx+1}] Claim: {claim.get('claim_text')}")
                print(f"    Speaker:  {claim.get('speaker')}")
                print(f"    Veracity: {claim.get('veracity')}")
                print(f"    Explanation: {claim.get('explanation')}")
                print(f"    Evidence Sources: {len(claim.get('evidence_sources', []))} sources found.")
            break
        elif status == "failed":
            print(f"\nVerification Failed! Error: {status_data.get('error_message')}")
            sys.exit(1)
            
        time.sleep(2)

if __name__ == "__main__":
    test_api()
