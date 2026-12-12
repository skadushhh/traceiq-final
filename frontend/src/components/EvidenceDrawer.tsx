import React from "react";
import { X, Clock, Server, Activity, Link2, Layers } from "lucide-react";
import type { EvidenceItem } from "../types";
import { EvidenceTypeBadge, SeverityBadge, SimulatedTag } from "./Badges";

interface EvidenceDrawerProps {
  item: EvidenceItem | null;
  onClose: () => void;
}

export const EvidenceDrawer: React.FC<EvidenceDrawerProps> = ({ item, onClose }) => {
  if (!item) return null;

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-black/70 backdrop-blur-sm">
      <div className="relative h-full w-full max-w-xl overflow-y-auto border-l border-cyan-500/25 bg-[#081022] p-6 shadow-2xl">
        <div className="flex items-start justify-between gap-4 border-b border-slate-800 pb-4">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-mono text-sm font-semibold text-cyan-300">{item.id}</span>
              <EvidenceTypeBadge type={item.evidence_type} />
              <SeverityBadge severity={item.severity} />
              {item.is_simulated && <SimulatedTag compact />}
            </div>
            <h3 className="mt-2 text-lg font-semibold text-white">{item.title}</h3>
          </div>
          <button
            onClick={onClose}
            className="rounded-lg border border-slate-700 bg-slate-900/70 p-2 text-slate-400 hover:border-cyan-500/40 hover:text-white"
            aria-label="Close evidence inspector"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="mt-5 space-y-5 text-sm">
          <div className="rounded-xl border border-slate-800 bg-navy-900/70 p-4">
            <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Observed Telemetry Summary
            </div>
            <p className="mt-1.5 leading-relaxed text-slate-200">{item.summary}</p>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-3">
              <div className="flex items-center gap-1.5 text-xs text-slate-400">
                <Server className="h-3.5 w-3.5 text-cyan-400" /> Service
              </div>
              <div className="mt-1 font-mono text-sm text-white">{item.service}</div>
            </div>
            <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-3">
              <div className="flex items-center gap-1.5 text-xs text-slate-400">
                <Clock className="h-3.5 w-3.5 text-cyan-400" /> Timestamp (UTC)
              </div>
              <div className="mt-1 font-mono text-xs text-slate-200">{item.timestamp}</div>
            </div>
            <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-3">
              <div className="flex items-center gap-1.5 text-xs text-slate-400">
                <Activity className="h-3.5 w-3.5 text-cyan-400" /> Incident
              </div>
              <div className="mt-1 font-mono text-sm text-blue-300">{item.incident_id}</div>
            </div>
            <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-3">
              <div className="flex items-center gap-1.5 text-xs text-slate-400">
                <Layers className="h-3.5 w-3.5 text-cyan-400" /> Source
              </div>
              <div className="mt-1 font-mono text-xs text-slate-300">{item.source}</div>
            </div>
          </div>

          {item.metric_name && (
            <div className="rounded-xl border border-cyan-500/20 bg-cyan-950/20 p-4">
              <div className="text-xs font-semibold uppercase tracking-wider text-cyan-300">
                Metric Observation
              </div>
              <div className="mt-2 grid grid-cols-3 gap-3 font-mono text-xs">
                <div>
                  <div className="text-slate-400">Name</div>
                  <div className="mt-0.5 text-white">{item.metric_name}</div>
                </div>
                <div>
                  <div className="text-slate-400">Observed</div>
                  <div className="mt-0.5 text-cyan-300 font-semibold">
                    {item.metric_value}
                    {item.metric_unit || ""}
                  </div>
                </div>
                <div>
                  <div className="text-slate-400">Baseline</div>
                  <div className="mt-0.5 text-slate-300">
                    {item.baseline_value !== null && item.baseline_value !== undefined
                      ? `${item.baseline_value}${item.metric_unit || ""}`
                      : "N/A"}
                  </div>
                </div>
              </div>
            </div>
          )}

          {item.trace_id && (
            <div className="rounded-xl border border-blue-500/20 bg-blue-950/20 p-4">
              <div className="text-xs font-semibold uppercase tracking-wider text-blue-300">
                Distributed Trace Span
              </div>
              <div className="mt-2 space-y-1.5 font-mono text-xs">
                <div>
                  <span className="text-slate-400">trace_id: </span>
                  <span className="text-slate-100 break-all">{item.trace_id}</span>
                </div>
                {item.span_id && (
                  <div>
                    <span className="text-slate-400">span_id: </span>
                    <span className="text-slate-100">{item.span_id}</span>
                  </div>
                )}
                {item.parent_span_id && (
                  <div>
                    <span className="text-slate-400">parent_span_id: </span>
                    <span className="text-slate-300">{item.parent_span_id}</span>
                  </div>
                )}
                {item.duration_ms !== null && item.duration_ms !== undefined && (
                  <div>
                    <span className="text-slate-400">duration_ms: </span>
                    <span className="text-amber-300 font-semibold">{item.duration_ms}ms</span>
                  </div>
                )}
              </div>
            </div>
          )}

          {item.linked_hypothesis_ids.length > 0 && (
            <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-4">
              <div className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-400">
                <Link2 className="h-3.5 w-3.5 text-cyan-400" /> Linked Investigation Hypotheses
              </div>
              <div className="mt-2 flex flex-wrap gap-2">
                {item.linked_hypothesis_ids.map((link) => (
                  <span
                    key={link}
                    className="rounded-md border border-cyan-500/30 bg-cyan-500/10 px-2.5 py-1 font-mono text-xs text-cyan-200"
                  >
                    {link}
                  </span>
                ))}
              </div>
            </div>
          )}

          <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-4">
            <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              OpenTelemetry Resource & Attributes
            </div>
            <pre className="mt-2 overflow-x-auto rounded-lg bg-[#040812] p-3 font-mono text-xs text-slate-300">
              {JSON.stringify(
                { otel_resource: item.otel_resource, attributes: item.attributes },
                null,
                2
              )}
            </pre>
          </div>
        </div>
      </div>
    </div>
  );
};
