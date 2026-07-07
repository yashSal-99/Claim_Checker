import React, { useState, useEffect, useRef } from 'react';

const API_BASE = "http://localhost:8000";

const LOCALIZATION = {
  Marathi: {
    title: "सत्यता पडताळणी मंच",
    subtitle: "एजंट एआय द्वारे संचालित बातम्या आणि तथ्य पडताळणी",
    inputLabelMic: "मायक्रोफोन द्वारे बोला (ध्वनी मुद्रण सुरू करण्यासाठी खालील माइकवर क्लिक करा)",
    inputLabelText: "किंवा येथे थेट बातमी/मजकूर पेस्ट करा",
    languageLabel: "निवडलेली भाषा",
    verifyBtn: "तथ्य पडताळा",
    verifyingBtn: "पडताळणी सुरू आहे...",
    statusTitle: "पडताळणी टाइमलाइन",
    transcriptionTitle: "ऑडिओ संभाषण (मजकूर)",
    claimsTitle: "शोधलेले आणि पडताळलेले दावे",
    evidenceTitle: "पुरावे आणि संदर्भ स्रोत",
    historyTitle: "अलीकडील तपासण्या",
    explanationTitle: "तपशीलवार स्पष्टीकरण",
    noClaims: "तथ्य शोधत आहे...",
    textPlaceholder: "उदा. 'भारतात सोन्याच्या आयातीवर बंदी घालण्यात आली आहे आणि सरकारने नवीन आर्थिक नियमांना मंजुरी दिली आहे.'",
    statusText: {
      pending: "प्रतीक्षा करत आहे...",
      transcribing: "१. ऑडिओचे मजकुरात रूपांतर चालू आहे...",
      extracting: "२. मुख्य दावे आणि विधाने शोधले जात आहेत...",
      retrieving: "३. पुराव्यांचे शोध घेणे चालू आहे...",
      verifying: "४. तथ्यांची पडताळणी सुरू आहे...",
      completed: "पडताळणी यशस्वीरित्या पूर्ण झाली!",
      failed: "पडताळणी अयशस्वी झाली."
    }
  },
  Hindi: {
    title: "तथ्य सत्यापन मंच",
    subtitle: "एजेंटिक एआई द्वारा संचालित समाचार एवं तथ्य जांच",
    inputLabelMic: "माइक द्वारा बोलें (ध्वनि रिकॉर्डिंग शुरू करने के लिए नीचे माइक पर क्लिक करें)",
    inputLabelText: "या सीधे यहां समाचार/पाठ पेस्ट करें",
    languageLabel: "चयनित भाषा",
    verifyBtn: "तथ्य सत्यापित करें",
    verifyingBtn: "सत्यापन किया जा रहा है...",
    statusTitle: "सत्यापन टाइमलाइन",
    transcriptionTitle: "ऑडियो भाषण (पाठ)",
    claimsTitle: "खोजे गए और सत्यापित दावे",
    evidenceTitle: "साक्ष्य और संदर्भ स्रोत",
    historyTitle: "हालिया सत्यापन",
    explanationTitle: "विस्तृत विवरण",
    noClaims: "तथ्य खोजे जा रहे हैं...",
    textPlaceholder: "उदा. 'भारत में सोने के आयात पर प्रतिबंध लगा दिया गया है और सरकार ने नए आर्थिक नियमों को मंजूरी दी है।'",
    statusText: {
      pending: "प्रकीक्षा की जा रही है...",
      transcribing: "1. ऑडियो का पाठ में रूपांतरण जारी है...",
      extracting: "2. मुख्य दावे और तथ्य खोजे जा रहे हैं...",
      retrieving: "3. साक्ष्यों की खोज की जा रही है...",
      verifying: "4. तथ्यों का सत्यापन जारी है...",
      completed: "सत्यापन सफलतापूर्वक पूरा हुआ!",
      failed: "सत्यापन विफल रहा।"
    }
  },
  English: {
    title: "Claim Checker",
    subtitle: "Agentic AI-Powered Fact-Checking Platform",
    inputLabelMic: "Record Speech via Microphone (Click mic below to start/stop)",
    inputLabelText: "Or paste news text directly here",
    languageLabel: "Target Language",
    verifyBtn: "Verify Statements",
    verifyingBtn: "Verifying...",
    statusTitle: "Verification Timeline",
    transcriptionTitle: "Audio Speech Transcription",
    claimsTitle: "Extracted & Verified Claims",
    evidenceTitle: "Evidence & Reference Sources",
    historyTitle: "Recent Verifications",
    explanationTitle: "Detailed Explanation",
    noClaims: "Extracting factual claims...",
    textPlaceholder: "e.g., 'Gold imports have been banned in India, and the government has approved new financial policies.'",
    statusText: {
      pending: "Waiting to start...",
      transcribing: "1. Transcribing audio speech to text...",
      extracting: "2. Extracting core factual assertions...",
      retrieving: "3. Querying fact databases & web search...",
      verifying: "4. Cross-referencing evidence and rating...",
      completed: "Verification completed successfully!",
      failed: "Verification failed."
    }
  }
};

function App() {
  const [inputText, setInputText] = useState("");
  const [language, setLanguage] = useState("auto");
  
  const [isRecording, setIsRecording] = useState(false);
  const [mediaRecorder, setMediaRecorder] = useState(null);
  const [audioBlob, setAudioBlob] = useState(null);
  const [recordingTime, setRecordingTime] = useState(0);
  
  const [loading, setLoading] = useState(false);
  const [currentSessionId, setCurrentSessionId] = useState(null);
  const [sessionStatus, setSessionStatus] = useState("idle");
  const [sessionData, setSessionData] = useState(null);
  const [selectedClaimId, setSelectedClaimId] = useState(null);
  const [history, setHistory] = useState([]);
  
  const pollTimer = useRef(null);
  const langUI = LOCALIZATION.English;

  // Recording Timer Effect
  useEffect(() => {
    let timer;
    if (isRecording) {
      timer = setInterval(() => {
        setRecordingTime(prev => prev + 1);
      }, 1000);
    } else {
      clearInterval(timer);
    }
    return () => clearInterval(timer);
  }, [isRecording]);

  const startRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const chunks = [];
      const recorder = new MediaRecorder(stream);
      
      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) chunks.push(e.data);
      };
      
      recorder.onstop = () => {
        const blob = new Blob(chunks, { type: 'audio/wav' });
        setAudioBlob(blob);
        stream.getTracks().forEach(track => track.stop());
      };
      
      setMediaRecorder(recorder);
      recorder.start();
      setIsRecording(true);
      setRecordingTime(0);
      setAudioBlob(null);
      setInputText("");
    } catch (err) {
      console.error("Error accessing mic", err);
      alert("Could not access microphone. Please check permissions.");
    }
  };

  const stopRecording = () => {
    if (mediaRecorder && isRecording) {
      mediaRecorder.stop();
      setIsRecording(false);
    }
  };

  const formatTime = (secs) => {
    const m = Math.floor(secs / 60).toString().padStart(2, '0');
    const s = (secs % 60).toString().padStart(2, '0');
    return `${m}:${s}`;
  };

  // Fetch histories on mount
  useEffect(() => {
    fetchHistory();
    return () => stopPolling();
  }, []);

  const fetchHistory = async () => {
    try {
      const response = await fetch(`${API_BASE}/history`);
      if (response.ok) {
        const data = await response.json();
        setHistory(data);
      }
    } catch (e) {
      console.error("Error fetching history", e);
    }
  };

  const startPolling = (sessionId) => {
    stopPolling();
    pollTimer.current = setInterval(() => pollStatus(sessionId), 2000);
  };

  const stopPolling = () => {
    if (pollTimer.current) {
      clearInterval(pollTimer.current);
      pollTimer.current = null;
    }
  };

  const pollStatus = async (sessionId) => {
    try {
      const response = await fetch(`${API_BASE}/api/status/${sessionId}`);
      if (response.ok) {
        const data = await response.json();
        setSessionStatus(data.status);
        setSessionData(data);
        
        if (data.status === "completed" || data.status === "failed") {
          stopPolling();
          setLoading(false);
          fetchHistory();
          if (data.status === "completed") {
            setInputText("");
            setAudioBlob(null);
          }
        }
      } else {
        stopPolling();
        setLoading(false);
      }
    } catch (e) {
      console.error("Polling error", e);
      stopPolling();
      setLoading(false);
    }
  };

  const handleVerify = async (e) => {
    e.preventDefault();
    if (!audioBlob && !inputText) return;
    
    setLoading(true);
    setSessionStatus("pending");
    setSessionData(null);
    setSelectedClaimId(null);
    
    try {
      let response;
      if (audioBlob) {
        const formData = new FormData();
        formData.append("file", audioBlob, "recording.wav");
        formData.append("language", language);
        
        response = await fetch(`${API_BASE}/api/verify-audio`, {
          method: 'POST',
          body: formData
        });
      } else {
        response = await fetch(`${API_BASE}/api/verify`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            input_text: inputText,
            language: language
          })
        });
      }
      
      if (response.ok) {
        const data = await response.json();
        setCurrentSessionId(data.session_id);
        startPolling(data.session_id);
      } else {
        setLoading(false);
        setSessionStatus("failed");
      }
    } catch (err) {
      console.error(err);
      setLoading(false);
      setSessionStatus("failed");
    }
  };

  const selectHistoryItem = async (sessionId) => {
    stopPolling();
    setLoading(false);
    setCurrentSessionId(sessionId);
    try {
      const response = await fetch(`${API_BASE}/api/status/${sessionId}`);
      if (response.ok) {
        const data = await response.json();
        setSessionStatus(data.status);
        setSessionData(data);
        setSelectedClaimId(data.claims?.length > 0 ? data.claims[0].id : null);
      }
    } catch (e) {
      console.error("Error loading session history item", e);
    }
  };

  const formatVeracityLabel = (label) => {
    switch (label.toLowerCase()) {
      case 'true': return language === 'Marathi' ? '✓ सत्य (True)' : (language === 'Hindi' ? '✓ सत्य (True)' : '✓ True');
      case 'false': return language === 'Marathi' ? '✗ असत्य (False)' : (language === 'Hindi' ? '✗ असत्य (False)' : '✗ False');
      case 'misleading': return language === 'Marathi' ? '⚠ दिशाभूल करणारे (Misleading)' : (language === 'Hindi' ? '⚠ भ्रामक (Misleading)' : '⚠ Misleading');
      case 'partly true': return language === 'Marathi' ? '✦ अंशतः सत्य (Partly True)' : (language === 'Hindi' ? '✦ आंशिक सत्य (Partly True)' : '✦ Partly True');
      default: return language === 'Marathi' ? '• अनिर्णित (Inconclusive)' : (language === 'Hindi' ? '• अनिर्णायक (Inconclusive)' : '• Inconclusive');
    }
  };

  const getTimelineSteps = () => {
    return [
      { key: 'transcribing', label: 'Transcription' },
      { key: 'extracting', label: 'Claim Extraction' },
      { key: 'retrieving', label: 'Evidence Gathering' },
      { key: 'verifying', label: 'Fact Verification' }
    ];
  };

  const isStepDoneOrActive = (stepKey) => {
    const order = ['pending', 'transcribing', 'extracting', 'retrieving', 'verifying', 'completed'];
    const currentIdx = order.indexOf(sessionStatus);
    const stepIdx = order.indexOf(stepKey);
    
    if (sessionStatus === 'failed') return { completed: false, active: false };
    if (sessionStatus === 'completed') return { completed: true, active: false };
    
    return {
      completed: currentIdx > stepIdx,
      active: currentIdx === stepIdx
    };
  };

  return (
    <div className="app-container">
      {/* Header */}
      <header className="header">
        <div className="logo-section">
          <div className="logo-icon">✓</div>
          <div className="logo-text">
            <h1>{langUI.title}</h1>
            <p>{langUI.subtitle}</p>
          </div>
        </div>
      </header>

      {/* Main Grid */}
      <div className="dashboard-grid">
        {/* Left Column: Form & Timeline */}
        <div className="display-area">
          <div className="glass-panel">
            <h3 className="panel-title">⚙ Claims Analyzer</h3>
            <form onSubmit={handleVerify}>
              <div className="form-group">
                <label className="form-label">{langUI.inputLabelMic}</label>
                <div className="mic-recorder-panel">
                  {!isRecording ? (
                    <button
                      type="button"
                      className="mic-btn"
                      onClick={startRecording}
                      disabled={loading}
                    >
                      <span className="mic-icon">🎙</span>
                      <span className="mic-text">
                        {language === 'Marathi' ? 'रेकॉर्डिंग सुरू करा' : (language === 'Hindi' ? 'रिकॉर्डिंग शुरू करें' : 'Start Recording')}
                      </span>
                    </button>
                  ) : (
                    <button
                      type="button"
                      className="mic-btn recording"
                      onClick={stopRecording}
                    >
                      <span className="mic-icon animate-pulse">🔴</span>
                      <span className="mic-text">
                        {language === 'Marathi' ? 'थांबवा' : (language === 'Hindi' ? 'रोकें' : 'Stop')} ({formatTime(recordingTime)})
                      </span>
                    </button>
                  )}
                  {audioBlob && (
                    <div className="audio-ready-tag">
                      <span>✓ {language === 'Marathi' ? 'ध्वनी मुद्रण तयार आहे!' : (language === 'Hindi' ? 'रिकॉर्डिंग तैयार है!' : 'Audio Recording Ready!')}</span>
                    </div>
                  )}
                </div>
              </div>

              <div className="form-group">
                <label className="form-label">{langUI.inputLabelText}</label>
                <textarea
                  className="textarea-input"
                  placeholder={langUI.textPlaceholder}
                  value={inputText}
                  onChange={(e) => {
                    setInputText(e.target.value);
                    if (e.target.value.trim()) {
                      setAudioBlob(null);
                    }
                  }}
                  disabled={loading}
                />
              </div>

              <button type="submit" className="submit-btn" disabled={loading || (!audioBlob && !inputText)}>
                {loading ? langUI.verifyingBtn : langUI.verifyBtn}
              </button>
            </form>

            {/* Timeline */}
            {(loading || sessionStatus !== 'idle') && (
              <div className="timeline">
                <h3 className="form-label">{langUI.statusTitle}</h3>
                
                {getTimelineSteps().map((step) => {
                  const { completed, active } = isStepDoneOrActive(step.key);
                  return (
                    <div
                      key={step.key}
                      className={`timeline-item ${completed ? 'completed' : ''} ${active ? 'active' : ''}`}
                    >
                      <div className="timeline-dot">
                        {completed ? '✓' : ''}
                      </div>
                      <div className="timeline-content">
                        <h4>{step.label}</h4>
                        {active && <p>{langUI.statusText[step.key]}</p>}
                      </div>
                    </div>
                  );
                })}
                
                {sessionStatus === 'completed' && (
                  <div className="timeline-item completed">
                    <div className="timeline-dot" style={{ backgroundColor: 'var(--accent-blue)' }}>✓</div>
                    <div className="timeline-content">
                      <h4 style={{ color: 'var(--accent-blue)' }}>Finished</h4>
                      <p>{langUI.statusText.completed}</p>
                    </div>
                  </div>
                )}

                {sessionStatus === 'failed' && (
                  <div className="timeline-item">
                    <div className="timeline-dot" style={{ backgroundColor: 'var(--color-false)', borderColor: 'var(--color-false)' }}>✗</div>
                    <div className="timeline-content">
                      <h4 style={{ color: 'var(--color-false)' }}>Error</h4>
                      <p>{langUI.statusText.failed}</p>
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>

        {/* Right Column: Results Dashboard */}
        <div className="display-area">
          {sessionStatus === 'failed' && !sessionData && (
            <div className="glass-panel">
              <h3 className="panel-title" style={{ color: 'var(--color-false)' }}>❌ Verification Failed</h3>
              <div className="error-box">
                Failed to initiate verification session. Please check your connection to the backend server and ensure all services are running.
              </div>
            </div>
          )}

          {sessionData ? (
            <>
              {/* Transcription / Error */}
              {(sessionData.transcription || sessionData.error_message || sessionStatus === 'failed') && (
                <div className="glass-panel">
                  <h3 className="panel-title" style={{ color: (sessionData.error_message || sessionStatus === 'failed') ? 'var(--color-false)' : 'inherit' }}>
                    {sessionData.error_message || sessionStatus === 'failed' ? '❌ Verification Error' : `💬 ${langUI.transcriptionTitle}`}
                  </h3>
                  <div className={sessionData.error_message || sessionStatus === 'failed' ? "error-box" : "transcription-box"}>
                    {sessionData.error_message || sessionData.transcription || (sessionStatus === 'failed' ? "An unknown error occurred during verification." : "")}
                  </div>
                </div>
              )}

              {/* Claims Analysis */}
              {sessionStatus !== 'failed' && (
                <div className="glass-panel">
                  <h3 className="panel-title">🎯 {langUI.claimsTitle}</h3>
                  <div className="claims-container">
                    {sessionData.claims && sessionData.claims.length > 0 ? (
                      sessionData.claims.map((claim) => (
                        <div
                          key={claim.id}
                          className={`claim-card ${selectedClaimId === claim.id ? 'selected' : ''}`}
                          onClick={() => setSelectedClaimId(claim.id)}
                        >
                          <div className="claim-header">
                            <span className="speaker-tag">{claim.speaker}</span>
                            <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                              {claim.confidence_score > 0 && (
                                <span className="confidence-badge">
                                  {claim.confidence_score}% {language === 'Marathi' ? 'विश्वासार्हता' : (language === 'Hindi' ? 'विश्वास' : 'Confidence')}
                                </span>
                              )}
                              <span className={`veracity-badge ${claim.veracity.toLowerCase().replace(' ', '_')}`}>
                                {formatVeracityLabel(claim.veracity)}
                              </span>
                            </div>
                          </div>
                          <p className="claim-statement">"{claim.claim_text}"</p>
                          {claim.confidence_score > 0 && (
                            <div className="confidence-bar-container">
                              <div 
                                className={`confidence-bar ${claim.veracity.toLowerCase().replace(' ', '_')}`}
                                style={{ width: `${claim.confidence_score}%` }}
                              />
                            </div>
                          )}
                          
                          {/* Expanded details for selected claim */}
                          {selectedClaimId === claim.id && (
                            <div className="claim-details">
                              <div className="explanation-section">
                                <h5>{langUI.explanationTitle}</h5>
                                <p className="explanation-text">{claim.explanation}</p>
                              </div>

                              {claim.evidence_sources && claim.evidence_sources.length > 0 && (
                                <div className="evidence-section">
                                  <h5>{langUI.evidenceTitle}</h5>
                                  <div className="evidence-grid">
                                    {claim.evidence_sources.map((src, sIdx) => (
                                      <div key={sIdx} className="evidence-card">
                                        <span className="evidence-source-tag">{src.source_name}</span>
                                        <a href={src.url} target="_blank" rel="noopener noreferrer" style={{ display: 'inline-flex', alignItems: 'center', gap: '4px', fontWeight: '600' }}>
                                          🔗 {src.title}
                                        </a>
                                        <p style={{ color: 'var(--text-secondary)', fontSize: '0.75rem' }}>
                                          {src.snippet}
                                        </p>
                                      </div>
                                    ))}
                                  </div>
                                </div>
                              )}
                            </div>
                          )}
                        </div>
                      ))
                    ) : (
                      <div style={{ textAlign: 'center', color: 'var(--text-secondary)', padding: '2rem' }}>
                        {sessionStatus === 'completed' 
                          ? (language === 'Marathi' ? 'या भाषणात पडताळणी करण्यासारखे दावे आढळले नाहीत.' : (language === 'Hindi' ? 'इस भाषण में सत्यापित करने योग्य दावे नहीं मिले।' : 'No verifiable claims detected in this speech.')) 
                          : langUI.noClaims}
                      </div>
                    )}
                  </div>
                </div>
              )}
            </>
          ) : (
            <div className="glass-panel" style={{ height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', minHeight: '300px' }}>
              <div style={{ textAlign: 'center', color: 'var(--text-secondary)' }}>
                <h2>Political Claims Analysis Board</h2>
                <p style={{ marginTop: '8px' }}>Submit a URL or text to run fact-checking agents on political claims.</p>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default App;
