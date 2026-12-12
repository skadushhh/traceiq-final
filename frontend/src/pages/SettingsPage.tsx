import React, { useEffect, useState } from "react";
import {
  Activity,
  BrainCircuit,
  Database,
  ExternalLink,
  RefreshCw,
  RotateCcw,
  ShieldCheck,
} from "lucide-react";
import { api } from "../api/client";
import type { DemoResetResponse, HealthResponse, SettingsResponse } from "../types";
import { AnalysisModeBadge } from "../components/Badges";

export const SettingsPage: React.FC = () => {
  const [settings, setSettings] = useState<SettingsResponse | null>(null);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [resetting, setResetting] = useState(false);
  const [resetResult, setResetResult] = useState<DemoResetResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadAll = async () => {
    setLoading(true);
    setError(null);
    try {
      const [s, h] = await Promise.all([api.getSettings(), api.health()]);
      setSettings(s);
      setHealth(h);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load settings");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleResetDemo = async () => {
    setResetting(true);
    setResetResult(null);
    setError(null);
    try {
      const res = await api.resetDemo();
      setResetResult(res);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Demo reset failed");
    } finally {
      setResetting(false);
    }
  };

  if (loading || !settings) {
    return (
      <div className="glass-card rounded-2xl p-10 text-center text-sm text-slate-400">
        Loading system settings and integration diagnostics…
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white">Settings & System Health</h1>
          <p className="mt-1 text-sm text-slate-400">
            Gemini API configuration, OpenTelemetry/Prometheus/Jaeger adapters, read-only guardrails, and demo dataset controls.
          </p>
        </div>
        <button
          onClick={loadAll}
          className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-900 px-3.5 py-2 text-xs font-medium text-slate-200 hover:border-cyan-400"
        >
          <RefreshCw className="h-3.5 w-3.5" /> Refresh Status
        </button>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-950/30 p-4 text-sm text-rose-200">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Gemini Configuration */}
        <div className="glass-card rounded-2xl p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="flex items-center gap-2 text-base font-semibold text-white">
              <BrainCircuit className="h-4 w-4 text-cyan-400" /> Gemini AI Configuration
            </h2>
            <AnalysisModeBadge mode={settings.active_analysis_mode} />
          </div>

          <div className="space-y-2.5 text-xs">
            <div className="flex items-center justify-between rounded-lg border border-slate-800 bg-slate-950/60 px-3.5 py-2.5">
              <span className="text-slate-400">GEMINI_API_KEY Status</span>
              <span
                className={`font-mono font-semibold ${
                  settings.gemini_configured ? "text-emerald-300" : "text-amber-300"
                }`}
              >
                {settings.gemini_configured ? "Configured (Backend Env)" : "Not Set (Fallback Active)"}
              </span>
            </div>
            <div className="flex items-center justify-between rounded-lg border border-slate-800 bg-slate-950/60 px-3.5 py-2.5">
              <span className="text-slate-400">Configured Model</span>
              <span className="font-mono text-cyan-300">{settings.gemini_model}</span>
            </div>
            <div className="flex items-center justify-between rounded-lg border border-slate-800 bg-slate-950/60 px-3.5 py-2.5">
              <span className="text-slate-400">Timeout / Max Retries</span>
              <span className="font-mono text-slate-200">
                {settings.gemini_timeout_seconds}s / {settings.gemini_max_retries} retries
              </span>
            </div>
          </div>

          <p className="text-xs leading-relaxed text-slate-400">
            API keys are read exclusively from backend environment variables (<code className="text-cyan-300">GEMINI_API_KEY</code>) and never exposed to the browser. Sensitive tokens in telemetry are automatically redacted before context serialization.
          </p>
        </div>

        {/* Human Control & Application Health */}
        <div className="glass-card rounded-2xl p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="flex items-center gap-2 text-base font-semibold text-white">
              <Activity className="h-4 w-4 text-emerald-400" /> Application Health & Safety
            </h2>
            <span className="rounded-full border border-emerald-500/35 bg-emerald-500/15 px-2.5 py-0.5 font-mono text-xs uppercase text-emerald-300">
              {health?.status || settings.health_status}
            </span>
          </div>

          <div className="space-y-2.5 text-xs">
            <div className="flex items-center justify-between rounded-lg border border-slate-800 bg-slate-950/60 px-3.5 py-2.5">
              <span className="text-slate-400">Storage Backend</span>
              <span className="font-mono text-slate-200">{settings.storage_backend}</span>
            </div>
            <div className="flex items-center justify-between rounded-lg border border-slate-800 bg-slate-950/60 px-3.5 py-2.5">
              <span className="text-slate-400">Read-Only Telemetry Guardrail</span>
              <span className="inline-flex items-center gap-1 font-mono text-emerald-300">
                <ShieldCheck className="h-3.5 w-3.5" /> ENFORCED
              </span>
            </div>
            <div className="flex items-center justify-between rounded-lg border border-slate-800 bg-slate-950/60 px-3.5 py-2.5">
              <span className="text-slate-400">Automated Production Mutations</span>
              <span className="font-mono text-emerald-300">DISABLED (Human Approval Required)</span>
            </div>
          </div>

          <a
            href="http://127.0.0.1:8000/docs"
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1.5 text-xs font-medium text-cyan-300 hover:underline"
          >
            Open FastAPI OpenAPI / Swagger Docs <ExternalLink className="h-3.5 w-3.5" />
          </a>
        </div>
      </div>

      {/* Telemetry Integrations */}
      <div className="glass-card rounded-2xl p-5 space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="flex items-center gap-2 text-base font-semibold text-white">
              <Database className="h-4 w-4 text-cyan-400" /> Telemetry Integration Adapters
            </h2>
            <p className="mt-0.5 text-xs text-slate-400">
              Honest live connection status. Adapters never pretend to be connected when running on simulated demo telemetry.
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
          {settings.telemetry_integrations.map((integration) => (
            <div
              key={integration.name}
              className="rounded-xl border border-slate-800 bg-slate-950/70 p-4 space-y-2"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="text-sm font-semibold text-white">{integration.name}</span>
                <span
                  className={`rounded-full border px-2 py-0.5 font-mono text-[10px] uppercase ${
                    integration.connected
                      ? "border-emerald-500/40 bg-emerald-500/15 text-emerald-300"
                      : "border-cyan-500/35 bg-cyan-950/60 text-cyan-300"
                  }`}
                >
                  {integration.connected ? "Connected" : "Simulated Demo"}
                </span>
              </div>
              <p className="text-xs leading-relaxed text-slate-400">{integration.detail}</p>
              <div className="font-mono text-[11px] text-slate-500">
                Endpoint: {integration.configured_endpoint || "Not configured"}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Demo Data Controls */}
      <div className="glass-card rounded-2xl p-5 flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h2 className="text-base font-semibold text-white">Demo Data Controls</h2>
          <p className="mt-1 text-xs text-slate-400">
            Restore all 8 reproducible cloud-native incident scenarios, OpenTelemetry signals, microservices topology, and baseline payment-service investigation.
          </p>
          {resetResult && (
            <p className="mt-2 font-mono text-xs text-emerald-300">
              ✓ {resetResult.message} ({resetResult.incidents_seeded} incidents,{" "}
              {resetResult.evidence_seeded} evidence items, {resetResult.investigations_seeded}{" "}
              baseline investigation, {resetResult.services_seeded} services)
            </p>
          )}
        </div>
        <button
          onClick={handleResetDemo}
          disabled={resetting}
          className="inline-flex shrink-0 items-center gap-2 rounded-xl border border-amber-400/40 bg-amber-500/15 px-4 py-2.5 text-xs font-semibold text-amber-200 hover:bg-amber-500/25 disabled:opacity-50"
        >
          <RotateCcw className={`h-4 w-4 ${resetting ? "animate-spin" : ""}`} />
          {resetting ? "Resetting Demo Store…" : "Reset Demo Data"}
        </button>
      </div>
    </div>
  );
};
