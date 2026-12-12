import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  AlertOctagon,
  ArrowRight,
  BrainCircuit,
  CheckCircle2,
  Clock,
  RefreshCw,
  Server,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../api/client";
import type { DashboardSummary } from "../types";
import { AnalysisModeBadge, ReviewBadge, SeverityBadge, SimulatedTag, StatusBadge } from "../components/Badges";

const SEVERITY_COLORS: Record<string, string> = {
  critical: "#f43f5e",
  high: "#f59e0b",
  medium: "#38bdf8",
  low: "#10b981",
};

const HEALTH_COLORS: Record<string, string> = {
  Healthy: "#10b981",
  Degraded: "#f59e0b",
  Critical: "#f43f5e",
};

export const OverviewDashboard: React.FC = () => {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.metricsSummary();
      setSummary(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load dashboard metrics");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  if (loading) {
    return (
      <div className="flex h-72 items-center justify-center">
        <div className="flex items-center gap-3 text-cyan-300">
          <RefreshCw className="h-5 w-5 animate-spin" />
          <span className="text-sm font-medium">Loading live observability summary…</span>
        </div>
      </div>
    );
  }

  if (error || !summary) {
    return (
      <div className="glass-card rounded-2xl p-6 text-rose-300">
        <p className="font-semibold">Unable to load dashboard summary</p>
        <p className="mt-1 text-sm text-slate-400">{error}</p>
        <button
          onClick={load}
          className="mt-4 rounded-lg border border-cyan-500/40 bg-cyan-500/15 px-4 py-2 text-xs font-medium text-cyan-200"
        >
          Retry
        </button>
      </div>
    );
  }

  const healthChartData = [
    { name: "Healthy", value: summary.service_health_overview.healthy },
    { name: "Degraded", value: summary.service_health_overview.degraded },
    { name: "Critical", value: summary.service_health_overview.critical },
  ];

  const avgDurationDisplay =
    summary.average_investigation_duration_ms !== null
      ? summary.average_investigation_duration_ms >= 1000
        ? `${(summary.average_investigation_duration_ms / 1000).toFixed(2)}s`
        : `${Math.round(summary.average_investigation_duration_ms)}ms`
      : "N/A";

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="text-2xl font-bold tracking-tight text-white">Overview Dashboard</h1>
            {summary.is_simulated_telemetry && <SimulatedTag />}
          </div>
          <p className="mt-1 text-sm text-slate-400">
            Real-time incident posture, service health, and evidence-backed root-cause investigations.
          </p>
        </div>
        <div className="flex items-center gap-2.5">
          <button
            onClick={load}
            className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-900/80 px-3.5 py-2 text-xs font-medium text-slate-200 hover:border-cyan-500/40"
          >
            <RefreshCw className="h-3.5 w-3.5" /> Refresh
          </button>
          <Link
            to="/investigations"
            className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 px-4 py-2 text-xs font-semibold text-slate-950 shadow-glow hover:brightness-110"
          >
            <BrainCircuit className="h-4 w-4" /> Start AI Investigation
          </Link>
        </div>
      </div>

      {/* KPI Row */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <div className="glass-card glass-card-hover rounded-2xl p-5">
          <div className="flex items-center justify-between text-xs font-medium text-slate-400">
            <span>Total Incidents</span>
            <Activity className="h-4 w-4 text-cyan-400" />
          </div>
          <div className="mt-3 text-3xl font-bold text-white">{summary.total_incidents}</div>
          <p className="mt-1 text-xs text-slate-400">OpenTelemetry-correlated scenarios</p>
        </div>

        <div className="glass-card glass-card-hover rounded-2xl p-5">
          <div className="flex items-center justify-between text-xs font-medium text-slate-400">
            <span>Active Incidents</span>
            <AlertOctagon className="h-4 w-4 text-rose-400" />
          </div>
          <div className="mt-3 text-3xl font-bold text-rose-300">{summary.active_incidents}</div>
          <p className="mt-1 text-xs text-slate-400">Requiring triage or verification</p>
        </div>

        <div className="glass-card glass-card-hover rounded-2xl p-5">
          <div className="flex items-center justify-between text-xs font-medium text-slate-400">
            <span>Investigations Completed</span>
            <CheckCircle2 className="h-4 w-4 text-emerald-400" />
          </div>
          <div className="mt-3 text-3xl font-bold text-emerald-300">
            {summary.investigations_completed}
          </div>
          <p className="mt-1 text-xs text-slate-400">Stored in SQLite history</p>
        </div>

        <div className="glass-card glass-card-hover rounded-2xl p-5">
          <div className="flex items-center justify-between text-xs font-medium text-slate-400">
            <span>Avg Investigation Duration</span>
            <Clock className="h-4 w-4 text-blue-400" />
          </div>
          <div className="mt-3 text-3xl font-bold text-cyan-200">{avgDurationDisplay}</div>
          <p className="mt-1 text-xs text-slate-400">
            {summary.average_investigation_duration_ms !== null
              ? "Calculated from actual stored runs"
              : "Run an investigation to measure"}
          </p>
        </div>
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="glass-card rounded-2xl p-5 lg:col-span-7">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h2 className="text-base font-semibold text-white">Incident Severity Distribution</h2>
              <p className="text-xs text-slate-400">Breakdown across stored cloud-native incidents</p>
            </div>
            <Link to="/incidents" className="text-xs font-medium text-cyan-300 hover:underline">
              View all →
            </Link>
          </div>
          <div className="h-60 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={summary.severity_distribution}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.1)" />
                <XAxis
                  dataKey="severity"
                  stroke="#94a3b8"
                  tick={{ fill: "#cbd5e1", fontSize: 12 }}
                  tickFormatter={(v) => String(v).toUpperCase()}
                />
                <YAxis stroke="#94a3b8" tick={{ fill: "#94a3b8", fontSize: 12 }} allowDecimals={false} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#0a1328",
                    border: "1px solid rgba(34,211,238,0.3)",
                    borderRadius: "10px",
                    color: "#f8fafc",
                  }}
                />
                <Bar dataKey="count" radius={[8, 8, 0, 0]} maxBarSize={56}>
                  {summary.severity_distribution.map((entry) => (
                    <Cell key={entry.severity} fill={SEVERITY_COLORS[entry.severity] || "#38bdf8"} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="glass-card rounded-2xl p-5 lg:col-span-5">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h2 className="text-base font-semibold text-white">Service Health Overview</h2>
              <p className="text-xs text-slate-400">Simulated microservices fleet status</p>
            </div>
            <Link to="/topology" className="text-xs font-medium text-cyan-300 hover:underline">
              Service map →
            </Link>
          </div>
          <div className="grid grid-cols-1 items-center gap-4 sm:grid-cols-2">
            <div className="h-52 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={healthChartData}
                    dataKey="value"
                    nameKey="name"
                    innerRadius={48}
                    outerRadius={76}
                    paddingAngle={4}
                  >
                    {healthChartData.map((entry) => (
                      <Cell key={entry.name} fill={HEALTH_COLORS[entry.name]} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#0a1328",
                      border: "1px solid rgba(34,211,238,0.3)",
                      borderRadius: "10px",
                    }}
                  />
                </PieChart>
              </ResponsiveContainer>
            </div>
            <div className="space-y-3">
              {healthChartData.map((item) => (
                <div
                  key={item.name}
                  className="flex items-center justify-between rounded-xl border border-slate-800 bg-slate-950/60 px-3.5 py-2.5"
                >
                  <div className="flex items-center gap-2">
                    <span
                      className="h-2.5 w-2.5 rounded-full"
                      style={{ backgroundColor: HEALTH_COLORS[item.name] }}
                    />
                    <span className="text-xs font-medium text-slate-300">{item.name}</span>
                  </div>
                  <span className="font-mono text-sm font-bold text-white">{item.value}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Recent Incidents & Recent Investigations */}
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        <div className="glass-card rounded-2xl p-5 xl:col-span-7">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-base font-semibold text-white">Recent Incidents</h2>
            <Link to="/incidents" className="text-xs font-medium text-cyan-300 hover:underline">
              Browse all incidents →
            </Link>
          </div>
          <div className="space-y-2.5">
            {summary.recent_incidents.map((inc) => (
              <div
                key={inc.id}
                className="flex flex-col justify-between gap-3 rounded-xl border border-slate-800/90 bg-slate-950/60 p-3.5 hover:border-cyan-500/35 sm:flex-row sm:items-center"
              >
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-xs text-cyan-300">{inc.id}</span>
                    <SeverityBadge severity={inc.severity} />
                    <StatusBadge status={inc.status} />
                  </div>
                  <Link
                    to={`/incidents/${inc.id}`}
                    className="mt-1.5 block truncate text-sm font-semibold text-white hover:text-cyan-300"
                  >
                    {inc.title}
                  </Link>
                  <div className="mt-1 flex flex-wrap items-center gap-3 text-xs text-slate-400">
                    <span className="inline-flex items-center gap-1 font-mono">
                      <Server className="h-3 w-3 text-cyan-400" />
                      {inc.primary_service}
                    </span>
                    <span>{inc.evidence_count} evidence signals</span>
                  </div>
                </div>
                <div className="flex shrink-0 items-center gap-2">
                  <Link
                    to={`/investigations?incident=${inc.id}`}
                    className="inline-flex items-center gap-1 rounded-lg border border-cyan-500/35 bg-cyan-500/10 px-3 py-1.5 text-xs font-medium text-cyan-200 hover:bg-cyan-500/20"
                  >
                    Investigate <ArrowRight className="h-3.5 w-3.5" />
                  </Link>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="glass-card rounded-2xl p-5 xl:col-span-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-base font-semibold text-white">Recent Investigations</h2>
            <Link to="/reports" className="text-xs font-medium text-cyan-300 hover:underline">
              All reports →
            </Link>
          </div>
          {summary.recent_investigations.length === 0 ? (
            <p className="text-sm text-slate-400">No investigations completed yet.</p>
          ) : (
            <div className="space-y-3">
              {summary.recent_investigations.map((inv) => (
                <Link
                  key={inv.id}
                  to={`/investigations?id=${inv.id}`}
                  className="block rounded-xl border border-slate-800 bg-slate-950/60 p-3.5 transition hover:border-cyan-500/40"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-mono text-xs font-semibold text-cyan-300">{inv.id}</span>
                    <ReviewBadge status={inv.review_status} />
                  </div>
                  <div className="mt-1.5 text-sm font-medium text-white line-clamp-1">
                    {inv.incident_title}
                  </div>
                  {inv.top_hypothesis && (
                    <p className="mt-1 text-xs text-slate-400 line-clamp-2">
                      Top hypothesis: {inv.top_hypothesis} (
                      {inv.top_confidence !== null ? `${Math.round(inv.top_confidence * 100)}% est.` : "N/A"})
                    </p>
                  )}
                  <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2">
                    <AnalysisModeBadge mode={inv.analysis_mode} />
                    <span className="font-mono text-[11px] text-slate-400">{inv.duration_ms}ms</span>
                  </div>
                </Link>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
