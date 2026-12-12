import React, { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { AlertTriangle, Cpu, HardDrive, Network, Server } from "lucide-react";
import { api } from "../api/client";
import type { ServiceMapResponse } from "../types";
import { SeverityBadge, SimulatedTag, StatusBadge } from "../components/Badges";
import { ServiceGraph } from "../components/ServiceGraph";

export const ServiceMapPage: React.FC = () => {
  const [topology, setTopology] = useState<ServiceMapResponse | null>(null);
  const [selectedServiceName, setSelectedServiceName] = useState<string | null>("payment-service");
  const [selectedIncidentPath, setSelectedIncidentPath] = useState<string>("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .getServices()
      .then((res) => {
        setTopology(res);
      })
      .finally(() => setLoading(false));
  }, []);

  const highlightedServices = useMemo(() => {
    if (!topology || !selectedIncidentPath) return new Set<string>();
    const match = topology.affected_paths.find((p) => p.incident_id === selectedIncidentPath);
    return new Set<string>(match ? match.affected_services : []);
  }, [topology, selectedIncidentPath]);

  const selectedService = useMemo(
    () => topology?.services.find((s) => s.name === selectedServiceName) || null,
    [topology, selectedServiceName]
  );

  const upstream = useMemo(
    () => topology?.edges.filter((e) => e.target === selectedServiceName).map((e) => e.source) || [],
    [topology, selectedServiceName]
  );

  const downstream = useMemo(
    () => topology?.edges.filter((e) => e.source === selectedServiceName).map((e) => e.target) || [],
    [topology, selectedServiceName]
  );

  if (loading || !topology) {
    return (
      <div className="glass-card rounded-2xl p-10 text-center text-sm text-slate-400">
        Loading service dependency topology…
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="text-2xl font-bold tracking-tight text-white">Service Dependency Map</h1>
            {topology.is_simulated && <SimulatedTag />}
          </div>
          <p className="mt-1 text-sm text-slate-400">{topology.topology_label}</p>
        </div>

        <div className="flex items-center gap-2">
          <select
            value={selectedIncidentPath}
            onChange={(e) => setSelectedIncidentPath(e.target.value)}
            className="rounded-xl border border-slate-700 bg-slate-950/90 px-3.5 py-2 text-xs text-slate-200 focus:border-cyan-400 focus:outline-none"
          >
            <option value="">Highlight Blast Radius by Incident (All)</option>
            {topology.affected_paths.map((p) => (
              <option key={p.incident_id} value={p.incident_id}>
                {p.incident_id} · {p.primary_service} ({p.affected_services.length} services)
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Interactive Graph */}
      <div className="glass-card rounded-2xl p-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-400">
          <span className="inline-flex items-center gap-1.5">
            <Network className="h-4 w-4 text-cyan-400" />
            Click any node to inspect service telemetry, upstream callers, and downstream dependencies.
          </span>
          <div className="flex items-center gap-4">
            <span className="inline-flex items-center gap-1.5">
              <span className="h-2.5 w-2.5 rounded-full bg-emerald-400" /> Healthy
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="h-2.5 w-2.5 rounded-full bg-amber-400" /> Degraded
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="h-2.5 w-2.5 rounded-full bg-rose-400" /> Critical
            </span>
          </div>
        </div>

        <ServiceGraph
          services={topology.services}
          edges={topology.edges}
          highlightedServices={highlightedServices}
          selectedService={selectedServiceName}
          onSelectService={setSelectedServiceName}
        />
      </div>

      {/* Bottom Details Grid */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {selectedService && (
          <div className="glass-card rounded-2xl p-5 lg:col-span-6 space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <Server className="h-5 w-5 text-cyan-400" />
                <h2 className="font-mono text-lg font-bold text-white">{selectedService.name}</h2>
              </div>
              <StatusBadge status={selectedService.health} />
            </div>

            <div className="grid grid-cols-2 gap-3 text-xs sm:grid-cols-4">
              <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-3">
                <div className="text-slate-400">p99 Latency</div>
                <div className="mt-1 font-mono text-sm font-bold text-cyan-300">
                  {selectedService.latency_p99_ms}ms
                </div>
              </div>
              <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-3">
                <div className="text-slate-400">Error Rate</div>
                <div className="mt-1 font-mono text-sm font-bold text-rose-300">
                  {selectedService.error_rate_pct}%
                </div>
              </div>
              <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-3">
                <div className="flex items-center gap-1 text-slate-400">
                  <Cpu className="h-3 w-3" /> CPU
                </div>
                <div className="mt-1 font-mono text-sm font-bold text-white">
                  {selectedService.cpu_pct}%
                </div>
              </div>
              <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-3">
                <div className="flex items-center gap-1 text-slate-400">
                  <HardDrive className="h-3 w-3" /> Memory
                </div>
                <div className="mt-1 font-mono text-sm font-bold text-white">
                  {selectedService.memory_pct}%
                </div>
              </div>
            </div>

            <div className="grid grid-cols-1 gap-3 text-xs sm:grid-cols-2">
              <div className="rounded-xl border border-slate-800 bg-slate-950/50 p-3">
                <div className="text-slate-400">Upstream Callers ({upstream.length})</div>
                <div className="mt-1.5 flex flex-wrap gap-1.5">
                  {upstream.length === 0 ? (
                    <span className="text-slate-500">Edge entrypoint</span>
                  ) : (
                    upstream.map((u) => (
                      <button
                        key={u}
                        onClick={() => setSelectedServiceName(u)}
                        className="rounded border border-slate-700 bg-slate-900 px-2 py-0.5 font-mono text-slate-200 hover:border-cyan-400"
                      >
                        {u}
                      </button>
                    ))
                  )}
                </div>
              </div>
              <div className="rounded-xl border border-slate-800 bg-slate-950/50 p-3">
                <div className="text-slate-400">Downstream Dependencies ({downstream.length})</div>
                <div className="mt-1.5 flex flex-wrap gap-1.5">
                  {downstream.length === 0 ? (
                    <span className="text-slate-500">Leaf dependency</span>
                  ) : (
                    downstream.map((d) => (
                      <button
                        key={d}
                        onClick={() => setSelectedServiceName(d)}
                        className="rounded border border-slate-700 bg-slate-900 px-2 py-0.5 font-mono text-slate-200 hover:border-cyan-400"
                      >
                        {d}
                      </button>
                    ))
                  )}
                </div>
              </div>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-800 pt-3 text-xs text-slate-400">
              <span>
                Owner: <strong className="text-slate-200">{selectedService.team}</strong> · Runtime:{" "}
                <span className="font-mono">{selectedService.runtime}</span>
              </span>
              {selectedService.active_incident_ids.length > 0 && (
                <div className="flex flex-wrap gap-1.5">
                  {selectedService.active_incident_ids.map((id) => (
                    <Link
                      key={id}
                      to={`/incidents/${id}`}
                      className="rounded border border-rose-500/40 bg-rose-500/15 px-2 py-0.5 font-mono text-[11px] text-rose-200 hover:bg-rose-500/25"
                    >
                      {id} →
                    </Link>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}

        <div className="glass-card rounded-2xl p-5 lg:col-span-6">
          <h2 className="flex items-center gap-2 text-base font-semibold text-white">
            <AlertTriangle className="h-4 w-4 text-amber-400" /> Active Incident Dependency Paths
          </h2>
          <div className="mt-3 space-y-2.5 max-h-80 overflow-y-auto pr-1">
            {topology.affected_paths.map((path) => (
              <div
                key={path.incident_id}
                onClick={() =>
                  setSelectedIncidentPath(
                    selectedIncidentPath === path.incident_id ? "" : path.incident_id
                  )
                }
                className={`cursor-pointer rounded-xl border p-3 transition ${
                  selectedIncidentPath === path.incident_id
                    ? "border-cyan-400 bg-cyan-500/10"
                    : "border-slate-800 bg-slate-950/60 hover:border-cyan-500/35"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono text-xs font-semibold text-cyan-300">
                    {path.incident_id}
                  </span>
                  <SeverityBadge severity={path.severity} />
                </div>
                <div className="mt-1 text-xs font-medium text-white">{path.incident_title}</div>
                <div className="mt-1.5 flex flex-wrap gap-1 font-mono text-[11px] text-slate-400">
                  {path.affected_services.join(" → ")}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
