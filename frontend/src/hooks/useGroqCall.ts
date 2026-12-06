import { useCallback, useEffect, useRef, useState } from "react";

interface TranscriptEntry {
  id: string;
  speaker: "user" | "ai";
  text: string;
  timestamp: number;
}

interface CallMetrics {
  conversationTurns: number;
  duration: number;
  customerName: string | null;
  policyNumber: string | null;
  verified: boolean;
}

export function useGroqCall() {
  const [callState, setCallState] = useState<"idle" | "connecting" | "live" | "ended" | "error">("idle");
  const [transcript, setTranscript] = useState<TranscriptEntry[]>([]);
  const [lastError, setLastError] = useState<string | "">("");
  const [isListening, setIsListening] = useState(false);
  const [customerVerified, setCustomerVerified] = useState(false);
  const [recentActions, setRecentActions] = useState<any[]>([]);
  const [metrics, setMetrics] = useState<CallMetrics>({
    conversationTurns: 0,
    duration: 0,
    customerName: null,
    policyNumber: null,
    verified: false,
  });
  
  const wsRef = useRef<WebSocket | null>(null);
  const recognitionRef = useRef<any>(null);
  const synthRef = useRef<SpeechSynthesisUtterance | null>(null);
  const micStreamRef = useRef<MediaStream | null>(null);
  const callStartRef = useRef<number>(0);
  const metricsTimerRef = useRef<ReturnType<typeof setInterval> | null>(null);

  // Define logger early so it's available for other callbacks
  const logger = useCallback((msg: string) => {
    console.log(`[${new Date().toLocaleTimeString()}] ${msg}`);
  }, []);

  // Initialize speech recognition
  useEffect(() => {
    const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SpeechRecognition) {
      setLastError("Speech Recognition not supported. Use Chrome/Edge.");
      return;
    }
    recognitionRef.current = new SpeechRecognition();
    recognitionRef.current.continuous = true;
    recognitionRef.current.interimResults = false;
    recognitionRef.current.lang = "en-IN";
  }, []);

  // Update duration timer
  useEffect(() => {
    if (callState === "live") {
      metricsTimerRef.current = setInterval(() => {
        setMetrics((prev) => ({
          ...prev,
          duration: Math.floor((Date.now() - callStartRef.current) / 1000),
        }));
      }, 1000);
    }
    return () => {
      if (metricsTimerRef.current) clearInterval(metricsTimerRef.current);
    };
  }, [callState]);

  // Define speak callback early
  const speak = useCallback((text: string, lang: string = "en-IN") => {
    if (!window.speechSynthesis) return;
    
    // Cancel any existing speech
    window.speechSynthesis.cancel();
    
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = lang;
    utterance.rate = 0.9;
    utterance.pitch = 1.0;
    
    window.speechSynthesis.speak(utterance);
  }, []);

  // Define startListening early so it can be called from dependencies
  const startListening = useCallback(() => {
    if (!recognitionRef.current) return;
    
    recognitionRef.current.onresult = (e: any) => {
      let finalTranscript = "";
      for (let i = e.resultIndex; i < e.results.length; i++) {
        const transcript = e.results[i][0].transcript;
        if (e.results[i].isFinal) {
          finalTranscript += transcript + " ";
        }
      }
      
      if (finalTranscript.trim() && wsRef.current?.readyState === WebSocket.OPEN) {
        // Send user text to backend
        wsRef.current.send(
          JSON.stringify({
            type: "user_text",
            text: finalTranscript.trim(),
          })
        );
      }
    };

    recognitionRef.current.onerror = (e: any) => {
      if (e.error !== "no-speech" && e.error !== "network") {
        logger(`⚠️ Listening error: ${e.error}`);
      }
      // Auto-restart listening on error
      setTimeout(() => startListening(), 500);
    };

    recognitionRef.current.onend = () => {
      // Restart listening if call is still active
      if (callState === "live") {
        setTimeout(() => startListening(), 100);
      }
    };

    try {
      recognitionRef.current.start();
      setIsListening(true);
      logger("🎤 Listening...");
    } catch (err) {
      // Already started
    }
  }, [callState, logger]);

  const stopListening = useCallback(() => {
    if (recognitionRef.current) {
      try {
        recognitionRef.current.stop();
      } catch (err) {
        // Already stopped
      }
      setIsListening(false);
    }
  }, []);

  const handleWebSocketMessage = useCallback((msg: any) => {
    const msgType = msg.type;

    if (msgType === "transcript_line") {
      // Add message to transcript UI
      const entry: TranscriptEntry = {
        id: `msg-${Date.now()}-${Math.random()}`,
        speaker: msg.speaker,
        text: msg.text,
        timestamp: Date.now(),
      };
      setTranscript((prev) => [...prev, entry]);
      
      if (msg.speaker === "user") {
        setMetrics((prev) => ({ ...prev, conversationTurns: prev.conversationTurns + 1 }));
      }

    } else if (msgType === "ai_speak") {
      // AI wants to speak this text - use browser TTS
      speak(msg.text, msg.language || "hi-IN");
      
      // Also add to transcript if not already there
      const existingMsg = transcript.find((t) => t.text === msg.text && t.speaker === "ai");
      if (!existingMsg) {
        const entry: TranscriptEntry = {
          id: `msg-${Date.now()}`,
          speaker: "ai",
          text: msg.text,
          timestamp: Date.now(),
        };
        setTranscript((prev) => [...prev, entry]);
      }

    } else if (msgType === "customer_verified") {
      // Backend verified the customer
      setCustomerVerified(true);
      setMetrics((prev) => ({
        ...prev,
        verified: true,
        customerName: msg.customer_name,
        policyNumber: msg.policy_number,
      }));
      logger(`✓ Customer verified: ${msg.customer_name} (${msg.policy_number})`);

    } else if (msgType === "action") {
      // Backend triggered an action (claim registration, surveyor booking, etc)
      logger(`📋 Action: ${msg.action_type}`);
      setRecentActions(prev => [...prev, msg]);
      if (msg.action_type === "claim_registered") {
        logger(`✓ Claim registered: ${msg.claim_id}`);
      } else if (msg.action_type === "surveyor_booking") {
        logger(`✓ Surveyor booking initiated`);
      }

    } else if (msgType === "error") {
      setLastError(msg.message);
      logger(`❌ ${msg.message}`);

    } else if (msgType === "timeout") {
      logger("⏱️ " + msg.message);
      setCallState("ended");

    } else if (msgType === "call_ended") {
      setCallState("ended");
      logger("📞 Call ended");
    }
  }, [transcript, speak, logger]);

  const startCall = useCallback(async () => {
    setCallState("connecting");
    setTranscript([]);
    setLastError("");
    setCustomerVerified(false);
    callStartRef.current = Date.now();
    
    try {
      // Request microphone
      const stream = await navigator.mediaDevices.getUserMedia({ 
        audio: { 
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        } 
      });
      micStreamRef.current = stream;

      // Connect WebSocket
      const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
      const wsUrl = `${protocol}//${window.location.host}/ws/call`;
      wsRef.current = new WebSocket(wsUrl);

      wsRef.current.onopen = () => {
        setCallState("live");
        logger("✅ Connected to AI assistant");
        // Start listening for user input after a brief delay
        // (AI will speak first)
        setTimeout(() => {
          startListening();
        }, 2000);
      };

      wsRef.current.onmessage = (e) => {
        const msg = JSON.parse(e.data);
        handleWebSocketMessage(msg);
      };

      wsRef.current.onerror = (e) => {
        logger(`❌ WebSocket error`);
        setLastError(`Connection error`);
        setCallState("error");
      };

      wsRef.current.onclose = () => {
        setCallState("ended");
        setIsListening(false);
        stopListening();
      };

    } catch (err) {
      setLastError(String(err));
      setCallState("error");
    }
  }, [logger, startListening, stopListening, handleWebSocketMessage]);

  const endCall = useCallback(() => {
    stopListening();
    
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: "end_call" }));
      wsRef.current.close();
      wsRef.current = null;
    }
    
    if (micStreamRef.current) {
      micStreamRef.current.getTracks().forEach((track) => track.stop());
      micStreamRef.current = null;
    }
    
    window.speechSynthesis.cancel();
    setCallState("ended");
  }, [stopListening]);

  return {
    callState,
    transcript,
    lastError,
    isListening,
    customerVerified,
    metrics,
    recentActions,
    startCall,
    endCall,
    speak,
  };
}
