import React, { useEffect, useState } from "react";
import { AlertTriangle, Eye, FileText, Lock, RefreshCw, ShieldCheck } from "lucide-react";

interface AuditRow {
  audit_id: number;
  call_id: string | null;
  actor: string;
  action_type: string;
  target_id: string | null;
  details_masked: Record<string, unknown>;
  status: string;
  created_at: string;
}

export function TrustSafety() {
  const [audits, setAudits] = useState<AuditRow[]>([]);
  const [actionFilter, setActionFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");

  const loadAudit = async () => {
    const qs = new URLSearchParams();
    if (actionFilter) qs.set("action_type", actionFilter);
    if (statusFilter) qs.set("status", statusFilter);
    const r = await fetch(`/api/audit?${qs.toString()}`);
    if (r.ok) {
      const d = await r.json();
      setAudits(d.items || []);
    }
  };

  useEffect(() => {
    void loadAudit();
  }, [actionFilter, statusFilter]);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-xl font-bold flex items-center gap-2">
          <ShieldCheck className="w-6 h-6 text-emerald-400" />
          Trust, Safety &amp; Server-Side Guardrails
        </h2>
        <span className="text-xs px-3 py-1 rounded-full bg-emerald-500/15 text-emerald-300 border border-emerald-500/30">
          Enforced in Python tool layer (not prompt-only)
        </span>
      </div>

      {/* Guardrail Matrix */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4 space-y-2">
          <div className="font-bold text-sm flex items-center gap-2 text-indigo-300">
            <Lock className="w-4 h-4" /> Identity Verification Gate
          </div>
          <p className="text-xs text-slate-300">
            <code>get_policy</code>, <code>check_claim_status</code>,{" "}
            <code>get_renewal_quote</code>, and <code>propose_action</code> reject
            unverified sessions with <code>IDENTITY_NOT_VERIFIED</code>. Three failed
            attempts automatically trigger human escalation.
          </p>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4 space-y-2">
          <div className="font-bold text-sm flex items-center gap-2 text-amber-300">
            <Eye className="w-4 h-4" /> Server-Enforced Read-Back (2-Phase Write)
          </div>
          <p className="text-xs text-slate-300">
            Every mutation requires a single-use token from <code>propose_action</code>{" "}
            passed into <code>confirm_action</code> after caller confirmation.{" "}
            <code>undo_last_action</code> reverses writes within 120 seconds.
          </p>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4 space-y-2">
          <div className="font-bold text-sm flex items-center gap-2 text-rose-300">
            <AlertTriangle className="w-4 h-4" /> High-Value &amp; Lapsed Policy Rules
          </div>
          <p className="text-xs text-slate-300">
            Claims ≥ ₹1,00,000 or critical severity force{" "}
            <code>pending_approval</code> and auto-queue a supervisor handoff. Lapsed
            policies block claims (<code>POLICY_LAPSED</code>) and offer renewal.
          </p>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4 space-y-2">
          <div className="font-bold text-sm flex items-center gap-2 text-sky-300">
            <ShieldCheck className="w-4 h-4" /> PII Masking &amp; Prompt Injection Defense
          </div>
          <p className="text-xs text-slate-300">
            Phone numbers (<code>+91-XXXXXX1223</code>), policy numbers (
            <code>BS-MOT****01</code>), DOB years, and OTPs are redacted prior to
            persisting in <code>audit_log</code>.
          </p>
        </div>
      </div>

      {/* Live Audit Log Viewer */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h3 className="text-sm font-bold uppercase tracking-wider text-slate-300 flex items-center gap-2">
            <FileText className="w-4 h-4 text-purple-400" />
            Live Audit Log Viewer ({audits.length})
          </h3>
          <div className="flex items-center gap-2">
            <select
              value={actionFilter}
              onChange={(e) => setActionFilter(e.target.value)}
              className="rounded-lg bg-slate-950 border border-slate-700 px-2.5 py-1.5 text-xs text-slate-200"
            >
              <option value="">All Actions</option>
              <option value="verify_customer">verify_customer</option>
              <option value="propose_action">propose_action</option>
              <option value="confirm_action">confirm_action</option>
              <option value="undo_last_action">undo_last_action</option>
              <option value="escalate_to_human">escalate_to_human</option>
              <option value="search_knowledge">search_knowledge</option>
            </select>
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="rounded-lg bg-slate-950 border border-slate-700 px-2.5 py-1.5 text-xs text-slate-200"
            >
              <option value="">All Statuses</option>
              <option value="verified">verified</option>
              <option value="confirmed">confirmed</option>
              <option value="pending_confirmation">pending_confirmation</option>
              <option value="blocked_lapsed">blocked_lapsed</option>
              <option value="blocked_duplicate">blocked_duplicate</option>
              <option value="queued">queued</option>
            </select>
            <button
              type="button"
              onClick={() => void loadAudit()}
              className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700"
              title="Refresh"
            >
              <RefreshCw className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>

        <div className="overflow-x-auto max-h-96 overflow-y-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="border-b border-slate-800 text-slate-400">
                <th className="py-2 pr-3">Time</th>
                <th className="py-2 pr-3">Call ID</th>
                <th className="py-2 pr-3">Action</th>
                <th className="py-2 pr-3">Status</th>
                <th className="py-2 pr-3">Masked Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {audits.length === 0 ? (
                <tr>
                  <td colSpan={5} className="py-6 text-center text-slate-500">
                    Run a call or scenario to populate masked audit entries.
                  </td>
                </tr>
              ) : (
                audits.map((a) => (
                  <tr key={a.audit_id} className="text-slate-300">
                    <td className="py-2 pr-3 font-mono text-[11px] text-slate-400 whitespace-nowrap">
                      {a.created_at}
                    </td>
                    <td className="py-2 pr-3 font-mono">{a.call_id}</td>
                    <td className="py-2 pr-3 font-semibold text-indigo-300">
                      {a.action_type}
                    </td>
                    <td className="py-2 pr-3">
                      <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-200 font-mono text-[11px]">
                        {a.status}
                      </span>
                    </td>
                    <td className="py-2 pr-3 font-mono text-[11px] text-slate-400">
                      {JSON.stringify(a.details_masked)}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
