import React from "react";

interface LatencyBadgeProps {
  latestMs: number | null;
  p50Ms: number | null;
  p95Ms: number | null;
  samples: number[];
}

export const LatencyBadge: React.FC<LatencyBadgeProps> = ({
  latestMs,
  p50Ms,
  p95Ms,
  samples,
}) => {
  let colorClass =
    "bg-slate-800 text-slate-300 border-slate-700";
  let tierLabel = "Waiting";

  if (latestMs !== null) {
    if (latestMs < 1000) {
      colorClass =
        "bg-emerald-500/15 text-emerald-300 border-emerald-500/40";
      tierLabel = "Fast (<1s)";
    } else if (latestMs < 1500) {
      colorClass =
        "bg-amber-500/15 text-amber-300 border-amber-500/40";
      tierLabel = "Moderate (<1.5s)";
    } else {
      colorClass =
        "bg-rose-500/15 text-rose-300 border-rose-500/40";
      tierLabel = "Slow (>=1.5s)";
    }
  }

  const maxVal = Math.max(1500, ...samples, 1);

  return (
    <div
      data-testid="latency-badge"
      className={`rounded-xl border px-4 py-3 ${colorClass}`}
    >
      <div className="flex items-center justify-between gap-4">
        <div>
          <div className="text-xs uppercase tracking-wider opacity-80 font-semibold">
            Response Latency
          </div>
          <div className="text-3xl font-bold font-mono mt-0.5">
            {latestMs !== null ? `${latestMs} ms` : "— ms"}
          </div>
        </div>
        <div className="text-right text-xs font-mono space-y-1">
          <div className="font-sans font-semibold">{tierLabel}</div>
          <div>p50: {p50Ms !== null ? `${p50Ms} ms` : "—"}</div>
          <div>p95: {p95Ms !== null ? `${p95Ms} ms` : "—"}</div>
        </div>
      </div>

      {samples.length > 0 && (
        <div className="mt-3 flex items-end gap-1 h-8">
          {samples.slice(-24).map((val, idx) => {
            const pct = Math.max(12, Math.min(100, Math.round((val / maxVal) * 100)));
            const barColor =
              val < 1000
                ? "bg-emerald-400"
                : val < 1500
                ? "bg-amber-400"
                : "bg-rose-400";
            return (
              <div
                key={idx}
                title={`${val} ms`}
                className={`flex-1 rounded-t ${barColor} opacity-85`}
                style={{ height: `${pct}%` }}
              />
            );
          })}
        </div>
      )}
    </div>
  );
};
