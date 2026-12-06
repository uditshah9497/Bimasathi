import React, { useState } from "react";
import { Activity, CheckCircle2, Loader2, X, XCircle } from "lucide-react";

interface CheckRow {
  label: string;
  ok: boolean | null;
  detail: string;
}

export function HealthModal({
  open,
  onClose,
}: {
  open: boolean;
  onClose: () => void;
}) {
  const [running, setRunning] = useState(false);
  const [checks, setChecks] = useState<CheckRow[]>([
    { label: "SQLite Database", ok: null, detail: "Not tested yet" },
    { label: "KB Vector Index", ok: null, detail: "Not tested yet" },
    { label: "Microphone Access", ok: null, detail: "Not tested yet" },
    { label: "WebSocket /ws/call", ok: null, detail: "Not tested yet" },
    { label: "Gemini API Ping + Audio Beep", ok: null, detail: "Not tested yet" },
  ]);

  if (!open) return null;

  const runAllChecks = async () => {
    setRunning(true);
    const next: CheckRow[] = [];

    // 1 & 2 & 5: Backend full health
    try {
      const r = await fetch("/api/health/full");
      const d = await r.json();
      next.push({
        label: "SQLite Database",
        ok: Boolean(d.db_connected),
        detail: `${d.calls_seeded ?? 0} calls seeded`,
      });
      next.push({
        label: "KB Vector Index",
        ok: Number(d.kb_chunks_loaded || 0) > 0,
        detail: `${d.kb_chunks_loaded ?? 0} chunks (${d.kb_embedding_backend})`,
      });
      next.push({
        label: "Gemini API Ping + Audio Output",
        ok: Boolean(d.gemini_reachable),
        detail: String(d.gemini_detail || "Not configured"),
      });
    } catch (e) {
      next.push({ label: "SQLite Database", ok: false, detail: String(e) });
      next.push({ label: "KB Vector Index", ok: false, detail: "Unreachable" });
      next.push({ label: "Gemini API Ping + Audio Output", ok: false, detail: "Backend error" });
    }

    // 3: Mic check
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      stream.getTracks().forEach((t) => t.stop());
      next.splice(2, 0, {
        label: "Microphone Access",
        ok: true,
        detail: "Permission granted",
      });
    } catch (e) {
      next.splice(2, 0, {
        label: "Microphone Access",
        ok: false,
        detail: e instanceof Error ? e.message : "Denied (typed fallback works)",
      });
    }

    // 4: WS check
    const wsOk = await new Promise<boolean>((resolve) => {
      try {
        const proto = window.location.protocol === "https:" ? "wss" : "ws";
        const ws = new WebSocket(`${proto}://${window.location.host}/ws/call`);
        const timer = window.setTimeout(() => {
          ws.close();
          resolve(false);
        }, 2500);
        ws.onopen = () => {
          window.clearTimeout(timer);
          ws.send(JSON.stringify({ type: "end_call" }));
          ws.close();
          resolve(true);
        };
        ws.onerror = () => {
          window.clearTimeout(timer);
          resolve(false);
        };
      } catch {
        resolve(false);
      }
    });
    next.splice(3, 0, {
      label: "WebSocket /ws/call",
      ok: wsOk,
      detail: wsOk ? "Handshake succeeded" : "Failed to connect",
    });

    // Play short verification tone + TTS test
    try {
      const ctx = new AudioContext();
      const osc = ctx.createOscillator();
      const g = ctx.createGain();
      g.gain.value = 0.08;
      osc.frequency.value = 523.25;
      osc.connect(g);
      g.connect(ctx.destination);
      osc.start();
      osc.stop(ctx.currentTime + 0.18);
      if ("speechSynthesis" in window) {
        const u = new SpeechSynthesisUtterance("Bima Saathi audio check OK");
        u.rate = 1.1;
        window.speechSynthesis.speak(u);
      }
    } catch {
      // ignore audio autoplay block
    }

    setChecks(next);
    setRunning(false);
  };

  return (
    <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="max-w-lg w-full rounded-2xl border border-slate-700 bg-slate-900 p-6 shadow-2xl space-y-4">
        <div className="flex items-center justify-between">
          <h3 className="font-bold text-slate-100 flex items-center gap-2">
            <Activity className="w-5 h-5 text-emerald-400" />
            Pre-Demo System Health Check
          </h3>
          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-lg hover:bg-slate-800 text-slate-400"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="space-y-2">
          {checks.map((c) => (
            <div
              key={c.label}
              className="flex items-center justify-between rounded-xl border border-slate-800 bg-slate-950/70 px-3.5 py-2.5 text-sm"
            >
              <div>
                <div className="font-semibold text-slate-200">{c.label}</div>
                <div className="text-xs text-slate-400">{c.detail}</div>
              </div>
              {c.ok === null ? (
                <span className="text-xs text-slate-500">Ready</span>
              ) : c.ok ? (
                <CheckCircle2 className="w-5 h-5 text-emerald-400 shrink-0" />
              ) : (
                <XCircle className="w-5 h-5 text-rose-400 shrink-0" />
              )}
            </div>
          ))}
        </div>

        <div className="flex items-center justify-end gap-2 pt-2">
          <button
            type="button"
            onClick={runAllChecks}
            disabled={running}
            className="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-sm font-semibold flex items-center gap-2 disabled:opacity-60"
          >
            {running && <Loader2 className="w-4 h-4 animate-spin" />}
            Test Everything
          </button>
        </div>
      </div>
    </div>
  );
}
