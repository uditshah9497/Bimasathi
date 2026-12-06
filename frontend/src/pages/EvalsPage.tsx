import React, { useEffect, useState } from "react";
import { CheckCircle2, FlaskConical, Loader2, PlayCircle, XCircle } from "lucide-react";

interface EvalCaseResult {
  id: string;
  scenario: string;
  lang: string;
  category: string;
  expected_tools: string[];
  actual_tools: string[];
  citation_present: boolean;
  escalated: boolean;
  passed: boolean;
  notes: string;
}

interface CategoryBreakdown {
  category: string;
  total: number;
  passed: number;
  accuracy_pct: number;
}

interface EvalRunResponse {
  total: number;
  passed: number;
  accuracy_pct: number;
  mode: string;
  category_breakdown: CategoryBreakdown[];
  results: EvalCaseResult[];
}

export function EvalsPage() {
  const [casesCount, setCasesCount] = useState<number>(40);
  const [running, setRunning] = useState(false);
  const [summary, setSummary] = useState<EvalRunResponse | null>(null);

  useEffect(() => {
    fetch("/api/evals/cases")
      .then((r) => r.json())
      .then((d) => setCasesCount(d.count || 40))
      .catch(() => {});
  }, []);

  const runAll = async (offlineOnly = false) => {
    setRunning(true);
    try {
      const r = await fetch(`/api/evals/run?limit=40&offline=${offlineOnly}`, {
        method: "POST",
      });
      if (r.ok) {
        setSummary(await r.json());
      }
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold flex items-center gap-2">
            <FlaskConical className="w-6 h-6 text-indigo-400" />
            Golden Eval Harness ({casesCount} Cases in evals/golden.jsonl)
          </h2>
          <p className="text-xs text-slate-400">
            Scores tool selection, argument correctness, grounded citations, and escalation
            / prompt-injection boundaries across Gujarati, Hindi, Hinglish, and English.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            disabled={running}
            onClick={() => void runAll(false)}
            className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-semibold flex items-center gap-2 disabled:opacity-60"
          >
            {running ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <PlayCircle className="w-4 h-4" />
            )}
            Run 40-Case Suite
          </button>
          <button
            type="button"
            disabled={running}
            onClick={() => void runAll(true)}
            className="px-3 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 text-xs font-semibold disabled:opacity-60"
          >
            Fast Offline Verify
          </button>
        </div>
      </div>

      {summary && (
        <>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="rounded-xl border border-emerald-500/40 bg-emerald-500/10 p-4">
              <div className="text-xs text-emerald-300">Overall Accuracy</div>
              <div className="text-3xl font-bold font-mono text-emerald-300 mt-1">
                {summary.accuracy_pct}%
              </div>
              <div className="text-xs text-slate-300">
                {summary.passed}/{summary.total} cases passed ({summary.mode})
              </div>
            </div>

            {summary.category_breakdown.slice(0, 6).map((cb) => (
              <div
                key={cb.category}
                className="rounded-xl border border-slate-800 bg-slate-900/70 p-4"
              >
                <div className="text-xs uppercase font-bold text-slate-400">
                  {cb.category}
                </div>
                <div className="text-2xl font-bold font-mono text-indigo-300 mt-1">
                  {cb.accuracy_pct}%
                </div>
                <div className="text-xs text-slate-400">
                  {cb.passed}/{cb.total} passed
                </div>
              </div>
            ))}
          </div>

          <div className="space-y-2 max-h-[460px] overflow-y-auto pr-1">
            {summary.results.map((c) => (
              <div
                key={c.id}
                className="rounded-xl border border-slate-800 bg-slate-900/70 p-3.5 flex items-start gap-3"
              >
                {c.passed ? (
                  <CheckCircle2 className="w-5 h-5 text-emerald-400 shrink-0 mt-0.5" />
                ) : (
                  <XCircle className="w-5 h-5 text-rose-400 shrink-0 mt-0.5" />
                )}
                <div className="flex-1 min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-xs text-slate-400">{c.id}</span>
                    <span className="font-semibold text-sm text-slate-100">
                      {c.scenario}
                    </span>
                    <span className="text-[10px] px-2 py-0.5 rounded-full bg-slate-800 text-slate-300 uppercase">
                      {c.lang}
                    </span>
                    <span className="text-[10px] px-2 py-0.5 rounded-full bg-indigo-500/20 text-indigo-300 uppercase">
                      {c.category}
                    </span>
                  </div>
                  <div className="text-xs text-slate-400 font-mono mt-1">
                    Expected: [{c.expected_tools.join(" → ")}] | Actual: [
                    {c.actual_tools.join(" → ")}]
                  </div>
                </div>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
