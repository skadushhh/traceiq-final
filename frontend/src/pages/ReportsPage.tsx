import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Download, ExternalLink, FileText, Printer } from "lucide-react";
import { api } from "../api/client";
import type { InvestigationRecord } from "../types";
import { AnalysisModeBadge, ReviewBadge, SimulatedTag } from "../components/Badges";

export const ReportsPage: React.FC = () => {
  const [investigations, setInvestigations] = useState<InvestigationRecord[]>([]);
  const [selected, setSelected] = useState<InvestigationRecord | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .listInvestigations()
      .then((list) => {
        setInvestigations(list);
        if (list.length > 0) setSelected(list[0]);
      })
      .finally(() => setLoading(false));
  }, []);

  const exportJson = (record: InvestigationRecord) => {
    const blob = new Blob([JSON.stringify(record, null, 2)], {
      type: "application/json",
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `traceiq-report-${record.id}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const printReport = () => {
    window.print();
  };

  return (
    <div className="space-y-6">
      <div className="no-print flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="text-2xl font-bold tracking-tight text-white">Investigation Reports</h1>
            <SimulatedTag />
          </div>
          <p className="mt-1 text-sm text-slate-400">
            Persisted investigation history with audit trails, engineer review decisions, JSON export, and printable post-incident reports.
          </p>
        </div>
        {selected && (
          <div className="flex items-center gap-2.5">
            <button
              onClick={() => exportJson(selected)}
              className="inline-flex items-center gap-2 rounded-xl border border-cyan-500/35 bg-cyan-500/15 px-3.5 py-2 text-xs font-semibold text-cyan-200 hover:bg-cyan-500/25"
            >
              <Download className="h-3.5 w-3.5" /> Export JSON
            </button>
            <button
              onClick={printReport}
              className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-900 px-3.5 py-2 text-xs font-semibold text-slate-200 hover:border-cyan-400"
            >
              <Printer className="h-3.5 w-3.5" /> Print Report
            </button>
          </div>
        )}
      </div>

      {loading ? (
        <div className="glass-card rounded-2xl p-10 text-center text-sm text-slate-400">
          Loading stored investigation history…
        </div>
      ) : investigations.length === 0 ? (
        <div className="glass-card rounded-2xl p-10 text-center text-sm text-slate-400">
          No completed investigations stored yet. Run one from AI Investigation.
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          {/* History List */}
          <div className="no-print glass-card rounded-2xl p-4 lg:col-span-4 space-y-2.5">
            <div className="px-1 text-xs font-semibold uppercase tracking-wider text-slate-400">
              History ({investigations.length})
            </div>
            {investigations.map((inv) => (
              <button
                key={inv.id}
                onClick={() => setSelected(inv)}
                className={`w-full rounded-xl border p-3.5 text-left transition ${
                  selected?.id === inv.id
                    ? "border-cyan-400 bg-cyan-500/10"
                    : "border-slate-800 bg-slate-950/60 hover:border-cyan-500/35"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono text-xs font-semibold text-cyan-300">{inv.id}</span>
                  <ReviewBadge status={inv.review.status} />
                </div>
                <div className="mt-1.5 text-xs font-semibold text-white line-clamp-2">
                  {inv.incident_title}
                </div>
                <div className="mt-2 flex items-center justify-between font-mono text-[10px] text-slate-400">
                  <span>{inv.incident_id}</span>
                  <span>{inv.duration_ms}ms</span>
                </div>
              </button>
            ))}
          </div>

          {/* Printable Detailed Report */}
          {selected && (
            <div className="glass-card rounded-2xl p-6 lg:col-span-8 space-y-5">
              <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-800 pb-4">
                <div>
                  <div className="flex items-center gap-2">
                    <FileText className="h-4 w-4 text-cyan-400" />
                    <span className="font-mono text-xs text-cyan-300">
                      TRACEIQ ROOT-CAUSE REPORT · {selected.id}
                    </span>
                  </div>
                  <h2 className="mt-1.5 text-xl font-bold text-white">
                    {selected.incident_title}
                  </h2>
                  <div className="mt-2 flex flex-wrap items-center gap-2">
                    <AnalysisModeBadge
                      mode={selected.analysis_mode}
                      label={selected.analysis_label}
                    />
                    <ReviewBadge status={selected.review.status} />
                    {selected.is_simulated_telemetry && <SimulatedTag compact />}
                  </div>
                </div>
                <Link
                  to={`/investigations?id=${selected.id}`}
                  className="no-print inline-flex items-center gap-1 rounded-lg border border-slate-700 px-3 py-1.5 text-xs text-cyan-300 hover:border-cyan-400"
                >
                  Open Interactive View <ExternalLink className="h-3.5 w-3.5" />
                </Link>
              </div>

              <div className="grid grid-cols-2 gap-3 text-xs sm:grid-cols-4">
                <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-3">
                  <div className="text-slate-400">Incident ID</div>
                  <div className="mt-0.5 font-mono font-semibold text-white">{selected.incident_id}</div>
                </div>
                <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-3">
                  <div className="text-slate-400">Model / Engine</div>
                  <div className="mt-0.5 font-mono text-cyan-300">{selected.model_used}</div>
                </div>
                <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-3">
                  <div className="text-slate-400">Duration</div>
                  <div className="mt-0.5 font-mono text-white">{selected.duration_ms}ms</div>
                </div>
                <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-3">
                  <div className="text-slate-400">Completed At</div>
                  <div className="mt-0.5 font-mono text-[11px] text-slate-300">{selected.completed_at}</div>
                </div>
              </div>

              <div>
                <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                  Executive Summary
                </h3>
                <p className="mt-1.5 text-sm leading-relaxed text-slate-200">
                  {selected.executive_summary}
                </p>
              </div>

              <div>
                <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                  Ranked Root-Cause Hypotheses
                </h3>
                <div className="mt-2 space-y-3">
                  {selected.hypotheses.map((hyp) => (
                    <div
                      key={hyp.id}
                      className="rounded-xl border border-slate-800 bg-slate-950/60 p-4 space-y-2"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="text-sm font-semibold text-white">
                          #{hyp.rank} {hyp.title}
                        </span>
                        <span className="font-mono text-xs font-bold text-cyan-300">
                          {Math.round(hyp.confidence_score * 100)}% ({hyp.affected_service})
                        </span>
                      </div>
                      <p className="text-xs text-slate-300">{hyp.explanation}</p>
                      <div className="font-mono text-[11px] text-cyan-300">
                        Supporting Evidence:{" "}
                        {hyp.supporting_evidence_ids.length > 0
                          ? hyp.supporting_evidence_ids.join(", ")
                          : "None verified"}
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-4 text-xs">
                <div className="font-semibold uppercase tracking-wider text-slate-400">
                  Engineer Review Audit Record
                </div>
                <div className="mt-2 grid grid-cols-1 gap-2 sm:grid-cols-2">
                  <div>
                    Status: <strong className="text-white capitalize">{selected.review.status.replace(/_/g, " ")}</strong>
                  </div>
                  <div>
                    Reviewer: <strong className="text-white">{selected.review.reviewer || "Pending"}</strong>
                  </div>
                  <div>
                    Confirmed Hypothesis:{" "}
                    <strong className="font-mono text-cyan-300">
                      {selected.review.confirmed_hypothesis_id || "—"}
                    </strong>
                  </div>
                  <div>
                    Reviewed At:{" "}
                    <span className="font-mono text-slate-300">{selected.review.reviewed_at || "—"}</span>
                  </div>
                </div>
                {selected.review.notes && (
                  <p className="mt-2 text-slate-300">Notes: {selected.review.notes}</p>
                )}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
