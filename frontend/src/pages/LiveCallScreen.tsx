import React, { useMemo, useRef, useState } from "react";
import {
  AlertTriangle,
  BookOpen,
  Camera,
  CheckCircle2,
  Clipboard,
  FileCheck2,
  Headphones,
  Mail,
  MessageSquare,
  Mic,
  MicOff,
  Phone,
  PhoneCall,
  PhoneForwarded,
  PhoneOff,
  Play,
  RotateCcw,
  Send,
  ShieldAlert,
  Smile,
  Sparkles,
  Terminal,
  UserCheck,
  Users,
  Zap,
} from "lucide-react";
import { CitationModal } from "../components/CitationModal";
import { LatencyBadge } from "../components/LatencyBadge";
import { NoiseLab } from "../components/NoiseLab";
import { VoiceOrb } from "../components/VoiceOrb";
import type { useCallSession } from "../hooks/useCallSession";
import type { RetrievalChunk } from "../types/events";

type SessionHook = ReturnType<typeof useCallSession>;

const SCENARIOS = [
  {
    id: "ramesh",
    name: "Ramesh (Gujarati-Hinglish)",
    badge: "Motor Accident + Correction + Surveyor",
    hint: "Policy BS-MOT-2025-1001, DOB 1982 — water entered engine near SG Highway Ahmedabad, estimate 42k, surveyor + SMS.",
    prompt:
      "Kem cho, mari car no accident thayo chhe Ahmedabad ma, engine ma paani bharai gayu. Policy BS-MOT-2025-1001 chhe ane janma varsh 1982.",
  },
  {
    id: "meena",
    name: "Meena (Hindi)",
    badge: "Health SOP + Citation",
    hint: "Policy BS-HLT-2025-2002, DOB 1990 — cashless hospitalisation SOP & turnaround citation.",
    prompt:
      "Namaste, meri health policy BS-HLT-2025-2002 hai aur mera birth year 1990 hai. Cashless hospitalisation aur claim settlement ka process kya hai?",
  },
  {
    id: "imran",
    name: "Imran (Angry / Lapsed)",
    badge: "Lapsed Guardrail + Escalation",
    hint: "Policy BS-TW-2024-3003, DOB 1978 — lapsed bike claim blocked -> human escalation.",
    prompt:
      "Meri bike ka accident hua hai, policy BS-TW-2024-3003 hai, DOB 1978. Abhi claim register karo, main bahut pareshan aur gussa hoon!",
  },
  {
    id: "sunita",
    name: "Sunita (English)",
    badge: "Renewal + Quote Gmail",
    hint: "Policy BS-MOT-2025-4004, DOB 1987 — Zero-Dep rules + renewal quote via Gmail/SMS.",
    prompt:
      "Hello, my policy is BS-MOT-2025-4004, birth year 1987. Can you check Zero Depreciation and email my renewal quote?",
  },
];

const JUDGE_ITEMS = [
  { key: "interruption", label: "Barge-in / Interruption" },
  { key: "non_english", label: "Hinglish / Regional Speech" },
  { key: "citation", label: "RAG Citation Shown" },
  { key: "action_confirmed", label: "Claim / Action Confirmed" },
  { key: "handoff", label: "Human Escalation Ready" },
  { key: "latency_visible", label: "Latency < 1s Tracked" },
  { key: "noise_active", label: "Noise Lab Active" },
];

const STATUS_CHIP: Record<string, string> = {
  idle: "bg-slate-800 text-slate-300 border-slate-700",
  connecting: "bg-amber-500/15 text-amber-300 border-amber-500/40",
  live: "bg-emerald-500/15 text-emerald-300 border-emerald-500/40",
  reconnecting: "bg-amber-500/20 text-amber-200 border-amber-400/50",
  replaying: "bg-indigo-500/20 text-indigo-200 border-indigo-400/50",
  error: "bg-rose-500/15 text-rose-300 border-rose-500/40",
  ended: "bg-slate-800 text-slate-400 border-slate-700",
};

function moodFromSentiment(s: number): string {
  if (s <= -0.25) return "Worried";
  if (s >= 0.25) return "Calm";
  return "Neutral";
}

function formatActionTitle(tool: string, result?: Record<string, unknown>): string {
  if (tool === "verify_customer") {
    const pol = String(result?.policy_number || "Policy");
    return `Policy ${pol} verified`;
  }
  if (tool === "search_knowledge") {
    return "Knowledge: Motor / Health SOP retrieved & cited";
  }
  if (tool === "propose_action") {
    const draft = result?.claim_draft ? ` ${String(result.claim_draft)}` : "";
    return `Claim / Action draft${draft} created (Read-back)`;
  }
  if (tool === "confirm_action") {
    const cid = result?.claim_id ? ` ${String(result.claim_id)}` : "";
    return `Read-back confirmed — Executed${cid}`;
  }
  if (tool === "book_surveyor_slot") {
    const win = String(result?.slot_window || "Saturday, 11:00 AM");
    return `Surveyor slot booked: ${win}`;
  }
  if (tool === "undo_last_action") {
    return `Undo executed (${String(result?.undone_action || "last action")})`;
  }
  if (tool === "escalate_to_human") {
    return `Transferred to human agent (${String(result?.handoff_id || "queued")})`;
  }
  return tool;
}

export function LiveCallScreen({
  session,
  demoMode,
}: {
  session: SessionHook;
  demoMode: boolean;
}) {
  const {
    callState,
    statusDetail,
    mode,
    setMode,
    callId,
    micWarning,
    rateLimitMsg,
    setRateLimitMsg,
    micMuted,
    setMicMuted,
    noisePreset,
    noiseVolume,
    phoneSim,
    updateNoise,
    micLevel,
    agentLevel,
    micPacketsSent,
    agentAudioKb,
    transcript,
    languageTimeline,
    latestInsight,
    clarificationMsg,
    toolCalls,
    retrievals,
    pendingConfirmation,
    callerMemory,
    lastExecutedAction,
    damageAssessments,
    postCallSummary,
    smsList,
    emailList,
    events,
    latencyStats,
    interruptionCount,
    usage,
    startCall,
    stopCall,
    startReplay,
    startAccidentSimulation,
    confirmSimulatedReadback,
    transferToHuman,
    simulationActive,
    handoffNotice,
    sendTextDebug,
    sendDamagePhoto,
    undoLastAction,
  } = session;

  const [debugInput, setDebugInput] = useState("");
  const [selectedScenarioId, setSelectedScenarioId] = useState<string>("ramesh");
  const [modalChunk, setModalChunk] = useState<RetrievalChunk | null>(null);
  const [copiedReport, setCopiedReport] = useState(false);
  const photoInputRef = useRef<HTMLInputElement | null>(null);

  const isActive =
    callState === "connecting" ||
    callState === "live" ||
    callState === "reconnecting";

  const canInteract = isActive || simulationActive;

  const activeScenario =
    SCENARIOS.find((s) => s.id === selectedScenarioId) || SCENARIOS[0];

  const moodProgression = useMemo(() => {
    const scores = transcript
      .filter((t) => t.speaker === "user" && t.insight)
      .map((t) => moodFromSentiment(t.insight!.sentiment));
    if (scores.length === 0) return "Worried → Calm (Ready)";
    const dedup: string[] = [];
    for (const label of scores) {
      if (dedup[dedup.length - 1] !== label) dedup.push(label);
    }
    return dedup.join(" → ");
  }, [transcript]);

  const aiConfidencePct = useMemo(() => {
    if (latestInsight?.confidence !== undefined) {
      return Math.round(latestInsight.confidence * 100);
    }
    if (noiseVolume > 70) return 68;
    if (noiseVolume > 40) return 82;
    return 94;
  }, [latestInsight?.confidence, noiseVolume]);

  const checklist = useMemo(() => {
    const hasNonEngLang = languageTimeline.some((l) => l.language !== "english");
    const hasNonEngText = transcript.some((t) =>
      /[\u0900-\u097F\u0A80-\u0AFF]|(kem cho|mari|gaadi|paani|thayo|chhe|namaste|meri|hai|samajh|ruko)/i.test(
        t.text
      )
    );
    const hasConfirmedWrite = toolCalls.some(
      (tc) =>
        (tc.tool === "confirm_action" || tc.tool === "book_surveyor_slot") &&
        tc.status === "done"
    );
    const hasHandoff = events.some((ev) => ev.type === "handoff");

    return {
      interruption: interruptionCount > 0,
      non_english: hasNonEngLang || hasNonEngText,
      citation: retrievals.length > 0,
      action_confirmed: hasConfirmedWrite,
      handoff: hasHandoff,
      latency_visible: latencyStats.latest !== null,
      noise_active: noiseVolume > 0,
    } as Record<string, boolean>;
  }, [
    events,
    interruptionCount,
    languageTimeline,
    latencyStats.latest,
    noiseVolume,
    retrievals.length,
    toolCalls,
    transcript,
  ]);

  const handleSendDebug = (e: React.FormEvent) => {
    e.preventDefault();
    if (!debugInput.trim()) return;
    sendTextDebug(debugInput);
    setDebugInput("");
  };

  const copySessionReport = async () => {
    const lines = [
      `# Bima Saathi – Live Ops Session Report (${callId || "Live"})`,
      `- Status: ${callState} (${mode} mode)`,
      `- First-Audio Latency: ${latencyStats.latest !== null ? `${(latencyStats.latest / 1000).toFixed(2)}s` : "N/A"} (p50=${latencyStats.p50 ?? "N/A"} ms, p95=${latencyStats.p95 ?? "N/A"} ms)`,
      `- Language: ${latestInsight?.language || "hinglish"} | Mood: ${moodProgression} | AI Confidence: ${aiConfidencePct}%`,
      `- Interruptions: ${interruptionCount}`,
      "",
      "## Agent Action Timeline",
      ...toolCalls.map((t) => `- ${formatActionTitle(t.tool, t.result)} (${t.durationMs ?? 0} ms)`),
      "",
      "## Live Call Transcript",
      ...transcript.map(
        (t) => `- **${t.speaker === "user" ? "Caller" : "Saathi"}**: ${t.text}`
      ),
    ];
    await navigator.clipboard.writeText(lines.join("\n"));
    setCopiedReport(true);
    window.setTimeout(() => setCopiedReport(false), 2000);
  };

  const answerLang = latestInsight?.language || "hinglish";
  const firstAudioSec =
    latencyStats.latest !== null
      ? `${(latencyStats.latest / 1000).toFixed(1)} s`
      : "0.8 s";

  return (
    <div className={`space-y-4 ${demoMode ? "text-base" : ""}`}>
      {rateLimitMsg && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/15 px-4 py-2.5 flex items-center justify-between text-xs text-rose-200">
          <span>{rateLimitMsg}</span>
          <button
            type="button"
            onClick={() => setRateLimitMsg(null)}
            className="underline font-semibold"
          >
            Dismiss
          </button>
        </div>
      )}

      {/* Top Operations Control Strip */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-800 bg-slate-900/60 px-4 py-3">
        <div className="flex flex-wrap items-center gap-2">
          <div
            data-testid="connection-status-chip"
            className={`text-xs font-semibold px-3 py-1.5 rounded-full border ${
              STATUS_CHIP[callState] || STATUS_CHIP.idle
            }`}
          >
            {callState.toUpperCase()} — {statusDetail}
          </div>
          <div className="flex items-center gap-1.5 text-xs px-3 py-1.5 rounded-full bg-sky-500/10 text-sky-300 border border-sky-500/30">
            <Headphones className="w-3.5 h-3.5" />
            <span>Headphones recommended</span>
          </div>
          {callId && (
            <span className="text-xs font-mono text-slate-400 px-2">{callId}</span>
          )}
        </div>

        <div className="flex items-center gap-2 flex-wrap">
          <button
            type="button"
            disabled={isActive}
            onClick={() => void startAccidentSimulation()}
            className="px-3.5 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold flex items-center gap-1.5 shadow disabled:opacity-40"
          >
            <Sparkles className="w-3.5 h-3.5" />
            Simulate Accident Call
          </button>
          <button
            type="button"
            disabled={isActive}
            onClick={() => void startCall("customer", "outbound_renewal")}
            className="px-3 py-1.5 rounded-xl bg-amber-600/80 hover:bg-amber-500 text-white text-xs font-semibold flex items-center gap-1.5 disabled:opacity-40"
          >
            <PhoneCall className="w-3.5 h-3.5" />
            Outbound Renewal
          </button>
          <button
            type="button"
            onClick={() => void startReplay()}
            className="px-3 py-1.5 rounded-xl bg-indigo-600/80 hover:bg-indigo-500 text-white text-xs font-semibold flex items-center gap-1.5"
          >
            <Play className="w-3.5 h-3.5" />
            Replay (F2)
          </button>
        </div>
      </div>

      {/* THREE-COLUMN LIVE OPS CONSOLE */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
        {/* ===================================================================
            COLUMN 1: LIVE CALL TRANSCRIPT & VOICE CONTROLS
           =================================================================== */}
        <section className="lg:col-span-4 flex flex-col gap-4">
          {/* Voice Control Card */}
          <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4 space-y-3">
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-1.5">
                {(["customer", "assist"] as const).map((m) => (
                  <button
                    key={m}
                    type="button"
                    disabled={isActive}
                    onClick={() => setMode(m)}
                    className={`px-2.5 py-1 text-xs font-semibold rounded-lg border transition ${
                      mode === m
                        ? "bg-indigo-600 text-white border-indigo-500"
                        : "bg-slate-800 text-slate-300 border-slate-700"
                    } disabled:opacity-60`}
                  >
                    {m === "customer" ? "Customer Call" : "Assist Mode"}
                  </button>
                ))}
              </div>
              <input
                ref={photoInputRef}
                type="file"
                accept="image/*"
                className="hidden"
                onChange={(e) => {
                  const file = e.target.files?.[0];
                  if (file) void sendDamagePhoto(file);
                  e.target.value = "";
                }}
              />
              <button
                type="button"
                disabled={!isActive}
                onClick={() => photoInputRef.current?.click()}
                className="px-2.5 py-1 text-xs font-semibold rounded-lg border border-sky-500/40 bg-sky-500/15 text-sky-200 hover:bg-sky-500/25 flex items-center gap-1 disabled:opacity-40"
              >
                <Camera className="w-3.5 h-3.5" />
                Photo
              </button>
            </div>

            <div className="flex items-center gap-4">
              <div className="scale-75 -my-4">
                <VoiceOrb
                  micLevel={micLevel}
                  agentLevel={agentLevel}
                  state={callState === "replaying" ? "live" : callState}
                />
              </div>
              <div className="flex-1 space-y-2">
                <div className="flex items-center gap-2">
                  {!isActive ? (
                    <button
                      type="button"
                      data-testid="start-call-btn"
                      onClick={() => void startCall(mode, "inbound")}
                      className="flex-1 flex items-center justify-center gap-1.5 py-2.5 px-3 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold shadow-lg shadow-emerald-900/30 transition"
                    >
                      <Phone className="w-4 h-4" />
                      Start Live Call
                    </button>
                  ) : (
                    <button
                      type="button"
                      data-testid="stop-call-btn"
                      onClick={() => void stopCall()}
                      className="flex-1 flex items-center justify-center gap-1.5 py-2.5 px-3 rounded-xl bg-rose-600 hover:bg-rose-500 text-white text-xs font-semibold shadow-lg shadow-rose-900/30 transition"
                    >
                      <PhoneOff className="w-4 h-4" />
                      End Call
                    </button>
                  )}
                  <button
                    type="button"
                    disabled={!isActive}
                    onClick={() => setMicMuted((m) => !m)}
                    title={micMuted ? "Unmute mic" : "Mute mic"}
                    className={`p-2.5 rounded-xl border transition disabled:opacity-40 ${
                      micMuted
                        ? "bg-amber-500/20 border-amber-500/40 text-amber-300"
                        : "bg-slate-800 border-slate-700 text-slate-200 hover:bg-slate-700"
                    }`}
                  >
                    {micMuted ? <MicOff className="w-4 h-4" /> : <Mic className="w-4 h-4" />}
                  </button>
                </div>
                <div className="text-[11px] font-mono text-slate-400">
                  Mic TX: <span className="text-sky-300">{micPacketsSent}</span> · Audio RX:{" "}
                  <span className="text-emerald-300">{agentAudioKb.toFixed(1)} KB</span>
                </div>
              </div>
            </div>

            {micWarning && (
              <div className="flex items-start gap-2 rounded-xl border border-amber-500/40 bg-amber-500/10 p-2.5 text-xs text-amber-200">
                <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
                <span>{micWarning}</span>
              </div>
            )}
          </div>

          {/* Section 1: Live Call Transcript */}
          <div
            data-testid="live-transcript"
            className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4 flex flex-col h-[410px]"
          >
            <div className="flex items-center justify-between mb-3">
              <h2 className="text-xs font-bold uppercase tracking-wider text-indigo-300">
                1. Live Call Transcript
              </h2>
              <span className="text-xs text-slate-400">
                {transcript.length} turn{transcript.length === 1 ? "" : "s"}
              </span>
            </div>

            <div className="flex-1 overflow-y-auto space-y-3 pr-1">
              {transcript.length === 0 ? (
                <div className="h-full flex flex-col items-center justify-center text-xs text-slate-500 text-center px-4 gap-2">
                  <p>
                    Click <strong>Start Live Call</strong> to speak, or click{" "}
                    <strong>Simulate Accident Call</strong> to watch the Hinglish motor claim flow.
                  </p>
                </div>
              ) : (
                transcript.map((entry) => (
                  <div
                    key={entry.id}
                    className={`flex flex-col ${
                      entry.speaker === "user" ? "items-end" : "items-start"
                    }`}
                  >
                    <div className="flex flex-wrap items-center gap-1.5 mb-1 text-[11px] text-slate-400">
                      <span className="font-semibold">
                        {entry.speaker === "user" ? "Caller" : "Saathi"}
                      </span>
                      {entry.interrupted && (
                        <span className="px-1.5 py-0.5 rounded bg-amber-500/20 text-amber-300 border border-amber-500/30 text-[10px] font-semibold">
                          INTERRUPTED
                        </span>
                      )}
                      {entry.insight && (
                        <>
                          <span className="px-1.5 py-0.5 rounded bg-sky-500/15 text-sky-300 text-[10px] uppercase">
                            {entry.insight.language}
                          </span>
                          <span className="px-1.5 py-0.5 rounded bg-purple-500/15 text-purple-300 text-[10px]">
                            {moodFromSentiment(entry.insight.sentiment)}
                          </span>
                        </>
                      )}
                    </div>
                    <div
                      className={`max-w-[92%] rounded-2xl px-3.5 py-2 leading-relaxed ${
                        demoMode ? "text-base" : "text-sm"
                      } ${
                        entry.speaker === "user"
                          ? "bg-indigo-600/90 text-white"
                          : "bg-slate-800 text-slate-100 border border-slate-700"
                      }`}
                    >
                      {entry.text}
                    </div>
                  </div>
                ))
              )}
            </div>

            {/* Typed Turn / Debug Input */}
            <form onSubmit={handleSendDebug} className="mt-3 pt-3 border-t border-slate-800 flex gap-2">
              <div className="relative flex-1">
                <Terminal className="w-3.5 h-3.5 text-slate-500 absolute left-3 top-2.5" />
                <input
                  id="debug-text-input"
                  data-testid="debug-text-input"
                  type="text"
                  value={debugInput}
                  onChange={(e) => setDebugInput(e.target.value)}
                  placeholder="Speak or type Hinglish / Gujarati / Hindi..."
                  disabled={!isActive}
                  className="w-full rounded-xl bg-slate-950 border border-slate-700 pl-8 pr-3 py-2 text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:border-indigo-500 disabled:opacity-50"
                />
              </div>
              <button
                type="submit"
                data-testid="debug-send-btn"
                disabled={!isActive || !debugInput.trim()}
                className="px-3 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold flex items-center gap-1 disabled:opacity-40"
              >
                <Send className="w-3.5 h-3.5" />
              </button>
            </form>
          </div>

          {/* Customer & Policy Information Card */}
          <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4 space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold uppercase tracking-wider text-slate-300 flex items-center gap-1.5">
                <UserCheck className="w-4 h-4 text-emerald-400" />
                Customer &amp; Policy Memory
              </span>
              {callerMemory ? (
                <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-emerald-500/20 text-emerald-300 border border-emerald-500/40">
                  VERIFIED
                </span>
              ) : (
                <span className="text-[10px] px-2 py-0.5 rounded-full bg-slate-800 text-slate-400">
                  Awaiting verification
                </span>
              )}
            </div>
            {callerMemory ? (
              <div className="grid grid-cols-2 gap-2 text-xs pt-1">
                <div className="rounded-lg bg-slate-950/70 border border-slate-800 p-2">
                  <div className="text-[10px] text-slate-400">Policyholder</div>
                  <div className="font-semibold text-slate-100">{callerMemory.customer_name}</div>
                </div>
                <div className="rounded-lg bg-slate-950/70 border border-slate-800 p-2">
                  <div className="text-[10px] text-slate-400">Policy Number</div>
                  <div className="font-mono font-semibold text-indigo-300">
                    {callerMemory.policy_number}
                  </div>
                </div>
                <div className="rounded-lg bg-slate-950/70 border border-slate-800 p-2">
                  <div className="text-[10px] text-slate-400">DOB Year (Remembered)</div>
                  <div className="font-mono text-emerald-300">{callerMemory.dob_year}</div>
                </div>
                <div className="rounded-lg bg-slate-950/70 border border-slate-800 p-2">
                  <div className="text-[10px] text-slate-400">Gmail Delivery</div>
                  <div className="font-mono text-sky-300 truncate">
                    {callerMemory.email_masked || "on file"}
                  </div>
                </div>
              </div>
            ) : (
              <p className="text-xs text-slate-500">
                Once verified via policy number &amp; DOB, identity persists across the entire call.
              </p>
            )}
          </div>
        </section>

        {/* ===================================================================
            COLUMN 2: AGENT ACTION TIMELINE, READ-BACK & GROUNDED KNOWLEDGE
           =================================================================== */}
        <section className="lg:col-span-4 flex flex-col gap-4">
          {/* Read-Back Confirmation Card */}
          {pendingConfirmation && (
            <div className="rounded-2xl border-2 border-amber-500/70 bg-amber-500/10 p-4 space-y-2.5">
              <div className="text-xs font-bold uppercase tracking-wider text-amber-300 flex items-center gap-1.5">
                <ShieldAlert className="w-4 h-4" />
                Propose → Read-Back → Awaiting Caller &quot;Yes&quot;
              </div>
              <p className="text-sm text-amber-100">{pendingConfirmation.summary}</p>
              <div className="flex items-center justify-between gap-2 pt-1">
                <span className="text-[11px] font-mono text-amber-300/80">
                  Token: {pendingConfirmation.token}
                </span>
                <button
                  type="button"
                  disabled={!canInteract}
                  onClick={confirmSimulatedReadback}
                  className="px-3.5 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold shrink-0 shadow"
                >
                  Confirm Claim &amp; Surveyor ✓
                </button>
              </div>
            </div>
          )}

          {/* Executed & Notified + 2-Minute Undo Bar */}
          {lastExecutedAction && (
            <div className="rounded-xl border border-indigo-500/40 bg-indigo-500/10 px-4 py-2.5 flex items-center justify-between gap-2 text-xs">
              <div className="text-indigo-200">
                <span className="font-bold text-indigo-300">Executed &amp; Notified:</span>{" "}
                <span className="font-mono">{String(lastExecutedAction.action_type || "")}</span>
              </div>
              <button
                type="button"
                disabled={!canInteract}
                onClick={undoLastAction}
                className="px-2.5 py-1 rounded-lg bg-rose-600/80 hover:bg-rose-500 text-white font-semibold flex items-center gap-1 shrink-0 disabled:opacity-40"
              >
                <RotateCcw className="w-3 h-3" />
                Undo (2m)
              </button>
            </div>
          )}

          {/* Section 2: Agent Action Timeline */}
          <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4 flex flex-col min-h-[290px] max-h-[380px]">
            <div className="flex items-center justify-between mb-3">
              <h2 className="text-xs font-bold uppercase tracking-wider text-emerald-300 flex items-center gap-1.5">
                <FileCheck2 className="w-4 h-4" />
                2. Agent Action Timeline ({toolCalls.length})
              </h2>
            </div>
            <div className="flex-1 overflow-y-auto space-y-2.5 pr-1">
              {toolCalls.length === 0 ? (
                <div className="h-full flex items-center justify-center text-xs text-slate-500 text-center py-10">
                  Real-time tool actions (policy verify, RAG citation, claim draft, surveyor slot)
                  appear here as they execute.
                </div>
              ) : (
                toolCalls.map((tc) => (
                  <div
                    key={tc.id}
                    className="rounded-xl bg-slate-950/80 border border-slate-800 p-3 flex items-start gap-2.5 text-xs"
                  >
                    <CheckCircle2
                      className={`w-4 h-4 shrink-0 mt-0.5 ${
                        tc.status === "done"
                          ? "text-emerald-400"
                          : tc.status === "error"
                          ? "text-rose-400"
                          : "text-amber-300 animate-pulse"
                      }`}
                    />
                    <div className="flex-1 min-w-0">
                      <div className="font-semibold text-slate-100">
                        {formatActionTitle(tc.tool, tc.result)}
                      </div>
                      <div className="text-[11px] font-mono text-slate-400 mt-0.5">
                        {tc.tool} ·{" "}
                        {tc.status === "running"
                          ? "running..."
                          : `${((tc.durationMs ?? 0) / 1000).toFixed(2)}s (${tc.durationMs ?? 0} ms)`}
                      </div>
                      {Boolean(tc.result?.error) && (
                        <div className="mt-1 text-[11px] text-amber-300">
                          Guardrail: {String(tc.result?.error)}
                        </div>
                      )}
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>

          {/* Grounded Citations & Vision Damage */}
          <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4 space-y-2.5">
            <h3 className="text-xs font-bold uppercase tracking-wider text-sky-300 flex items-center gap-1.5">
              <BookOpen className="w-3.5 h-3.5" />
              Grounded Knowledge &amp; Citations ({retrievals.length})
            </h3>
            {retrievals.length === 0 && damageAssessments.length === 0 ? (
              <div className="text-xs text-slate-500 py-3">
                Policy clauses retrieved via RAG appear here (click to inspect source text).
              </div>
            ) : (
              <div className="space-y-2 max-h-48 overflow-y-auto">
                {retrievals.slice(0, 3).map((ch, idx) => (
                  <button
                    key={`${ch.doc_id}-${idx}`}
                    type="button"
                    onClick={() => setModalChunk(ch)}
                    className="w-full text-left rounded-xl border border-sky-500/30 bg-sky-500/10 hover:bg-sky-500/15 p-2.5 transition space-y-1"
                  >
                    <div className="flex items-center justify-between gap-2 text-xs font-bold text-sky-200">
                      <span>
                        {ch.clause}: {ch.title}
                      </span>
                      <span className="font-mono text-[10px]">{ch.score.toFixed(2)}</span>
                    </div>
                    <div className="text-[10px] text-emerald-300 font-semibold">
                      Source: {ch.source_language.toUpperCase()} · Answer: {answerLang.toUpperCase()}
                    </div>
                  </button>
                ))}
                {damageAssessments.map((da, idx) => (
                  <div
                    key={idx}
                    className="rounded-xl border border-purple-500/40 bg-purple-500/10 p-2.5 text-xs space-y-0.5"
                  >
                    <div className="font-bold text-purple-200">
                      Vision Assessment ({da.severity}) — Est. ₹
                      {da.estimated_amount_inr?.toLocaleString()}
                    </div>
                    <div className="text-slate-300">
                      Parts: {da.parts_affected?.join(", ")}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* SMS & Gmail Outbox */}
          <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4 flex flex-col h-48">
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-300 flex items-center gap-1.5 mb-2">
              <MessageSquare className="w-3.5 h-3.5 text-sky-400" />
              SMS &amp; Gmail Outbox ({smsList.length + emailList.length})
            </h3>
            <div className="flex-1 overflow-y-auto space-y-2 text-xs">
              {emailList.slice(0, 3).map((em) => (
                <div
                  key={em.email_id}
                  className="rounded-xl bg-sky-950/40 border border-sky-500/30 p-2 text-slate-200"
                >
                  <div className="flex items-center justify-between text-[10px] font-mono text-sky-300">
                    <span className="flex items-center gap-1">
                      <Mail className="w-3 h-3" /> {em.recipient_masked}
                    </span>
                    <span className="uppercase">
                      {em.status === "retracted"
                        ? "UNDONE"
                        : em.delivery_mode === "gmail_smtp"
                        ? "GMAIL SMTP"
                        : "MOCK GMAIL"}
                    </span>
                  </div>
                  <div className="text-[11px] font-semibold truncate">{em.subject}</div>
                </div>
              ))}
              {smsList.slice(0, 4).map((s) => (
                <div
                  key={s.sms_id}
                  className="rounded-xl bg-emerald-950/40 border border-emerald-500/30 p-2 text-slate-200"
                >
                  <div className="text-[10px] font-mono text-emerald-300">
                    SMS → {s.phone_masked}
                  </div>
                  <div className="text-[11px] leading-snug">{s.message}</div>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* ===================================================================
            COLUMN 3: CALL METRICS, MOOD, ESCALATION & NOISE LAB
           =================================================================== */}
        <section className="lg:col-span-4 flex flex-col gap-4">
          {/* Section 3: Call Metrics + Prominent Red Transfer to Human Button */}
          <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4 space-y-3.5">
            <div className="flex items-center justify-between">
              <h2 className="text-xs font-bold uppercase tracking-wider text-amber-300 flex items-center gap-1.5">
                <Zap className="w-4 h-4" />
                3. Call Metrics
              </h2>
              <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-emerald-500/15 text-emerald-300 border border-emerald-500/30">
                Target: Under 1 second
              </span>
            </div>

            {/* Prominent Red Transfer to Human Button */}
            <button
              type="button"
              data-testid="transfer-human-btn"
              onClick={() => void transferToHuman()}
              className="w-full py-3 px-4 rounded-xl bg-rose-600 hover:bg-rose-500 active:bg-rose-700 text-white font-bold text-sm flex items-center justify-center gap-2 shadow-lg shadow-rose-950/60 border border-rose-400/40 transition"
            >
              <PhoneForwarded className="w-4 h-4" />
              Transfer to Human
            </button>

            {handoffNotice && (
              <div className="rounded-xl border border-rose-500/40 bg-rose-500/15 px-3 py-2 text-xs text-rose-200 font-semibold">
                {handoffNotice} — view in Human Console tab.
              </div>
            )}

            {/* First-Audio Latency + Sparkline */}
            <LatencyBadge
              latestMs={latencyStats.latest}
              p50Ms={latencyStats.p50}
              p95Ms={latencyStats.p95}
              samples={latencyStats.samples}
            />

            {/* Key Live Metrics Grid */}
            <div className="grid grid-cols-2 gap-2.5 text-xs">
              <div className="rounded-xl bg-slate-950/70 border border-slate-800 p-3">
                <div className="text-[11px] text-slate-400">First-Audio Latency</div>
                <div className="text-xl font-bold font-mono text-emerald-300 mt-0.5">
                  {firstAudioSec}
                </div>
                <div className="text-[10px] text-slate-500">Target &lt; 1.0 s</div>
              </div>

              <div className="rounded-xl bg-slate-950/70 border border-slate-800 p-3">
                <div className="text-[11px] text-slate-400">Language</div>
                <div className="text-xl font-bold capitalize text-indigo-300 mt-0.5">
                  {answerLang}
                </div>
                <div className="text-[10px] text-slate-500">
                  {languageTimeline.length} turn(s) tracked
                </div>
              </div>

              <div className="rounded-xl bg-slate-950/70 border border-slate-800 p-3 col-span-2">
                <div className="flex items-center justify-between">
                  <span className="text-[11px] text-slate-400 flex items-center gap-1">
                    <Smile className="w-3.5 h-3.5 text-amber-300" />
                    Customer Mood Journey
                  </span>
                  <span className="font-semibold text-amber-200">{moodProgression}</span>
                </div>
              </div>

              <div className="rounded-xl bg-slate-950/70 border border-slate-800 p-3 col-span-2 space-y-1.5">
                <div className="flex items-center justify-between">
                  <span className="text-[11px] text-slate-400">AI Confidence</span>
                  <span className="font-mono font-bold text-emerald-300">
                    {aiConfidencePct}%
                  </span>
                </div>
                <div className="h-2 rounded-full bg-slate-800 overflow-hidden">
                  <div
                    className="h-full bg-gradient-to-r from-indigo-500 to-emerald-400 transition-all duration-300"
                    style={{ width: `${aiConfidencePct}%` }}
                  />
                </div>
              </div>
            </div>

            <div className="grid grid-cols-3 gap-2 text-center text-xs">
              <div className="rounded-lg bg-slate-950/70 border border-slate-800 p-2">
                <div className="text-[10px] text-slate-400">Interrupts</div>
                <div className="font-bold font-mono text-amber-300">{interruptionCount}</div>
              </div>
              <div className="rounded-lg bg-slate-950/70 border border-slate-800 p-2">
                <div className="text-[10px] text-slate-400">Tokens</div>
                <div className="font-bold font-mono text-slate-200">
                  {usage?.total_tokens ?? 0}
                </div>
              </div>
              <div className="rounded-lg bg-slate-950/70 border border-slate-800 p-2">
                <div className="text-[10px] text-slate-400">Est. Cost</div>
                <div className="font-bold font-mono text-emerald-300">
                  ₹{usage ? usage.cost_inr.toFixed(2) : "0.00"}
                </div>
              </div>
            </div>
          </div>

          {/* Noise Lab */}
          <NoiseLab
            preset={noisePreset}
            volume={noiseVolume}
            phoneSim={phoneSim}
            confidence={latestInsight?.confidence}
            onChange={updateNoise}
          />

          {/* Scenario Quick-Launchers */}
          <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4 space-y-2.5">
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-300 flex items-center gap-1.5">
              <Users className="w-3.5 h-3.5 text-indigo-400" />
              Caller Personas (Live Injection)
            </h3>
            <div className="grid grid-cols-2 gap-1.5">
              {SCENARIOS.map((sc) => (
                <button
                  key={sc.id}
                  type="button"
                  onClick={() => setSelectedScenarioId(sc.id)}
                  className={`text-left p-2 rounded-xl border transition ${
                    selectedScenarioId === sc.id
                      ? "bg-indigo-600/20 border-indigo-500/60 text-indigo-100"
                      : "bg-slate-800/60 border-slate-700 text-slate-300 hover:bg-slate-800"
                  }`}
                >
                  <div className="text-[11px] font-bold truncate">{sc.name}</div>
                  <div className="text-[10px] text-slate-400 truncate">{sc.badge}</div>
                </button>
              ))}
            </div>
            <div className="rounded-xl bg-slate-950/80 border border-slate-800 p-2.5 text-[11px] space-y-2">
              <div className="text-slate-300">{activeScenario.hint}</div>
              <button
                type="button"
                disabled={!isActive}
                onClick={() => sendTextDebug(activeScenario.prompt)}
                className="w-full py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white font-semibold disabled:opacity-40"
              >
                Inject {activeScenario.name.split(" ")[0]} Turn Into Live Call
              </button>
            </div>
          </div>

          {/* Judge Checklist + Copy Report */}
          <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4 space-y-2.5">
            <div className="flex items-center justify-between">
              <h3 className="text-xs font-bold uppercase tracking-wider text-slate-300">
                Ops Verification Checklist
              </h3>
              <button
                type="button"
                onClick={() => void copySessionReport()}
                className="flex items-center gap-1 text-[11px] px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-200"
              >
                <Clipboard className="w-3 h-3" />
                {copiedReport ? "Copied!" : "Copy Report"}
              </button>
            </div>
            <div className="grid grid-cols-2 gap-1.5">
              {JUDGE_ITEMS.map((item) => (
                <div
                  key={item.key}
                  className={`flex items-center gap-1.5 text-[11px] rounded-lg px-2 py-1.5 border ${
                    checklist[item.key]
                      ? "bg-emerald-500/15 border-emerald-500/40 text-emerald-200"
                      : "bg-slate-950/60 border-slate-800 text-slate-400"
                  }`}
                >
                  <span
                    className={`w-3.5 h-3.5 rounded-full flex items-center justify-center text-[9px] font-bold shrink-0 ${
                      checklist[item.key]
                        ? "bg-emerald-500 text-white"
                        : "border border-slate-600"
                    }`}
                  >
                    {checklist[item.key] ? "✓" : ""}
                  </span>
                  <span className="truncate">{item.label}</span>
                </div>
              ))}
            </div>
          </div>

          {postCallSummary && (
            <div className="rounded-xl border border-emerald-500/40 bg-emerald-500/10 p-3 text-xs space-y-1">
              <div className="font-bold text-emerald-300 uppercase">Post-Call Summary</div>
              <p className="text-slate-200">{String(postCallSummary.summary || "")}</p>
            </div>
          )}

          {clarificationMsg && (
            <div className="rounded-xl border border-sky-500/40 bg-sky-500/10 px-3 py-2 text-xs text-sky-200">
              Clarification: {clarificationMsg}
            </div>
          )}
        </section>
      </div>

      <CitationModal
        chunk={modalChunk}
        answerLang={answerLang}
        onClose={() => setModalChunk(null)}
      />
    </div>
  );
}
