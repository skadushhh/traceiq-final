import React from "react";
import type {
  AnalysisMode,
  EvidenceType,
  IncidentStatus,
  ReviewStatus,
  ServiceHealthStatus,
  Severity,
} from "../types";

export const SeverityBadge: React.FC<{ severity: Severity | string }> = ({ severity }) => {
  const s = severity.toLowerCase();
  const styles: Record<string, string> = {
    critical: "bg-rose-500/15 text-rose-300 border-rose-500/40",
    high: "bg-amber-500/15 text-amber-300 border-amber-500/40",
    medium: "bg-sky-500/15 text-sky-300 border-sky-500/40",
    low: "bg-emerald-500/15 text-emerald-300 border-emerald-500/40",
    error: "bg-rose-500/15 text-rose-300 border-rose-500/40",
    warn: "bg-amber-500/15 text-amber-300 border-amber-500/40",
    info: "bg-cyan-500/15 text-cyan-300 border-cyan-500/40",
  };
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium uppercase tracking-wider ${
        styles[s] || "bg-slate-700/40 text-slate-300 border-slate-600/40"
      }`}
    >
      <span
        className={`h-1.5 w-1.5 rounded-full ${
          s === "critical" || s === "error"
            ? "bg-rose-400"
            : s === "high" || s === "warn"
            ? "bg-amber-400"
            : s === "medium"
            ? "bg-sky-400"
            : "bg-emerald-400"
        }`}
      />
      {severity}
    </span>
  );
};

export const StatusBadge: React.FC<{ status: IncidentStatus | ServiceHealthStatus | string }> = ({
  status,
}) => {
  const s = status.toLowerCase();
  const map: Record<string, string> = {
    active: "bg-rose-500/15 text-rose-300 border-rose-500/35",
    investigating: "bg-cyan-500/15 text-cyan-200 border-cyan-400/35",
    mitigated: "bg-amber-500/15 text-amber-200 border-amber-400/35",
    resolved: "bg-emerald-500/15 text-emerald-300 border-emerald-500/35",
    healthy: "bg-emerald-500/15 text-emerald-300 border-emerald-500/35",
    degraded: "bg-amber-500/15 text-amber-300 border-amber-500/35",
    critical: "bg-rose-500/15 text-rose-300 border-rose-500/35",
  };
  return (
    <span
      className={`inline-flex items-center rounded-md border px-2 py-0.5 text-xs font-medium capitalize ${
        map[s] || "bg-slate-800 text-slate-300 border-slate-700"
      }`}
    >
      {status.replace(/_/g, " ")}
    </span>
  );
};

export const ReviewBadge: React.FC<{ status?: ReviewStatus | null }> = ({ status }) => {
  const val = status || "pending";
  const map: Record<ReviewStatus, { cls: string; label: string }> = {
    pending: { cls: "bg-slate-700/40 text-slate-300 border-slate-600/50", label: "Pending Review" },
    confirmed: { cls: "bg-emerald-500/15 text-emerald-300 border-emerald-500/40", label: "Confirmed" },
    rejected: { cls: "bg-rose-500/15 text-rose-300 border-rose-500/40", label: "Rejected" },
    further_investigation: {
      cls: "bg-amber-500/15 text-amber-300 border-amber-500/40",
      label: "Needs Further Investigation",
    },
  };
  return (
    <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium ${map[val].cls}`}>
      {map[val].label}
    </span>
  );
};

export const AnalysisModeBadge: React.FC<{ mode: AnalysisMode; label?: string }> = ({ mode, label }) => {
  if (mode === "gemini_ai") {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full border border-blue-400/40 bg-blue-500/15 px-2.5 py-0.5 text-xs font-medium text-blue-200">
        <span className="h-1.5 w-1.5 rounded-full bg-cyan-400" />
        {label || "Gemini AI Hypotheses"}
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1.5 rounded-full border border-indigo-400/40 bg-indigo-500/15 px-2.5 py-0.5 text-xs font-medium text-indigo-200">
      <span className="h-1.5 w-1.5 rounded-full bg-indigo-400" />
      {label || "Deterministic Fallback"}
    </span>
  );
};

export const EvidenceTypeBadge: React.FC<{ type: EvidenceType }> = ({ type }) => {
  const styles: Record<EvidenceType, string> = {
    log: "bg-violet-500/15 text-violet-200 border-violet-500/35",
    metric: "bg-cyan-500/15 text-cyan-200 border-cyan-500/35",
    trace: "bg-blue-500/15 text-blue-200 border-blue-500/35",
    event: "bg-amber-500/15 text-amber-200 border-amber-500/35",
  };
  return (
    <span className={`inline-flex items-center rounded border px-2 py-0.5 font-mono text-[11px] uppercase ${styles[type]}`}>
      {type}
    </span>
  );
};

export const SimulatedTag: React.FC<{ compact?: boolean }> = ({ compact }) => (
  <span
    title="Clearly labeled simulated OpenTelemetry demo data"
    className="inline-flex items-center gap-1 rounded border border-cyan-500/30 bg-cyan-950/60 px-2 py-0.5 font-mono text-[10px] font-medium uppercase tracking-wider text-cyan-300"
  >
    {compact ? "SIMULATED" : "SIMULATED DEMO DATA"}
  </span>
);
