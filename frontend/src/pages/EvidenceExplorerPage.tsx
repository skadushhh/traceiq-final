import React, { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { Eye, Link2, Search } from "lucide-react";
import { api } from "../api/client";
import type { EvidenceItem, IncidentSummary } from "../types";
import { EvidenceTypeBadge, SeverityBadge, SimulatedTag } from "../components/Badges";
import { EvidenceDrawer } from "../components/EvidenceDrawer";

export const EvidenceExplorerPage: React.FC = () => {
  const [evidence, setEvidence] = useState<EvidenceItem[]>([]);
  const [incidents, setIncidents] = useState<IncidentSummary[]>([]);
  const [search, setSearch] = useState("");
  const [typeFilter, setTypeFilter] = useState("");
  const [serviceFilter, setServiceFilter] = useState("");
  const [incidentFilter, setIncidentFilter] = useState("");
  const [selected, setSelected] = useState<EvidenceItem | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.listIncidents().then(setIncidents).catch(() => {});
  }, []);

  useEffect(() => {
    const timer = setTimeout(async () => {
      setLoading(true);
      try {
        const items = await api.listAllEvidence({
          incident_id: incidentFilter || undefined,
          type: typeFilter || undefined,
          service: serviceFilter || undefined,
          search: search || undefined,
        });
        setEvidence(items);
      } finally {
        setLoading(false);
      }
    }, 180);
    return () => clearTimeout(timer);
  }, [incidentFilter, typeFilter, serviceFilter, search]);

  const serviceOptions = useMemo(() => {
    const set = new Set<string>();
    incidents.forEach((i) => {
      set.add(i.primary_service);
      i.affected_services.forEach((s) => set.add(s));
    });
    return Array.from(set).sort();
  }, [incidents]);

  return (
    <div className="space-y-6">
      <div>
        <div className="flex flex-wrap items-center gap-2.5">
          <h1 className="text-2xl font-bold tracking-tight text-white">Evidence Explorer</h1>
          <SimulatedTag />
        </div>
        <p className="mt-1 text-sm text-slate-400">
          Inspect OpenTelemetry logs, metrics, distributed trace spans, and system events with direct links to investigation hypotheses.
        </p>
      </div>

      {/* Filters */}
      <div className="glass-card rounded-2xl p-4">
        <div className="grid grid-cols-1 gap-3 md:grid-cols-12">
          <div className="relative md:col-span-4">
            <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search evidence ID, trace ID, message, metric…"
              className="w-full rounded-xl border border-slate-700/80 bg-slate-950/80 py-2.5 pl-10 pr-4 text-sm text-white placeholder-slate-500 focus:border-cyan-400 focus:outline-none"
            />
          </div>

          <div className="md:col-span-2">
            <select
              value={typeFilter}
              onChange={(e) => setTypeFilter(e.target.value)}
              className="w-full rounded-xl border border-slate-700/80 bg-slate-950/80 px-3 py-2.5 text-sm text-slate-200 focus:border-cyan-400 focus:outline-none"
            >
              <option value="">All Signals</option>
              <option value="log">Logs</option>
              <option value="metric">Metrics</option>
              <option value="trace">Traces</option>
              <option value="event">Events</option>
            </select>
          </div>

          <div className="md:col-span-3">
            <select
              value={serviceFilter}
              onChange={(e) => setServiceFilter(e.target.value)}
              className="w-full rounded-xl border border-slate-700/80 bg-slate-950/80 px-3 py-2.5 text-sm text-slate-200 focus:border-cyan-400 focus:outline-none"
            >
              <option value="">All Services</option>
              {serviceOptions.map((svc) => (
                <option key={svc} value={svc}>
                  {svc}
                </option>
              ))}
            </select>
          </div>

          <div className="md:col-span-3">
            <select
              value={incidentFilter}
              onChange={(e) => setIncidentFilter(e.target.value)}
              className="w-full rounded-xl border border-slate-700/80 bg-slate-950/80 px-3 py-2.5 text-sm text-slate-200 focus:border-cyan-400 focus:outline-none"
            >
              <option value="">All Incidents</option>
              {incidents.map((inc) => (
                <option key={inc.id} value={inc.id}>
                  {inc.id} · {inc.primary_service}
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {/* Table */}
      <div className="glass-card overflow-hidden rounded-2xl">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-800 bg-slate-950/80 font-mono uppercase tracking-wider text-slate-400">
              <tr>
                <th className="px-4 py-3">Evidence ID</th>
                <th className="px-4 py-3">Type</th>
                <th className="px-4 py-3">Timestamp (UTC)</th>
                <th className="px-4 py-3">Service</th>
                <th className="px-4 py-3">Observation</th>
                <th className="px-4 py-3">Linked Hypotheses</th>
                <th className="px-4 py-3 text-right">Inspect</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/80">
              {loading ? (
                <tr>
                  <td colSpan={7} className="px-4 py-10 text-center text-slate-400">
                    Querying OpenTelemetry evidence store…
                  </td>
                </tr>
              ) : evidence.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-4 py-10 text-center text-slate-400">
                    No evidence records match the selected filters.
                  </td>
                </tr>
              ) : (
                evidence.map((item) => (
                  <tr
                    key={item.id}
                    onClick={() => setSelected(item)}
                    className="cursor-pointer transition hover:bg-cyan-500/5"
                  >
                    <td className="whitespace-nowrap px-4 py-3.5 font-mono font-semibold text-cyan-300">
                      {item.id}
                      <div className="text-[10px] font-normal text-slate-500">{item.incident_id}</div>
                    </td>
                    <td className="whitespace-nowrap px-4 py-3.5">
                      <div className="flex flex-col gap-1 items-start">
                        <EvidenceTypeBadge type={item.evidence_type} />
                        <SeverityBadge severity={item.severity} />
                      </div>
                    </td>
                    <td className="whitespace-nowrap px-4 py-3.5 font-mono text-slate-400">
                      {item.timestamp}
                    </td>
                    <td className="whitespace-nowrap px-4 py-3.5 font-mono text-slate-200">
                      {item.service}
                    </td>
                    <td className="max-w-md px-4 py-3.5">
                      <div className="font-medium text-white">{item.title}</div>
                      <p className="mt-0.5 line-clamp-2 text-slate-400">{item.summary}</p>
                    </td>
                    <td className="px-4 py-3.5" onClick={(e) => e.stopPropagation()}>
                      {item.linked_hypothesis_ids.length === 0 ? (
                        <span className="text-slate-500">—</span>
                      ) : (
                        <div className="flex flex-wrap gap-1.5">
                          {item.linked_hypothesis_ids.map((link) => {
                            const [invId] = link.split(":");
                            return (
                              <Link
                                key={link}
                                to={`/investigations?id=${invId}`}
                                className="inline-flex items-center gap-1 rounded border border-cyan-500/35 bg-cyan-500/10 px-2 py-0.5 font-mono text-[10px] text-cyan-200 hover:bg-cyan-500/20"
                              >
                                <Link2 className="h-2.5 w-2.5" /> {link}
                              </Link>
                            );
                          })}
                        </div>
                      )}
                    </td>
                    <td className="whitespace-nowrap px-4 py-3.5 text-right">
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          setSelected(item);
                        }}
                        className="inline-flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1 text-cyan-300 hover:border-cyan-400"
                      >
                        <Eye className="h-3.5 w-3.5" /> View
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      <EvidenceDrawer item={selected} onClose={() => setSelected(null)} />
    </div>
  );
};
