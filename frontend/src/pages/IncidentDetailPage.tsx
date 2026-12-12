import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, BrainCircuit, Clock, Eye, Server } from "lucide-react";
import { api } from "../api/client";
import type { EvidenceItem, EvidenceType, IncidentDetail } from "../types";
import {
  EvidenceTypeBadge,
  ReviewBadge,
  SeverityBadge,
  SimulatedTag,
  StatusBadge,
} from "../components/Badges";
import { EvidenceDrawer } from "../components/EvidenceDrawer";

export const IncidentDetailPage: React.FC = () => {
  const { incidentId } = useParams<{ incidentId: string }>();
  const [incident, setIncident] = useState<IncidentDetail | null>(null);
  const [evidence, setEvidence] = useState<EvidenceItem[]>([]);
  const [activeTab, setActiveTab] = useState<"all" | EvidenceType>("all");
  const [selectedEvidence, setSelectedEvidence] = useState<EvidenceItem | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!incidentId) return;
    setLoading(true);
    setError(null);
    Promise.all([api.getIncident(incidentId), api.getIncidentEvidence(incidentId)])
      .then(([inc, ev]) => {
        setIncident(inc);
        setEvidence(ev);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load incident"))
      .finally(() => setLoading(false));
  }, [incidentId]);

  if (loading) {
    return (
      <div className="glass-card rounded-2xl p-10 text-center text-sm text-slate-400">
        Loading incident details and telemetry…
      </div>
    );
  }

  if (error || !incident) {
    return (
      <div className="glass-card rounded-2xl p-6 text-rose-300">
        <p className="font-semibold">Incident not found</p>
        <p className="mt-1 text-sm text-slate-400">{error}</p>
        <Link to="/incidents" className="mt-4 inline-block text-xs text-cyan-300 hover:underline">
          ← Back to Incidents
        </Link>
      </div>
    );
  }

  const filteredEvidence =
    activeTab === "all"
      ? evidence
      : evidence.filter((item) => item.evidence_type === activeTab);

  const inspectById = (id?: string | null) => {
    if (!id) return;
    const found = evidence.find((e) => e.id === id);
    if (found) setSelectedEvidence(found);
  };

  return (
    <div className="space-y-6">
      <Link
        to="/incidents"
        className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-400 hover:text-cyan-300"
      >
        <ArrowLeft className="h-3.5 w-3.5" /> Back to Incidents
      </Link>

      {/* Header Card */}
      <div className="glass-card rounded-2xl p-6">
        <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-start">
          <div className="space-y-2.5">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-mono text-sm font-semibold text-cyan-300">{incident.id}</span>
              <SeverityBadge severity={incident.severity} />
              <StatusBadge status={incident.status} />
              {incident.latest_review_status && <ReviewBadge status={incident.latest_review_status} />}
              {incident.is_simulated && <SimulatedTag compact />}
            </div>
            <h1 className="text-2xl font-bold text-white">{incident.title}</h1>
            <p className="text-sm text-slate-300">{incident.summary}</p>
            <p className="rounded-xl border border-amber-500/25 bg-amber-950/20 px-3.5 py-2 text-xs text-amber-200">
              <strong>Customer Impact:</strong> {incident.impact_statement}
            </p>
          </div>
          <Link
            to={`/investigations?incident=${incident.id}`}
            className="inline-flex shrink-0 items-center gap-2 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 px-4 py-2.5 text-xs font-semibold text-slate-950 shadow-glow hover:brightness-110"
          >
            <BrainCircuit className="h-4 w-4" /> Run AI Investigation
          </Link>
        </div>

        <div className="mt-5 grid grid-cols-1 gap-4 border-t border-slate-800 pt-5 md:grid-cols-3">
          <div>
            <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Primary & Affected Services
            </div>
            <div className="mt-2 flex flex-wrap gap-1.5">
              {incident.affected_services.map((svc) => (
                <span
                  key={svc}
                  className={`inline-flex items-center gap-1 rounded-md border px-2.5 py-1 font-mono text-xs ${
                    svc === incident.primary_service
                      ? "border-cyan-400/50 bg-cyan-500/15 text-cyan-200"
                      : "border-slate-700 bg-slate-900 text-slate-300"
                  }`}
                >
                  <Server className="h-3 w-3" /> {svc}
                </span>
              ))}
            </div>
          </div>

          <div>
            <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Observed Symptoms
            </div>
            <ul className="mt-2 space-y-1 text-xs text-slate-300">
              {incident.symptoms.map((sym, idx) => (
                <li key={idx} className="flex items-start gap-2">
                  <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-cyan-400" />
                  <span>{sym}</span>
                </li>
              ))}
            </ul>
          </div>

          <div className="space-y-1.5 text-xs">
            <div className="font-semibold uppercase tracking-wider text-slate-400">Timestamps</div>
            <div className="font-mono text-slate-300">Started: {incident.started_at}</div>
            <div className="font-mono text-slate-300">Detected: {incident.detected_at}</div>
            <div className="font-mono text-slate-400">Environment: {incident.environment}</div>
          </div>
        </div>
      </div>

      {/* Timeline + Telemetry */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="glass-card rounded-2xl p-5 lg:col-span-4">
          <h2 className="flex items-center gap-2 text-base font-semibold text-white">
            <Clock className="h-4 w-4 text-cyan-400" /> Incident Timeline
          </h2>
          <div className="mt-4 space-y-4 border-l border-cyan-500/25 pl-4">
            {incident.timeline.map((entry, idx) => (
              <div key={idx} className="relative">
                <span className="absolute -left-[21px] top-1.5 h-2.5 w-2.5 rounded-full border border-cyan-400 bg-navy-950" />
                <div className="font-mono text-[11px] text-slate-400">{entry.timestamp}</div>
                <div className="mt-0.5 text-sm font-semibold text-white">{entry.title}</div>
                <p className="text-xs text-slate-400">{entry.description}</p>
                <div className="mt-1.5 flex items-center gap-2">
                  <span className="font-mono text-[11px] text-cyan-300">{entry.service}</span>
                  {entry.evidence_id && (
                    <button
                      onClick={() => inspectById(entry.evidence_id)}
                      className="rounded border border-cyan-500/35 bg-cyan-500/10 px-2 py-0.5 font-mono text-[10px] text-cyan-200 hover:bg-cyan-500/20"
                    >
                      Inspect {entry.evidence_id}
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="glass-card rounded-2xl p-5 lg:col-span-8">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="text-base font-semibold text-white">
              Correlated Telemetry ({filteredEvidence.length})
            </h2>
            <div className="flex flex-wrap gap-1.5">
              {(["all", "log", "metric", "trace", "event"] as const).map((tab) => (
                <button
                  key={tab}
                  onClick={() => setActiveTab(tab)}
                  className={`rounded-lg px-3 py-1.5 font-mono text-xs uppercase transition ${
                    activeTab === tab
                      ? "border border-cyan-400/50 bg-cyan-500/15 text-cyan-200"
                      : "border border-slate-800 bg-slate-950/60 text-slate-400 hover:text-white"
                  }`}
                >
                  {tab}{" "}
                  {tab === "all"
                    ? `(${evidence.length})`
                    : `(${incident.evidence_breakdown[tab] || 0})`}
                </button>
              ))}
            </div>
          </div>

          <div className="mt-4 space-y-2.5">
            {filteredEvidence.map((item) => (
              <div
                key={item.id}
                onClick={() => setSelectedEvidence(item)}
                className="cursor-pointer rounded-xl border border-slate-800 bg-slate-950/70 p-3.5 transition hover:border-cyan-500/40"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-xs font-semibold text-cyan-300">{item.id}</span>
                    <EvidenceTypeBadge type={item.evidence_type} />
                    <SeverityBadge severity={item.severity} />
                    <span className="font-mono text-xs text-slate-400">{item.service}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-[11px] text-slate-500">{item.timestamp}</span>
                    <Eye className="h-3.5 w-3.5 text-cyan-400" />
                  </div>
                </div>
                <div className="mt-1.5 text-sm font-medium text-white">{item.title}</div>
                <p className="mt-1 text-xs text-slate-400">{item.summary}</p>
              </div>
            ))}
          </div>
        </div>
      </div>

      <EvidenceDrawer item={selectedEvidence} onClose={() => setSelectedEvidence(null)} />
    </div>
  );
};
