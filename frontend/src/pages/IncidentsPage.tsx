import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, BrainCircuit, Filter, Search, Server } from "lucide-react";
import { api } from "../api/client";
import type { IncidentSummary } from "../types";
import { ReviewBadge, SeverityBadge, SimulatedTag, StatusBadge } from "../components/Badges";

export const IncidentsPage: React.FC = () => {
  const [incidents, setIncidents] = useState<IncidentSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [severity, setSeverity] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [error, setError] = useState<string | null>(null);

  const fetchIncidents = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.listIncidents({
        search: search || undefined,
        severity: severity || undefined,
        status: statusFilter || undefined,
      });
      setIncidents(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to fetch incidents");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const timer = setTimeout(fetchIncidents, 180);
    return () => clearTimeout(timer);
  }, [search, severity, statusFilter]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="text-2xl font-bold tracking-tight text-white">Incidents</h1>
            <SimulatedTag />
          </div>
          <p className="mt-1 text-sm text-slate-400">
            Search, filter, inspect telemetry timelines, and launch evidence-backed root-cause investigations.
          </p>
        </div>
      </div>

      {/* Filters */}
      <div className="glass-card rounded-2xl p-4">
        <div className="grid grid-cols-1 gap-3 md:grid-cols-12">
          <div className="relative md:col-span-6">
            <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search by incident ID, title, service, or category…"
              className="w-full rounded-xl border border-slate-700/80 bg-slate-950/80 py-2.5 pl-10 pr-4 text-sm text-white placeholder-slate-500 focus:border-cyan-400 focus:outline-none"
            />
          </div>
          <div className="md:col-span-3">
            <div className="relative flex items-center">
              <Filter className="pointer-events-none absolute left-3 h-3.5 w-3.5 text-slate-400" />
              <select
                value={severity}
                onChange={(e) => setSeverity(e.target.value)}
                className="w-full rounded-xl border border-slate-700/80 bg-slate-950/80 py-2.5 pl-9 pr-3 text-sm text-slate-200 focus:border-cyan-400 focus:outline-none"
              >
                <option value="">All Severities</option>
                <option value="critical">Critical</option>
                <option value="high">High</option>
                <option value="medium">Medium</option>
                <option value="low">Low</option>
              </select>
            </div>
          </div>
          <div className="md:col-span-3">
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="w-full rounded-xl border border-slate-700/80 bg-slate-950/80 px-3.5 py-2.5 text-sm text-slate-200 focus:border-cyan-400 focus:outline-none"
            >
              <option value="">All Statuses</option>
              <option value="active">Active</option>
              <option value="investigating">Investigating</option>
              <option value="mitigated">Mitigated</option>
              <option value="resolved">Resolved</option>
            </select>
          </div>
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-950/30 p-4 text-sm text-rose-200">
          {error}
        </div>
      )}

      {loading ? (
        <div className="glass-card rounded-2xl p-10 text-center text-sm text-slate-400">
          Loading incidents…
        </div>
      ) : incidents.length === 0 ? (
        <div className="glass-card rounded-2xl p-10 text-center text-sm text-slate-400">
          No incidents match the active filters.
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4">
          {incidents.map((inc) => (
            <div
              key={inc.id}
              className="glass-card glass-card-hover rounded-2xl p-5"
            >
              <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-center">
                <div className="space-y-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-xs font-semibold text-cyan-300">{inc.id}</span>
                    <SeverityBadge severity={inc.severity} />
                    <StatusBadge status={inc.status} />
                    <span className="rounded-md border border-slate-700 bg-slate-900 px-2 py-0.5 text-xs text-slate-300">
                      {inc.category}
                    </span>
                    {inc.latest_review_status && <ReviewBadge status={inc.latest_review_status} />}
                  </div>

                  <Link
                    to={`/incidents/${inc.id}`}
                    className="block text-lg font-semibold text-white hover:text-cyan-300"
                  >
                    {inc.title}
                  </Link>
                  <p className="text-sm text-slate-400">{inc.summary}</p>

                  <div className="flex flex-wrap items-center gap-4 pt-1 text-xs text-slate-400">
                    <span className="inline-flex items-center gap-1.5 font-mono text-slate-200">
                      <Server className="h-3.5 w-3.5 text-cyan-400" />
                      {inc.primary_service}
                    </span>
                    <span>Affected: {inc.affected_services.join(", ")}</span>
                    <span className="font-mono">{inc.evidence_count} evidence items</span>
                    <span className="font-mono">{inc.investigation_count} investigation(s)</span>
                    <span className="font-mono text-slate-500">Started {inc.started_at}</span>
                  </div>
                </div>

                <div className="flex shrink-0 flex-wrap items-center gap-2.5">
                  <Link
                    to={`/incidents/${inc.id}`}
                    className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700 bg-slate-900/80 px-3.5 py-2 text-xs font-medium text-slate-200 hover:border-cyan-500/40 hover:text-white"
                  >
                    Inspect Details <ArrowRight className="h-3.5 w-3.5" />
                  </Link>
                  <Link
                    to={`/investigations?incident=${inc.id}`}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 px-3.5 py-2 text-xs font-semibold text-slate-950 shadow-glow hover:brightness-110"
                  >
                    <BrainCircuit className="h-3.5 w-3.5" /> Investigate
                  </Link>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
