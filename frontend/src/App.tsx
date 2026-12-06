import React, { useEffect, useState } from "react";
import {
  Activity,
  BarChart2,
  BookOpen,
  FlaskConical,
  Maximize2,
  Phone,
  ShieldCheck,
  Sliders,
  Users,
} from "lucide-react";
import { DemoOperatorPanel } from "./components/DemoOperatorPanel";
import { HealthModal } from "./components/HealthModal";
import { useCallSession } from "./hooks/useCallSession";
import { EvalsPage } from "./pages/EvalsPage";
import { GroqCallScreen } from "./pages/GroqCallScreen";
import { HumanConsole } from "./pages/HumanConsole";
import { KnowledgeAdmin } from "./pages/KnowledgeAdmin";
import { LiveCallScreen } from "./pages/LiveCallScreen";
import { MetricsDashboard } from "./pages/MetricsDashboard";
import { TrustSafety } from "./pages/TrustSafety";

type Page = "groq" | "live" | "human" | "metrics" | "kb" | "evals" | "trust";

const NAV: { id: Page; label: string; icon: React.ReactNode }[] = [
  { id: "groq", label: "Voice Call (Groq – FREE)", icon: <Phone className="w-4 h-4" /> },
  { id: "live", label: "Live Call (Gemini)", icon: <Phone className="w-4 h-4" /> },
  { id: "human", label: "Human Console", icon: <Users className="w-4 h-4" /> },
  { id: "metrics", label: "Metrics & ROI", icon: <BarChart2 className="w-4 h-4" /> },
  { id: "kb", label: "Knowledge Admin", icon: <BookOpen className="w-4 h-4" /> },
  { id: "evals", label: "Evals", icon: <FlaskConical className="w-4 h-4" /> },
  { id: "trust", label: "Trust & Safety", icon: <ShieldCheck className="w-4 h-4" /> },
];

export function App() {
  const [page, setPage] = useState<Page>("groq");
  const [healthOpen, setHealthOpen] = useState(false);
  const [operatorOpen, setOperatorOpen] = useState(false);
  const [demoMode, setDemoMode] = useState(false);

  const session = useCallSession();

  // Preload knowledge index gently on app boot
  useEffect(() => {
    void fetch("/api/health").catch(() => {});
  }, []);

  // Global demo keyboard shortcuts
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.ctrlKey && e.shiftKey && e.key.toLowerCase() === "o") {
        e.preventDefault();
        setOperatorOpen((v) => !v);
      } else if (e.ctrlKey && e.shiftKey && e.key.toLowerCase() === "d") {
        e.preventDefault();
        setDemoMode((v) => !v);
      } else if (e.key === "F2") {
        e.preventDefault();
        setPage("live");
        void session.startReplay();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [session]);

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col">
      <header className="border-b border-slate-800 bg-slate-900/80 backdrop-blur px-6 py-3 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-lg bg-indigo-600 flex items-center justify-center font-bold text-white shadow">
            BS
          </div>
          <div>
            <h1 className="text-lg font-bold tracking-tight flex items-center gap-2">
              Bima Saathi – Live Ops Console
              <span className="text-xs font-medium px-2 py-0.5 rounded bg-indigo-500/20 text-indigo-300 border border-indigo-500/30">
                Gemini Live Native Audio
              </span>
              <span className="text-xs font-medium px-2 py-0.5 rounded bg-slate-800 text-slate-400 border border-slate-700">
                SYNTHETIC MOCK DATA
              </span>
            </h1>
            {!demoMode && (
              <p className="text-xs text-slate-400">
                Real-Time AI Insurance Operations, Claim FNOL &amp; Frontline Copilot
              </p>
            )}
          </div>
        </div>

        <nav className="flex items-center gap-1 flex-wrap">
          {NAV.map((n) => (
            <button
              key={n.id}
              type="button"
              onClick={() => setPage(n.id)}
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition ${
                page === n.id
                  ? "bg-indigo-600 text-white"
                  : "text-slate-300 hover:bg-slate-800"
              }`}
            >
              {n.icon}
              {n.label}
            </button>
          ))}
        </nav>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setHealthOpen(true)}
            className="px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-semibold text-emerald-300 flex items-center gap-1.5"
          >
            <Activity className="w-3.5 h-3.5" />
            Health
          </button>
          <button
            type="button"
            onClick={() => setDemoMode((v) => !v)}
            title="Toggle Demo Mode (Ctrl+Shift+D)"
            className={`p-1.5 rounded-lg border text-xs ${
              demoMode
                ? "bg-indigo-600 border-indigo-500 text-white"
                : "bg-slate-800 border-slate-700 text-slate-300 hover:bg-slate-700"
            }`}
          >
            <Maximize2 className="w-4 h-4" />
          </button>
          <button
            type="button"
            onClick={() => setOperatorOpen((v) => !v)}
            title="Operator Side Panel (Ctrl+Shift+O)"
            className="p-1.5 rounded-lg bg-slate-800 border border-slate-700 text-slate-300 hover:bg-slate-700"
          >
            <Sliders className="w-4 h-4" />
          </button>
        </div>
      </header>

      <main className="flex-1 max-w-screen-2xl w-full mx-auto p-6 overflow-auto">
        {page === "groq" && <GroqCallScreen />}
        {page === "live" && <LiveCallScreen session={session} demoMode={demoMode} />}
        {page === "human" && <HumanConsole session={session} />}
        {page === "metrics" && <MetricsDashboard />}
        {page === "kb" && <KnowledgeAdmin />}
        {page === "evals" && <EvalsPage />}
        {page === "trust" && <TrustSafety />}
      </main>

      <HealthModal open={healthOpen} onClose={() => setHealthOpen(false)} />
      <DemoOperatorPanel
        open={operatorOpen}
        demoMode={demoMode}
        onToggleDemoMode={() => setDemoMode((v) => !v)}
        onClose={() => setOperatorOpen(false)}
        noiseVolume={session.noiseVolume}
        onNoiseChange={session.updateNoise}
        p50Ms={session.latencyStats.p50}
        p95Ms={session.latencyStats.p95}
      />
    </div>
  );
}

export default App;
