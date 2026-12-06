import React, { useState } from "react";
import { RefreshCw, Sliders, Volume2, X, Zap } from "lucide-react";
import type { NoisePreset } from "../types/events";

interface DemoOperatorPanelProps {
  open: boolean;
  demoMode: boolean;
  onToggleDemoMode: () => void;
  onClose: () => void;
  noiseVolume: number;
  onNoiseChange: (preset: NoisePreset, volume: number, sim: boolean) => void;
  p50Ms: number | null;
  p95Ms: number | null;
}

export function DemoOperatorPanel({
  open,
  demoMode,
  onToggleDemoMode,
  onClose,
  noiseVolume,
  onNoiseChange,
  p50Ms,
  p95Ms,
}: DemoOperatorPanelProps) {
  const [resetting, setResetting] = useState(false);
  const [resetMsg, setResetMsg] = useState<string | null>(null);

  if (!open) return null;

  const resetData = async () => {
    setResetting(true);
    setResetMsg(null);
    try {
      const r = await fetch("/api/demo/reset", { method: "POST" });
      const d = await r.json();
      setResetMsg(`Reset OK: ${d.seeded?.historical_calls ?? 200} calls, ${d.kb?.chunks_indexed ?? 0} KB chunks`);
    } catch (e) {
      setResetMsg(String(e));
    } finally {
      setResetting(false);
    }
  };

  return (
    <aside className="fixed right-0 top-0 bottom-0 w-80 z-40 border-l border-slate-700 bg-slate-900/95 backdrop-blur p-5 shadow-2xl flex flex-col gap-4 overflow-y-auto">
      <div className="flex items-center justify-between">
        <h3 className="font-bold text-sm uppercase tracking-wider text-indigo-300 flex items-center gap-1.5">
          <Sliders className="w-4 h-4" />
          Operator Panel
        </h3>
        <button
          type="button"
          onClick={onClose}
          className="p-1 rounded-lg hover:bg-slate-800 text-slate-400"
        >
          <X className="w-4 h-4" />
        </button>
      </div>

      <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-3 space-y-2">
        <div className="text-xs font-semibold text-slate-300">Presentation Layout</div>
        <button
          type="button"
          onClick={onToggleDemoMode}
          className={`w-full py-2 px-3 rounded-lg text-xs font-semibold border transition ${
            demoMode
              ? "bg-indigo-600 text-white border-indigo-500"
              : "bg-slate-800 text-slate-300 border-slate-700"
          }`}
        >
          {demoMode ? "Exit Demo Mode (Larger Fonts)" : "Enter Full-Screen Demo Mode"}
        </button>
      </div>

      <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-3 space-y-2">
        <div className="text-xs font-semibold text-slate-300 flex items-center gap-1.5">
          <Volume2 className="w-3.5 h-3.5 text-amber-400" />
          Quick Noise Presets (Now: {noiseVolume}%)
        </div>
        <div className="grid grid-cols-3 gap-1.5">
          {[
            { label: "Clean (0%)", p: "street" as NoisePreset, v: 0, s: false },
            { label: "Traffic 60%", p: "street" as NoisePreset, v: 60, s: true },
            { label: "Factory 75%", p: "factory" as NoisePreset, v: 75, s: true },
          ].map((x) => (
            <button
              key={x.label}
              type="button"
              onClick={() => onNoiseChange(x.p, x.v, x.s)}
              className="py-1.5 px-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-[11px] font-semibold text-slate-200 border border-slate-700"
            >
              {x.label}
            </button>
          ))}
        </div>
      </div>

      <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-3 space-y-1">
        <div className="text-xs font-semibold text-slate-300 flex items-center gap-1.5">
          <Zap className="w-3.5 h-3.5 text-emerald-400" />
          Live Latency Snapshot
        </div>
        <div className="text-xs font-mono text-slate-400">
          p50: {p50Ms ?? "—"} ms · p95: {p95Ms ?? "—"} ms
        </div>
      </div>

      <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-3 space-y-2">
        <div className="text-xs font-semibold text-slate-300">Seeded Data Control</div>
        <button
          type="button"
          onClick={resetData}
          disabled={resetting}
          className="w-full py-2 px-3 rounded-lg bg-rose-600/80 hover:bg-rose-600 text-white text-xs font-semibold flex items-center justify-center gap-1.5 disabled:opacity-50"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${resetting ? "animate-spin" : ""}`} />
          Reset All Mock Data
        </button>
        {resetMsg && <div className="text-[11px] text-emerald-300">{resetMsg}</div>}
      </div>

      <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-3 space-y-1.5 text-[11px] text-slate-400">
        <div className="font-semibold text-slate-300">Keyboard Shortcuts</div>
        <div><kbd className="px-1 py-0.5 rounded bg-slate-800 text-slate-200">Ctrl+Shift+O</kbd> Toggle Operator Panel</div>
        <div><kbd className="px-1 py-0.5 rounded bg-slate-800 text-slate-200">Ctrl+Shift+D</kbd> Toggle Demo Mode</div>
        <div><kbd className="px-1 py-0.5 rounded bg-slate-800 text-slate-200">F2</kbd> Replay Last Session</div>
      </div>

      <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-3 space-y-1 text-[11px] text-slate-400">
        <div className="font-semibold text-slate-300">Run-of-Show Hints</div>
        <p>1. Ramesh: BS-MOT-2025-1001, DOB 1982 (Engine Protect + correction + surveyor)</p>
        <p>2. Meena: BS-HLT-2025-2002, DOB 1990 (Hindi cashless SOP citation)</p>
        <p>3. Imran: BS-TW-2024-3003, DOB 1978 (Lapsed policy + angry escalation)</p>
      </div>
    </aside>
  );
}
