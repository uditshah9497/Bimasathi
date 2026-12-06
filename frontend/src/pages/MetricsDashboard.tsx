import React, { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  Cell,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Calculator, Save, Sparkles } from "lucide-react";

const COLORS = ["#6366f1", "#22d3ee", "#f59e0b", "#34d399", "#f43f5e", "#a78bfa", "#fb923c"];

interface MetricsResponse {
  total_calls: number;
  containment_pct: number;
  fcr_pct: number;
  avg_wait_seconds: number;
  avg_handle_seconds: number;
  p50_latency_ms: number;
  p95_latency_ms: number;
  avg_cost_inr: number;
  language_distribution: { language: string; count: number }[];
  intent_distribution: { intent: string; count: number }[];
  sentiment_trend: { date: string; avg_sentiment: number; calls: number }[];
  pricing: {
    human_agent_cost_per_call_inr: number;
    usd_to_inr: number;
    price_live_text_input_per_1m: number;
    price_live_audio_input_per_1m: number;
    price_live_text_output_per_1m: number;
    price_live_audio_output_per_1m: number;
  };
}

interface InsightsResponse {
  clusters: { theme: string; count: number; quotes: string[] }[];
  qa_averages: { empathy: number; accuracy: number; compliance: number };
}

export function MetricsDashboard() {
  const [m, setM] = useState<MetricsResponse | null>(null);
  const [insights, setInsights] = useState<InsightsResponse | null>(null);

  const [monthlyCalls, setMonthlyCalls] = useState(5000);
  const [containment, setContainment] = useState(82);
  const [humanCost, setHumanCost] = useState(145);

  const [audioInPrice, setAudioInPrice] = useState(3.0);
  const [audioOutPrice, setAudioOutPrice] = useState(12.0);
  const [savingPrice, setSavingPrice] = useState(false);

  const loadAll = async () => {
    const [rM, rI] = await Promise.all([fetch("/api/metrics"), fetch("/api/insights")]);
    if (rM.ok) {
      const dm = (await rM.json()) as MetricsResponse;
      setM(dm);
      setContainment(Math.round(dm.containment_pct || 82));
      setHumanCost(dm.pricing?.human_agent_cost_per_call_inr || 145);
      setAudioInPrice(dm.pricing?.price_live_audio_input_per_1m || 3.0);
      setAudioOutPrice(dm.pricing?.price_live_audio_output_per_1m || 12.0);
    }
    if (rI.ok) {
      setInsights(await rI.json());
    }
  };

  useEffect(() => {
    void loadAll();
  }, []);

  const savePricing = async () => {
    setSavingPrice(true);
    await fetch("/api/settings/pricing", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        human_agent_cost_per_call_inr: humanCost,
        price_live_audio_input_per_1m: audioInPrice,
        price_live_audio_output_per_1m: audioOutPrice,
      }),
    });
    await loadAll();
    setSavingPrice(false);
  };

  if (!m) {
    return <div className="p-8 text-slate-400">Loading real &amp; seeded metrics...</div>;
  }

  const aiHandled = Math.round((monthlyCalls * containment) / 100);
  const humanHandled = monthlyCalls - aiHandled;
  const baselineCost = monthlyCalls * humanCost;
  const blendedCost = aiHandled * m.avg_cost_inr + humanHandled * humanCost;
  const monthlySavings = Math.max(0, baselineCost - blendedCost);

  const comparisonData = [
    { name: "All Human", cost: Math.round(baselineCost) },
    { name: "Bima Saathi AI + Human", cost: Math.round(blendedCost) },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-xl font-bold">Metrics, Cost Estimator &amp; ROI</h2>
        <span className="text-xs px-2.5 py-1 rounded-full bg-amber-500/15 text-amber-300 border border-amber-500/30">
          Estimates computed from usage_metadata tokens + seeded synthetic history
        </span>
      </div>

      {/* KPI Grid */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        {[
          { label: "Total Calls (Seeded + Live)", value: m.total_calls },
          { label: "Containment Rate", value: `${m.containment_pct}%` },
          { label: "First-Contact Resolution (FCR)", value: `${m.fcr_pct}%` },
          { label: "Est. Cost / Resolved Call", value: `₹${m.avg_cost_inr.toFixed(2)}` },
          { label: "Avg Wait Time", value: `${m.avg_wait_seconds} s` },
          { label: "Avg Handle Time", value: `${m.avg_handle_seconds} s` },
          { label: "p50 Turn Latency", value: `${m.p50_latency_ms} ms` },
          { label: "p95 Turn Latency", value: `${m.p95_latency_ms} ms` },
        ].map((k) => (
          <div
            key={k.label}
            className="rounded-xl border border-slate-800 bg-slate-900/70 p-4"
          >
            <div className="text-xs text-slate-400">{k.label}</div>
            <div className="text-2xl font-bold font-mono text-indigo-300 mt-1">
              {k.value}
            </div>
          </div>
        ))}
      </div>

      {/* Distribution & Sentiment Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <h4 className="text-sm font-semibold mb-2">Language Coverage</h4>
          <ResponsiveContainer width="100%" height={200}>
            <PieChart>
              <Pie
                data={m.language_distribution}
                dataKey="count"
                nameKey="language"
                outerRadius={72}
                label={({ language }) => language}
              >
                {m.language_distribution.map((_, i) => (
                  <Cell key={i} fill={COLORS[i % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <h4 className="text-sm font-semibold mb-2">Intent Distribution</h4>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={m.intent_distribution}>
              <XAxis dataKey="intent" tick={{ fontSize: 10, fill: "#94a3b8" }} />
              <YAxis tick={{ fontSize: 10, fill: "#94a3b8" }} />
              <Tooltip />
              <Bar dataKey="count" fill="#6366f1" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <h4 className="text-sm font-semibold mb-2">Sentiment Trend</h4>
          <ResponsiveContainer width="100%" height={200}>
            <LineChart data={m.sentiment_trend}>
              <XAxis dataKey="date" tick={{ fontSize: 9, fill: "#94a3b8" }} />
              <YAxis domain={[-1, 1]} tick={{ fontSize: 10, fill: "#94a3b8" }} />
              <Tooltip />
              <Line
                type="monotone"
                dataKey="avg_sentiment"
                stroke="#34d399"
                strokeWidth={2}
                dot={false}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* ROI Calculator + Editable Pricing */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-7 rounded-2xl border border-slate-800 bg-slate-900/70 p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold uppercase tracking-wider text-slate-300 flex items-center gap-2">
              <Calculator className="w-4 h-4 text-emerald-400" />
              ROI Calculator (Human vs Bima Saathi Estimate)
            </h3>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-xs">
            <label className="space-y-1">
              <div className="text-slate-400">Monthly Call Volume: {monthlyCalls}</div>
              <input
                type="range"
                min={500}
                max={50000}
                step={500}
                value={monthlyCalls}
                onChange={(e) => setMonthlyCalls(Number(e.target.value))}
                className="w-full accent-indigo-500"
              />
            </label>
            <label className="space-y-1">
              <div className="text-slate-400">Containment %: {containment}%</div>
              <input
                type="range"
                min={20}
                max={95}
                value={containment}
                onChange={(e) => setContainment(Number(e.target.value))}
                className="w-full accent-emerald-500"
              />
            </label>
            <label className="space-y-1">
              <div className="text-slate-400">Human Cost / Call (₹)</div>
              <input
                type="number"
                value={humanCost}
                onChange={(e) => setHumanCost(Number(e.target.value))}
                className="w-full rounded-lg bg-slate-950 border border-slate-700 px-2.5 py-1.5 font-mono text-slate-100"
              />
            </label>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-center">
            <div className="rounded-xl bg-slate-950/70 border border-slate-800 p-3">
              <div className="text-[11px] text-slate-400">AI Contained Calls</div>
              <div className="text-lg font-bold font-mono text-indigo-300">
                {aiHandled.toLocaleString()}
              </div>
            </div>
            <div className="rounded-xl bg-slate-950/70 border border-slate-800 p-3">
              <div className="text-[11px] text-slate-400">Human Baseline</div>
              <div className="text-lg font-bold font-mono text-slate-300">
                ₹{Math.round(baselineCost).toLocaleString()}
              </div>
            </div>
            <div className="rounded-xl bg-slate-950/70 border border-slate-800 p-3">
              <div className="text-[11px] text-slate-400">Blended AI Cost</div>
              <div className="text-lg font-bold font-mono text-sky-300">
                ₹{Math.round(blendedCost).toLocaleString()}
              </div>
            </div>
            <div className="rounded-xl bg-emerald-500/10 border border-emerald-500/30 p-3">
              <div className="text-[11px] text-emerald-300">Monthly Savings</div>
              <div className="text-lg font-bold font-mono text-emerald-300">
                ₹{Math.round(monthlySavings).toLocaleString()}
              </div>
            </div>
          </div>

          <ResponsiveContainer width="100%" height={150}>
            <BarChart data={comparisonData} layout="vertical">
              <XAxis type="number" tick={{ fontSize: 10, fill: "#94a3b8" }} />
              <YAxis dataKey="name" type="category" width={150} tick={{ fontSize: 11, fill: "#cbd5e1" }} />
              <Tooltip />
              <Bar dataKey="cost" fill="#34d399" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Editable Pricing + Insights */}
        <div className="lg:col-span-5 space-y-4">
          <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 space-y-3 text-xs">
            <h3 className="text-sm font-bold uppercase tracking-wider text-slate-300">
              Editable Rate Settings (Estimates)
            </h3>
            <div className="grid grid-cols-2 gap-3">
              <label className="space-y-1">
                <span className="text-slate-400">Audio In ($/1M tok)</span>
                <input
                  type="number"
                  step="0.1"
                  value={audioInPrice}
                  onChange={(e) => setAudioInPrice(Number(e.target.value))}
                  className="w-full rounded-lg bg-slate-950 border border-slate-700 px-2.5 py-1.5 font-mono"
                />
              </label>
              <label className="space-y-1">
                <span className="text-slate-400">Audio Out ($/1M tok)</span>
                <input
                  type="number"
                  step="0.1"
                  value={audioOutPrice}
                  onChange={(e) => setAudioOutPrice(Number(e.target.value))}
                  className="w-full rounded-lg bg-slate-950 border border-slate-700 px-2.5 py-1.5 font-mono"
                />
              </label>
            </div>
            <button
              type="button"
              onClick={() => void savePricing()}
              disabled={savingPrice}
              className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white font-semibold flex items-center gap-1.5"
            >
              <Save className="w-3.5 h-3.5" />
              {savingPrice ? "Recalculating..." : "Apply & Recalculate Costs"}
            </button>
          </div>

          {insights && (
            <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 space-y-3">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-bold uppercase tracking-wider text-purple-300 flex items-center gap-1.5">
                  <Sparkles className="w-4 h-4" />
                  Post-Call Insights Clusters
                </h3>
                <span className="text-[11px] font-mono text-slate-400">
                  QA {insights.qa_averages.accuracy}/5
                </span>
              </div>
              <div className="space-y-2">
                {insights.clusters.map((cl) => (
                  <div
                    key={cl.theme}
                    className="rounded-xl bg-slate-950/70 border border-slate-800 p-3 text-xs space-y-1"
                  >
                    <div className="flex items-center justify-between font-semibold text-slate-200">
                      <span>{cl.theme}</span>
                      <span className="font-mono text-indigo-300">
                        {cl.count} calls
                      </span>
                    </div>
                    <p className="text-slate-400 italic">&quot;{cl.quotes[0]}&quot;</p>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
