import React, { useEffect, useState } from "react";
import {
  AlertCircle,
  BookOpen,
  CheckCircle2,
  Headphones,
  Radio,
  Sparkles,
  UserCheck,
  VolumeX,
} from "lucide-react";
import type { useCallSession } from "../hooks/useCallSession";

interface HandoffItem {
  handoff_id: string;
  call_id: string;
  customer_id: string | null;
  policy_number: string | null;
  reason: string;
  urgency: string;
  ai_summary: string;
  suggested_next_steps: string[];
  status: string;
  assigned_agent?: string;
  transcript?: { speaker: string; text: string }[];
  sentiment_history?: { sentiment: number; intent?: string; language?: string }[];
  created_at: string;
}

const URGENCY_BADGE: Record<string, string> = {
  critical: "bg-rose-500/20 text-rose-300 border-rose-500/40",
  high: "bg-amber-500/20 text-amber-300 border-amber-500/40",
  medium: "bg-yellow-500/20 text-yellow-200 border-yellow-500/40",
  low: "bg-slate-800 text-slate-300 border-slate-700",
};

export function HumanConsole({
  session,
}: {
  session: ReturnType<typeof useCallSession>;
}) {
  const [handoffs, setHandoffs] = useState<HandoffItem[]>([]);
  const [transferringId, setTransferringId] = useState<string | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const loadHandoffs = async () => {
    try {
      const r = await fetch("/api/handoffs");
      if (r.ok) {
        const d = await r.json();
        setHandoffs(d.items || []);
        if (!selectedId && d.items?.length > 0) {
          setSelectedId(d.items[0].handoff_id);
        }
      }
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    void loadHandoffs();
    const id = window.setInterval(() => void loadHandoffs(), 4000);
    return () => window.clearInterval(id);
  }, []);

  const acceptHandoff = async (hid: string) => {
    setTransferringId(hid);
    await new Promise((res) => setTimeout(res, 1100));
    await fetch(`/api/handoffs/${hid}/accept`, { method: "POST" });
    setTransferringId(null);
    void loadHandoffs();
  };

  const resolveHandoff = async (hid: string) => {
    await fetch(`/api/handoffs/${hid}/resolve`, { method: "POST" });
    void loadHandoffs();
  };

  const startSilentAssist = async () => {
    session.toggleAssistPlaybackMute(true);
    await session.startCall("assist", "inbound");
  };

  const selected = handoffs.find((h) => h.handoff_id === selectedId) || handoffs[0];
  const latestUserUtterance = [...session.transcript]
    .reverse()
    .find((t) => t.speaker === "user");

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-100">
            Human Agent Console &amp; Silent Assist Copilot
          </h2>
          <p className="text-xs text-slate-400">
            Receive warm-transferred escalations with AI summaries, or toggle Staff Assist Mode
            for silent real-time coaching.
          </p>
        </div>

        {/* Assist Mode Copilot Toggle */}
        <div className="flex items-center gap-3 rounded-xl border border-indigo-500/40 bg-indigo-500/10 px-4 py-2">
          <label className="flex items-center gap-2 text-xs font-semibold text-indigo-200 cursor-pointer">
            <input
              type="checkbox"
              checked={session.assistMuted}
              onChange={(e) => session.toggleAssistPlaybackMute(e.target.checked)}
              className="rounded accent-indigo-500"
            />
            <VolumeX className="w-4 h-4 text-indigo-300" />
            Mute AI Playback (Silent Copilot)
          </label>
          <button
            type="button"
            onClick={() => void startSilentAssist()}
            className="px-3 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold flex items-center gap-1.5"
          >
            <Headphones className="w-3.5 h-3.5" />
            Launch Assist Session
          </button>
        </div>
      </div>

      {/* Live Assist Copilot Panel */}
      <div className="rounded-2xl border border-indigo-500/40 bg-slate-900/80 p-5 space-y-4">
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-bold uppercase tracking-wider text-indigo-300 flex items-center gap-2">
            <Sparkles className="w-4 h-4" />
            Frontline Staff Assist Mode — Live Copilot
          </h3>
          <span className="text-xs font-mono text-slate-400">
            Mode: {session.mode.toUpperCase()} · State: {session.callState.toUpperCase()}
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
          <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-3.5 space-y-1.5">
            <div className="font-bold text-slate-400 uppercase">
              Latest Customer Utterance
            </div>
            <p className="text-sm text-slate-100">
              {latestUserUtterance
                ? latestUserUtterance.text
                : "Start Assist Session (or speak in Live Call) to stream customer utterances here."}
            </p>
            {session.latestInsight && (
              <div className="flex flex-wrap gap-1.5 pt-1">
                <span className="px-2 py-0.5 rounded bg-sky-500/20 text-sky-300 uppercase">
                  {session.latestInsight.language}
                </span>
                <span className="px-2 py-0.5 rounded bg-purple-500/20 text-purple-300">
                  {session.latestInsight.intent}
                </span>
              </div>
            )}
          </div>

          <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-3.5 space-y-1.5">
            <div className="font-bold text-emerald-300 uppercase">
              Suggested Reply &amp; Next Best Action
            </div>
            <p className="text-sm text-slate-100">
              {session.latestInsight?.suggested_reply ||
                "Greet caller warmly, verify policy number + birth year, and check active coverage."}
            </p>
            <div className="pt-1 font-mono text-emerald-300">
              Next Best Action:{" "}
              {session.latestInsight?.next_best_action || "verify_customer"}
            </div>
          </div>

          <div className="rounded-xl border border-sky-500/30 bg-sky-500/10 p-3.5 space-y-1.5">
            <div className="font-bold text-sky-300 uppercase flex items-center gap-1">
              <BookOpen className="w-3.5 h-3.5" />
              Relevant Policy Clause
            </div>
            {session.latestInsight?.relevant_clause ? (
              <>
                <div className="font-semibold text-sky-200">
                  {session.latestInsight.relevant_clause.clause}:{" "}
                  {session.latestInsight.relevant_clause.title}
                </div>
                <p className="text-slate-300 line-clamp-3">
                  {session.latestInsight.relevant_clause.text}
                </p>
              </>
            ) : (
              <p className="text-slate-400">
                Matching policy clauses appear automatically per utterance.
              </p>
            )}
          </div>
        </div>
      </div>

      {/* Incoming Handoff Queue + Inspector */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-5 space-y-3">
          <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400">
            Escalation Queue ({handoffs.length})
          </h3>
          {handoffs.map((h) => (
            <div
              key={h.handoff_id}
              onClick={() => setSelectedId(h.handoff_id)}
              className={`cursor-pointer rounded-xl border p-4 space-y-2 transition ${
                selected?.handoff_id === h.handoff_id
                  ? "border-indigo-500 bg-indigo-500/10"
                  : "border-slate-800 bg-slate-900/70 hover:bg-slate-900"
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="font-bold text-sm flex items-center gap-1.5">
                  <AlertCircle className="w-4 h-4 text-amber-400" />
                  {h.handoff_id}
                </span>
                <span
                  className={`text-[10px] font-bold uppercase px-2 py-0.5 rounded-full border ${
                    URGENCY_BADGE[h.urgency] || URGENCY_BADGE.low
                  }`}
                >
                  {h.urgency} · {h.status}
                </span>
              </div>
              <div className="text-xs text-slate-300">{h.reason}</div>
              {transferringId === h.handoff_id && (
                <div className="flex items-center gap-2 text-xs text-emerald-300 font-semibold animate-pulse">
                  <Radio className="w-4 h-4" />
                  Warm transfer connecting supervisor with full AI context...
                </div>
              )}
              <div className="flex items-center gap-2 pt-1">
                {h.status === "queued" && (
                  <button
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation();
                      void acceptHandoff(h.handoff_id);
                    }}
                    className="px-3 py-1 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold flex items-center gap-1"
                  >
                    <UserCheck className="w-3.5 h-3.5" />
                    Accept Warm Transfer
                  </button>
                )}
                {h.status === "accepted" && (
                  <button
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation();
                      void resolveHandoff(h.handoff_id);
                    }}
                    className="px-3 py-1 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold flex items-center gap-1"
                  >
                    <CheckCircle2 className="w-3.5 h-3.5" />
                    Mark Resolved
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>

        <div className="lg:col-span-7">
          {selected ? (
            <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="font-bold text-slate-100">
                  Handoff Context: {selected.handoff_id}
                </h3>
                <span className="text-xs font-mono text-slate-400">
                  Call {selected.call_id}
                </span>
              </div>

              <div className="rounded-xl bg-slate-950/70 border border-slate-800 p-3.5 text-sm text-slate-200">
                <div className="text-[11px] font-bold uppercase text-indigo-300 mb-1">
                  AI Summary
                </div>
                {selected.ai_summary}
              </div>

              <div className="rounded-xl bg-slate-950/70 border border-slate-800 p-3.5">
                <div className="text-[11px] font-bold uppercase text-emerald-300 mb-1.5">
                  Suggested Next Steps
                </div>
                <ul className="list-disc list-inside text-xs text-slate-300 space-y-1">
                  {selected.suggested_next_steps.map((s, idx) => (
                    <li key={idx}>{s}</li>
                  ))}
                </ul>
              </div>

              {selected.sentiment_history && selected.sentiment_history.length > 0 && (
                <div className="rounded-xl bg-slate-950/70 border border-slate-800 p-3.5">
                  <div className="text-[11px] font-bold uppercase text-amber-300 mb-1.5">
                    Sentiment History
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {selected.sentiment_history.map((s, i) => (
                      <span
                        key={i}
                        className={`text-xs font-mono px-2 py-0.5 rounded ${
                          s.sentiment >= 0
                            ? "bg-emerald-500/15 text-emerald-300"
                            : "bg-rose-500/15 text-rose-300"
                        }`}
                      >
                        Turn {i + 1}: {s.sentiment.toFixed(2)} ({s.intent})
                      </span>
                    ))}
                  </div>
                </div>
              )}

              <div className="rounded-xl bg-slate-950/70 border border-slate-800 p-3.5 max-h-60 overflow-y-auto space-y-1.5">
                <div className="text-[11px] font-bold uppercase text-slate-400">
                  Full Call Transcript
                </div>
                {selected.transcript && selected.transcript.length > 0 ? (
                  selected.transcript.map((t, i) => (
                    <div key={i} className="text-xs text-slate-300">
                      <span className="font-semibold text-indigo-300">
                        {t.speaker === "user" ? "Caller" : "Saathi"}:
                      </span>{" "}
                      {t.text}
                    </div>
                  ))
                ) : (
                  <div className="text-xs text-slate-500">
                    Historical seeded escalation — live calls stream full transcripts here.
                  </div>
                )}
              </div>
            </div>
          ) : (
            <div className="text-slate-500 p-10 text-center">
              Select a handoff to inspect details.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
