import React, { useEffect, useRef, useState } from "react";
import { Mic, MicOff, Phone, PhoneOff, Volume2, AlertCircle, CheckCircle2, Zap, CalendarDays, FileText } from "lucide-react";
import { useGroqCall } from "../hooks/useGroqCall";

interface TimelineAction {
  id: string;
  type: "verification" | "claim" | "surveyor" | "action";
  title: string;
  timestamp: number;
  details?: string;
}

export function GroqCallScreen() {
  const {
    callState,
    transcript,
    lastError,
    isListening,
    customerVerified,
    metrics,
    recentActions,
    startCall,
    endCall,
  } = useGroqCall();

  const [actions, setActions] = useState<TimelineAction[]>([]);
  const transcriptEndRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    transcriptEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [transcript]);

  // Track verification status and add to timeline
  useEffect(() => {
    if (customerVerified && metrics.policyNumber) {
      const existingVerification = actions.find(a => a.type === "verification");
      if (!existingVerification) {
        setActions(prev => [...prev, {
          id: `verify-${Date.now()}`,
          type: "verification",
          title: `Customer Verified`,
          timestamp: Date.now(),
          details: `${metrics.customerName} (${metrics.policyNumber})`
        }]);
      }
    }
  }, [customerVerified, metrics.policyNumber, metrics.customerName, actions]);

  // Track actions from backend
  useEffect(() => {
    if (recentActions.length > 0) {
      const lastAction = recentActions[recentActions.length - 1];
      if (lastAction.action_type === "claim_registered") {
        setActions(prev => [...prev, {
          id: lastAction.claim_id,
          type: "claim",
          title: `Claim Registered`,
          timestamp: Date.now(),
          details: `Claim ID: ${lastAction.claim_id}`
        }]);
      } else if (lastAction.action_type === "surveyor_booking") {
        setActions(prev => [...prev, {
          id: lastAction.booking_id,
          type: "surveyor",
          title: `Surveyor Scheduled`,
          timestamp: Date.now(),
          details: `Booking ID: ${lastAction.booking_id}`
        }]);
      }
    }
  }, [recentActions]);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="rounded-2xl border border-slate-800 bg-gradient-to-r from-slate-900 to-slate-800/50 p-6 backdrop-blur">
        <div className="flex items-start justify-between">
          <div>
            <h1 className="text-3xl font-black text-white mb-2">
              🎤 AI Insurance Assistant
            </h1>
            <p className="text-slate-400 text-sm">
              Groq Whisper (STT) + Llama 3.1 (LLM) + Web Speech API (TTS) · 100% Free · Hindi/English
            </p>
          </div>
          <div className={`text-sm font-bold px-4 py-2 rounded-full border ${
            callState === "live" 
              ? "bg-emerald-500/20 border-emerald-500 text-emerald-300 animate-pulse" 
              : "bg-slate-700 border-slate-600 text-slate-400"
          }`}>
            {callState === "live" && "🔴 LIVE"}
            {callState === "connecting" && "⏳ CONNECTING"}
            {callState === "idle" && "⏸️ READY"}
            {callState === "ended" && "⏹️ ENDED"}
            {callState === "error" && "❌ ERROR"}
          </div>
        </div>
      </div>

      {/* Error banner */}
      {lastError && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-200 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          {lastError}
        </div>
      )}

      {/* Main layout with 3 sections */}
      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">

        {/* ============ COLUMN 1: CALL CONTROLS & METRICS ============ */}
        <div className="space-y-4">
          
          {/* Call Status Card */}
          <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 backdrop-blur">
            <div className="text-xs font-bold uppercase tracking-wider text-slate-300 mb-4">Call Status</div>
            
            {/* Duration */}
            <div className="mb-4">
              <div className="text-[11px] text-slate-500 mb-1">Duration</div>
              <div className="text-2xl font-mono font-bold text-emerald-300">
                {String(Math.floor(metrics.duration / 60)).padStart(2, '0')}:
                {String(metrics.duration % 60).padStart(2, '0')}
              </div>
            </div>

            {/* Conversation Turns */}
            <div className="mb-4 pb-4 border-b border-slate-700">
              <div className="text-[11px] text-slate-500 mb-1">Conversation Turns</div>
              <div className="text-xl font-bold text-indigo-300">{metrics.conversationTurns}</div>
            </div>

            {/* Customer Info */}
            {customerVerified && (
              <div className="rounded-lg bg-emerald-500/10 border border-emerald-500/30 px-3 py-2 mb-4">
                <div className="text-[11px] text-emerald-400 font-semibold flex items-center gap-1 mb-1">
                  <CheckCircle2 className="w-3 h-3" /> VERIFIED
                </div>
                {metrics.customerName && (
                  <div className="text-xs text-emerald-300 font-semibold">{metrics.customerName}</div>
                )}
                {metrics.policyNumber && (
                  <div className="text-xs text-emerald-300/70">{metrics.policyNumber}</div>
                )}
              </div>
            )}

            {/* Mic Status */}
            <div className={`rounded-lg border p-3 flex items-center gap-2 text-xs font-semibold ${
              isListening 
                ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-300 animate-pulse" 
                : "border-slate-700 bg-slate-800/50 text-slate-400"
            }`}>
              {isListening ? (
                <>
                  <Mic className="w-4 h-4 animate-bounce" /> Listening…
                </>
              ) : (
                <>
                  <MicOff className="w-4 h-4" /> Mic Off
                </>
              )}
            </div>
          </div>

          {/* Start/End Call Button */}
          <div>
            {callState === "idle" || callState === "ended" ? (
              <button
                onClick={() => void startCall()}
                className="w-full py-4 px-6 rounded-xl bg-gradient-to-r from-emerald-600 to-emerald-500 hover:from-emerald-500 hover:to-emerald-400 text-white font-bold text-lg flex items-center justify-center gap-3 shadow-lg shadow-emerald-900/40 transition active:scale-95"
              >
                <Phone className="w-6 h-6" />
                {callState === "ended" ? "New Call" : "Start Live Call"}
              </button>
            ) : (
              <button
                onClick={() => void endCall()}
                className="w-full py-4 px-6 rounded-xl bg-gradient-to-r from-rose-600 to-rose-500 hover:from-rose-500 hover:to-rose-400 text-white font-bold text-lg flex items-center justify-center gap-3 shadow-lg shadow-rose-900/40 transition active:scale-95"
              >
                <PhoneOff className="w-6 h-6" />
                End Call
              </button>
            )}
          </div>

          {/* Tech Info */}
          <div className="rounded-xl bg-slate-950/50 border border-slate-800 p-4 space-y-2 text-xs">
            <div className="text-slate-400 font-semibold mb-2">🛠️ Technology</div>
            <div><span className="text-slate-500">STT:</span> <span className="text-sky-300 font-semibold">Groq Whisper</span></div>
            <div><span className="text-slate-500">LLM:</span> <span className="text-indigo-300 font-semibold">Llama 3.1 8B</span></div>
            <div><span className="text-slate-500">TTS:</span> <span className="text-emerald-300 font-semibold">Web Speech API</span></div>
            <div><span className="text-slate-500">Cost:</span> <span className="text-emerald-400 font-bold">$0/month ✅</span></div>
          </div>
        </div>

        {/* ============ COLUMN 2 & 3: CONVERSATION TRANSCRIPT ============ */}
        <div className="lg:col-span-2 rounded-2xl border border-slate-800 bg-slate-900/70 flex flex-col backdrop-blur" style={{ minHeight: 600 }}>
          
          {/* Header */}
          <div className="px-6 py-4 border-b border-slate-800 flex items-center justify-between bg-slate-900/50">
            <div>
              <span className="text-sm font-bold uppercase tracking-wider text-slate-200">
                💬 Live Conversation
              </span>
              <p className="text-xs text-slate-500 mt-1">
                {callState === "live" ? "🎤 AI is listening to you..." : ""}
                {callState === "idle" && "Start a call to begin"}
                {callState === "connecting" && "Connecting to AI..."}
                {callState === "ended" && "Call ended"}
              </p>
            </div>
            <span className="text-xs text-slate-500 font-mono bg-slate-800/50 px-2 py-1 rounded">
              {transcript.length} messages
            </span>
          </div>

          {/* Transcript Area */}
          <div className="flex-1 overflow-y-auto p-6 space-y-4">
            {transcript.length === 0 ? (
              <div className="h-full flex flex-col items-center justify-center text-center gap-4">
                <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-indigo-600/30 to-emerald-600/30 flex items-center justify-center">
                  <Volume2 className="w-8 h-8 text-indigo-400 animate-pulse" />
                </div>
                <div>
                  <div className="text-sm text-slate-300 font-semibold">
                    {callState === "idle" 
                      ? "🎙️ Click Start to Begin" 
                      : callState === "connecting"
                      ? "⏳ Connecting to AI Assistant..."
                      : ""}
                  </div>
                  <div className="text-xs text-slate-500 mt-2 max-w-xs">
                    Speak naturally in English, Hindi, Gujarati, Marathi, or Hinglish. The AI will understand and respond.
                  </div>
                </div>
              </div>
            ) : (
              <>
                {transcript.map((entry) => (
                  <div 
                    key={entry.id} 
                    className={`flex flex-col ${entry.speaker === "user" ? "items-end" : "items-start"}`}
                  >
                    <div className="text-[11px] text-slate-500 mb-1 font-semibold uppercase">
                      {entry.speaker === "user" ? "👤 You" : "🤖 Saathi AI"}
                    </div>
                    <div className={`max-w-[85%] rounded-2xl px-4 py-3 leading-relaxed text-sm backdrop-blur ${
                      entry.speaker === "user"
                        ? "bg-indigo-600/90 text-white rounded-tr-sm shadow-lg shadow-indigo-900/40"
                        : "bg-slate-800/90 text-slate-100 border border-slate-700/50 rounded-tl-sm shadow-lg shadow-slate-900/40"
                    }`}>
                      {entry.text}
                    </div>
                    <div className="text-[10px] text-slate-600 mt-1 font-mono">
                      {new Date(entry.timestamp).toLocaleTimeString()}
                    </div>
                  </div>
                ))}
                <div ref={transcriptEndRef} />
              </>
            )}
          </div>

          {/* Typing Indicator */}
          {isListening && (
            <div className="px-6 py-3 border-t border-slate-800 bg-slate-900/50 text-xs text-slate-400 flex items-center gap-2">
              <div className="flex gap-1">
                <div className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-bounce" style={{ animationDelay: "0ms" }} />
                <div className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-bounce" style={{ animationDelay: "100ms" }} />
                <div className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-bounce" style={{ animationDelay: "200ms" }} />
              </div>
              Saathi is listening...
            </div>
          )}
        </div>
      </div>

      {/* ============ ACTION TIMELINE ============ */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6 backdrop-blur">
        <div className="flex items-center gap-2 mb-4">
          <Zap className="w-5 h-5 text-amber-400" />
          <span className="text-sm font-bold uppercase tracking-wider text-slate-200">
            Agent Action Timeline
          </span>
        </div>
        
        {actions.length === 0 ? (
          <div className="text-xs text-slate-500 py-4">
            Actions will appear as the call progresses...
          </div>
        ) : (
          <div className="space-y-3">
            {actions.map((action, idx) => (
              <div key={action.id} className="flex gap-3">
                <div className="flex flex-col items-center">
                  <div className={`w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold ${
                    action.type === "verification" ? "bg-emerald-500/20 border border-emerald-500 text-emerald-300" :
                    action.type === "claim" ? "bg-sky-500/20 border border-sky-500 text-sky-300" :
                    action.type === "surveyor" ? "bg-purple-500/20 border border-purple-500 text-purple-300" :
                    "bg-indigo-500/20 border border-indigo-500 text-indigo-300"
                  }`}>
                    {action.type === "verification" && <CheckCircle2 className="w-4 h-4" />}
                    {action.type === "claim" && <FileText className="w-4 h-4" />}
                    {action.type === "surveyor" && <CalendarDays className="w-4 h-4" />}
                    {action.type === "action" && <Zap className="w-4 h-4" />}
                  </div>
                  {idx < actions.length - 1 && (
                    <div className="w-0.5 h-6 bg-slate-700 mt-2"></div>
                  )}
                </div>
                <div className="pt-1">
                  <div className="text-xs font-semibold text-slate-200">{action.title}</div>
                  {action.details && (
                    <div className="text-xs text-slate-400 mt-1">{action.details}</div>
                  )}
                  <div className="text-[10px] text-slate-600 mt-1 font-mono">
                    {new Date(action.timestamp).toLocaleTimeString()}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Footer - Instructions */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6 backdrop-blur">
        <div className="text-xs font-bold uppercase tracking-wider text-slate-300 mb-3">📋 How to Use</div>
        <div className="grid grid-cols-1 md:grid-cols-4 gap-3 text-xs">
          <div className="flex gap-2">
            <span className="text-lg">1️⃣</span>
            <div>
              <div className="text-slate-200 font-semibold">Start Call</div>
              <div className="text-slate-400">Click the green button</div>
            </div>
          </div>
          <div className="flex gap-2">
            <span className="text-lg">2️⃣</span>
            <div>
              <div className="text-slate-200 font-semibold">AI Greets You</div>
              <div className="text-slate-400">AI speaks first in Hindi</div>
            </div>
          </div>
          <div className="flex gap-2">
            <span className="text-lg">3️⃣</span>
            <div>
              <div className="text-slate-200 font-semibold">You Speak</div>
              <div className="text-slate-400">Say your name & policy</div>
            </div>
          </div>
          <div className="flex gap-2">
            <span className="text-lg">4️⃣</span>
            <div>
              <div className="text-slate-200 font-semibold">Natural Chat</div>
              <div className="text-slate-400">Ask about claims, policies</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
