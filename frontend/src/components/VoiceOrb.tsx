import React from "react";
import type { CallConnectionState } from "../types/events";

interface VoiceOrbProps {
  micLevel: number;
  agentLevel: number;
  state: CallConnectionState;
}

export const VoiceOrb: React.FC<VoiceOrbProps> = ({
  micLevel,
  agentLevel,
  state,
}) => {
  const activeLevel = Math.max(micLevel, agentLevel);
  const scale = 1 + activeLevel * 0.22;
  const agentSpeaking = agentLevel > 0.04;
  const userSpeaking = micLevel > 0.05 && !agentSpeaking;

  let ringColor = "from-slate-600 to-slate-800 shadow-slate-900/40";
  let label = "Idle";

  if (state === "connecting" || state === "reconnecting") {
    ringColor = "from-amber-400 to-orange-500 shadow-amber-500/30";
    label = state === "connecting" ? "Connecting..." : "Reconnecting...";
  } else if (state === "error") {
    ringColor = "from-rose-500 to-red-700 shadow-rose-500/30";
    label = "Error";
  } else if (state === "live") {
    if (agentSpeaking) {
      ringColor = "from-emerald-400 to-teal-500 shadow-emerald-500/40";
      label = "Bima Saathi Speaking";
    } else if (userSpeaking) {
      ringColor = "from-sky-400 to-indigo-500 shadow-sky-500/40";
      label = "Listening to Caller";
    } else {
      ringColor = "from-indigo-500 to-violet-600 shadow-indigo-500/30";
      label = "Live — Listening";
    }
  } else if (state === "ended") {
    label = "Call Ended";
  }

  return (
    <div className="flex flex-col items-center justify-center py-4">
      <div className="relative flex items-center justify-center w-40 h-40">
        <div
          className={`absolute inset-0 rounded-full bg-gradient-to-br ${ringColor} opacity-25 blur-xl transition-transform duration-100`}
          style={{ transform: `scale(${scale * 1.18})` }}
        />
        <div
          className={`relative flex items-center justify-center w-28 h-28 rounded-full bg-gradient-to-br ${ringColor} shadow-2xl transition-transform duration-75 border border-white/20`}
          style={{ transform: `scale(${scale})` }}
        >
          <div className="w-12 h-12 rounded-full bg-white/15 backdrop-blur-sm border border-white/25" />
        </div>
      </div>
      <div className="mt-2 text-sm font-semibold tracking-wide text-slate-200">
        {label}
      </div>
      <div className="mt-1 flex items-center gap-4 text-xs text-slate-400">
        <span>Mic: {Math.round(micLevel * 100)}%</span>
        <span>Agent: {Math.round(agentLevel * 100)}%</span>
      </div>
    </div>
  );
};
