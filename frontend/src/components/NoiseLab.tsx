import React from "react";
import { Radio, Volume2 } from "lucide-react";
import type { NoisePreset } from "../types/events";

interface NoiseLabProps {
  preset: NoisePreset;
  volume: number;
  phoneSim: boolean;
  confidence?: number;
  onChange: (preset: NoisePreset, volume: number, phoneSim: boolean) => void;
}

export function NoiseLab({
  preset,
  volume,
  phoneSim,
  confidence,
  onChange,
}: NoiseLabProps) {
  const snrDb = volume > 0 ? Math.max(-4, 24 - volume * 0.28).toFixed(1) : "∞";
  const confPct =
    confidence !== undefined
      ? Math.round(confidence * 100)
      : volume > 70
      ? 58
      : volume > 40
      ? 79
      : 95;

  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4 space-y-3">
      <div className="flex items-center justify-between">
        <h3 className="text-xs font-bold uppercase tracking-wider text-slate-300 flex items-center gap-1.5">
          <Volume2 className="w-3.5 h-3.5 text-amber-400" />
          Noise Lab (Mixed Into Mic Input)
        </h3>
        {volume > 0 && (
          <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-amber-500/20 text-amber-300 border border-amber-500/40">
            NOISE ACTIVE ({volume}%)
          </span>
        )}
      </div>

      <div className="grid grid-cols-4 gap-1.5">
        {(
          [
            { id: "street", label: "Street" },
            { id: "factory", label: "Factory" },
            { id: "crowd", label: "Crowd" },
            { id: "rain", label: "Rain" },
          ] as { id: NoisePreset; label: string }[]
        ).map((item) => (
          <button
            key={item.id}
            type="button"
            onClick={() => onChange(item.id, volume, phoneSim)}
            className={`py-1.5 px-2 rounded-lg text-xs font-semibold border transition ${
              preset === item.id
                ? "bg-amber-500/20 border-amber-500/50 text-amber-200"
                : "bg-slate-800/70 border-slate-700 text-slate-300 hover:bg-slate-800"
            }`}
          >
            {item.label}
          </button>
        ))}
      </div>

      <div className="flex items-center gap-3">
        <span className="text-xs text-slate-400 w-20">Level: {volume}%</span>
        <input
          type="range"
          min={0}
          max={100}
          value={volume}
          onChange={(e) => onChange(preset, Number(e.target.value), phoneSim)}
          className="flex-1 accent-amber-400"
        />
      </div>

      <div className="flex items-center justify-between text-xs pt-1 border-t border-slate-800/80">
        <label className="flex items-center gap-2 text-slate-300 cursor-pointer">
          <input
            type="checkbox"
            checked={phoneSim}
            onChange={(e) => onChange(preset, volume, e.target.checked)}
            className="rounded accent-indigo-500"
          />
          <Radio className="w-3.5 h-3.5 text-sky-400" />
          <span>Phone line sim (narrow-band + comp)</span>
        </label>
        <div className="font-mono text-[11px] text-slate-400">
          SNR: <span className="text-slate-200">{snrDb} dB</span> · Conf:{" "}
          <span
            className={
              confPct >= 80
                ? "text-emerald-300"
                : confPct >= 65
                ? "text-amber-300"
                : "text-rose-300"
            }
          >
            {confPct}%
          </span>
        </div>
      </div>
    </div>
  );
}
